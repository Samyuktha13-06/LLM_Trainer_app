"""A small MCP server built with FastMCP 4.

It exposes the same five deterministic tools used in the tool-calling experiments
(tool-function-calling-experiments/tools.py), so results over MCP can be compared
with direct tool calling. It also shows the two other MCP building blocks:
a resource (read-only data) and a prompt (a reusable message template).

Run it:
    python servers/lab_tools_server.py                  # stdio (started by the client)
    python servers/lab_tools_server.py --http 8001      # Streamable HTTP at http://localhost:8001/mcp
    fastmcp list servers/lab_tools_server.py            # list what it publishes
"""

import argparse
from typing import Literal

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

mcp = FastMCP(
    "Lab Tools",
    instructions="Offline demo tools: weather, arithmetic, currency conversion, paper search and email. "
                 "All data is fixed, so answers are reproducible.",
)

WEATHER = {
    "kolkata": (31, "humid"), "delhi": (24, "hazy"), "mumbai": (30, "sunny"),
    "chennai": (29, "cloudy"), "london": (9, "rainy"), "tokyo": (12, "clear"),
}
RATES_TO_INR = {"INR": 1.0, "USD": 84.0, "EUR": 91.0, "GBP": 107.0, "JPY": 0.56}
Currency = Literal["INR", "USD", "EUR", "GBP", "JPY"]


@mcp.tool
def get_weather(city: str, unit: Literal["celsius", "fahrenheit"] = "celsius") -> dict:
    """Get the current weather for a city.

    Args:
        city: Name of the city, for example "Kolkata".
        unit: Temperature unit for the reply.
    """
    temp, sky = WEATHER.get(city.strip().lower(), (25, "unknown"))
    if unit == "fahrenheit":
        temp = round(temp * 9 / 5 + 32, 1)
    return {"city": city, "temperature": temp, "unit": unit, "conditions": sky}


@mcp.tool
def calculate(expression: str) -> float:
    """Evaluate an arithmetic expression such as "(12.5 * 4) / 3".

    Args:
        expression: Arithmetic expression using numbers, + - * / ** and brackets.
    """
    if not set(expression) <= set("0123456789.+-*/() "):
        raise ToolError("only numbers, + - * / ** and brackets are allowed (use ** for powers)")
    return eval(expression, {"__builtins__": {}}, {})  # noqa: S307 - input is filtered above


@mcp.tool
def convert_currency(amount: float, from_currency: Currency, to_currency: Currency) -> dict:
    """Convert an amount of money from one currency to another using fixed rates.

    Args:
        amount: Amount of money to convert.
        from_currency: ISO code of the currency to convert from.
        to_currency: ISO code of the currency to convert to.
    """
    inr = amount * RATES_TO_INR[from_currency]
    return {"amount": round(inr / RATES_TO_INR[to_currency], 2), "currency": to_currency}


@mcp.tool
def search_papers(query: str, year_from: int = 2000, max_results: int = 5) -> list:
    """Search an offline index of research papers by keyword.

    Args:
        query: Keywords describing the topic.
        year_from: Only return papers published in or after this year.
        max_results: Maximum number of papers to return.
    """
    return [{"title": f"A study of {query} ({year_from + i})", "year": year_from + i}
            for i in range(max_results)]


@mcp.tool
def send_email(to: str, subject: str, body: str) -> str:
    """Send an email to a single recipient.

    Args:
        to: Recipient email address.
        subject: Subject line of the email.
        body: Plain-text body of the email.
    """
    return f"email to {to} queued"


@mcp.resource("lab://exchange-rates")
def exchange_rates() -> dict:
    """The fixed exchange rates (to INR) used by convert_currency."""
    return RATES_TO_INR


@mcp.prompt
def weather_report(city: str) -> str:
    """A prompt template asking for a short weather report."""
    return f"Use the get_weather tool to find the weather in {city}, then describe it in one sentence."


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--http", type=int, metavar="PORT", help="serve over Streamable HTTP on this port")
    a = ap.parse_args()
    if a.http:
        mcp.run(transport="http", host="127.0.0.1", port=a.http)
    else:
        mcp.run()
