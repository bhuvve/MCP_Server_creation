from __future__ import annotations

import asyncio
import os
import sys
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from dotenv import load_dotenv
import httpx
from langchain.agents import create_agent
from langchain_mcp_adapters.client import MultiServerMCPClient


DEFAULT_MCP_URL = "http://127.0.0.1:8000/mcp"
DEFAULT_OPENAI_MODEL = "gpt-5.5"

SYSTEM_PROMPT = """
You are a helpful AI agent connected to a SQLite MCP server.
Use the available MCP tools when the user asks about databases, tables, books,
customers, orders, logistics, inventory, shipments, or anything that needs data.
Answer clearly and summarize tool results instead of dumping raw JSON unless the
user asks for raw data.
""".strip()


def _model_for_langchain(model_name: str) -> str:
    if ":" in model_name:
        return model_name
    return f"openai:{model_name}"


def _missing_openai_key(api_key: str | None) -> bool:
    if not api_key:
        return True
    lowered = api_key.strip().lower()
    placeholders = {"your_api_key_here", "replace_me", "paste_your_key_here"}
    return lowered in placeholders or lowered.startswith("sk-your")


def _content_to_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict):
                text = block.get("text") or block.get("content")
                if text:
                    parts.append(str(text))
            else:
                parts.append(str(block))
        return "\n".join(parts)
    return str(content)


def _latest_ai_text(messages: list[Any]) -> str:
    for message in reversed(messages):
        message_type = getattr(message, "type", None)
        role = getattr(message, "role", None)
        if message_type == "ai" or role == "assistant":
            return _content_to_text(getattr(message, "content", ""))
    return ""


def _tool_names(messages: list[Any]) -> list[str]:
    names: list[str] = []
    for message in messages:
        for tool_call in getattr(message, "tool_calls", []) or []:
            if isinstance(tool_call, dict):
                name = tool_call.get("name")
            else:
                name = getattr(tool_call, "name", None)
            if name and name not in names:
                names.append(str(name))
    return names


def _health_url_for(mcp_url: str) -> str:
    parts = urlsplit(mcp_url)
    path = parts.path.rstrip("/")
    if path.endswith("/mcp"):
        health_path = f"{path[:-4]}/health"
    else:
        health_path = "/health"
    return urlunsplit((parts.scheme, parts.netloc, health_path, "", ""))


async def _ensure_mcp_reachable(mcp_url: str) -> None:
    health_url = _health_url_for(mcp_url)
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.get(health_url)
    except httpx.RequestError as exc:
        raise SystemExit(
            "\nCannot reach the MCP server.\n"
            f"MCP_URL: {mcp_url}\n"
            f"Tried health check: {health_url}\n\n"
            "Fix:\n"
            "1. Open another terminal.\n"
            "2. Run: cd D:\\MCP\n"
            "3. Run: .venv\\Scripts\\activate.bat\n"
            "4. Run: python server.py\n"
            "5. Keep that server terminal open, then run this client again.\n\n"
            "If you are using Cloudflare, also keep cloudflared running and set "
            "MCP_URL to your https://...trycloudflare.com/mcp URL in .env."
        ) from exc


async def _ask(agent: Any, messages: list[Any]) -> list[Any]:
    result = await agent.ainvoke({"messages": messages})
    return result["messages"]


async def main() -> None:
    load_dotenv()

    api_key = os.getenv("OPENAI_API_KEY")
    if _missing_openai_key(api_key):
        raise SystemExit(
            "OPENAI_API_KEY is missing. Add it to .env, then run this script again."
        )

    model_name = (
        os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL).strip() or DEFAULT_OPENAI_MODEL
    )
    mcp_url = os.getenv("MCP_URL", DEFAULT_MCP_URL).strip() or DEFAULT_MCP_URL
    model_spec = _model_for_langchain(model_name)

    await _ensure_mcp_reachable(mcp_url)

    client = MultiServerMCPClient(
        {
            "sqlite": {
                "transport": "http",
                "url": mcp_url,
            }
        }
    )
    try:
        tools = await client.get_tools()
    except Exception as exc:
        raise SystemExit(
            "\nConnected to the server, but could not load MCP tools.\n"
            f"MCP_URL: {mcp_url}\n"
            "Make sure `python server.py` is still running and the URL ends with /mcp."
        ) from exc

    agent = create_agent(model_spec, tools, system_prompt=SYSTEM_PROMPT)

    print("Provider: OpenAI")
    print(f"Model: {model_name}")
    print(f"MCP URL: {mcp_url}")
    print("MCP tools:", ", ".join(tool.name for tool in tools) or "none")
    print()

    first_question = " ".join(sys.argv[1:]).strip()
    if first_question:
        questions = [first_question]
    else:
        questions = []
        print("Ask a question. Type 'exit' to stop.")

    history: list[Any] = []
    while True:
        if questions:
            question = questions.pop(0)
            print(f"You: {question}")
        else:
            question = input("You: ").strip()

        if question.lower() in {"exit", "quit", "q"}:
            break
        if not question:
            continue

        before_count = len(history)
        history.append({"role": "user", "content": question})
        response_messages = await _ask(agent, history)
        new_messages = response_messages[before_count:]
        history = list(response_messages)

        tools_used = _tool_names(new_messages)
        if tools_used:
            print("Tools used:", ", ".join(tools_used))

        answer = _latest_ai_text(response_messages)
        print(f"Agent: {answer}\n")

        if first_question:
            break


if __name__ == "__main__":
    asyncio.run(main())
