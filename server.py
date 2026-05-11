from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Bhuvan Server")

@mcp.tool()
def add(a: int, b: int) -> int:
    return a + b


@mcp.tool()
def sub(a: int, b: int) -> int:
    """Subtract two numbers"""
    return a - b

@mcp.tool()
def greet(name: str) -> str:
    """Greet a person"""
    return f"Hello, {name}!"

if __name__ == "__main__":
    mcp.run()
