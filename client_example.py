from __future__ import annotations

import asyncio
import os
from pprint import pprint

from fastmcp import Client


async def main() -> None:
    mcp_url = os.getenv("MCP_URL", "http://127.0.0.1:8000/mcp")

    async with Client(mcp_url) as client:
        print(f"Connected to {mcp_url}")

        tools = await client.list_tools()
        print("Tools:")
        for tool in tools:
            print(f"- {tool.name}")

        print("\nDatabases:")
        result = await client.call_tool("list_databases", {})
        pprint(result.data)

        print("\nBookstore tables:")
        result = await client.call_tool("list_tables", {"database": "bookstore"})
        pprint(result.data)

        print("\nSample customer rows:")
        result = await client.call_tool(
            "show_table_data",
            {"database": "bookstore", "table": "customers", "limit": 3},
        )
        pprint(result.data)

        print("\nLow stock logistics rows:")
        result = await client.call_tool("logistics_low_stock", {})
        pprint(result.data)


if __name__ == "__main__":
    asyncio.run(main())
