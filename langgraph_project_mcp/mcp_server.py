from mcp.server.fastmcp import FastMCP

mcp = FastMCP(name="CalculatorTool")


@mcp.tool(title="Calculator")
def calculator(expression: str) -> str:
    try:
        return str(eval(expression))
    except Exception:
        return "Invalid expression"


@mcp.tool(title="Dictionary")
def dictionary(word: str) -> str:
    simple_dict = {"hello": "xin chào", "world": "thế giới", "cat": "con mèo"}
    return simple_dict.get(word.lower(), "Word not found")


@mcp.tool(title="UnitConverter")
def unit_converter(value: float, unit_from: str, unit_to: str) -> str:
    conversions = {"cm_m": 0.01, "m_cm": 100, "m_km": 0.001, "km_m": 1000}
    key = f"{unit_from}_{unit_to}"
    if key in conversions:
        return str(value * conversions[key])
    return "Conversion not supported"


mcp.run(transport="streamable-http")
