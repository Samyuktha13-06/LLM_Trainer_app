"""Tool functions used in the tool-calling experiments.

Every function here is turned into a JSON schema automatically by the
KDnuggets script `schema_from_function.py` (see make_manifest.py), so the
docstrings and type hints ARE the tool definitions the model sees.

All tools are deterministic and offline, so experiment results are
reproducible on any machine.
"""

from typing import Literal

_WEATHER = {
    "kolkata": (31, "humid"), "delhi": (24, "hazy"), "mumbai": (30, "sunny"),
    "chennai": (29, "cloudy"), "london": (9, "rainy"), "tokyo": (12, "clear"),
}

_RATES_TO_INR = {"INR": 1.0, "USD": 84.0, "EUR": 91.0, "GBP": 107.0, "JPY": 0.56}


def get_weather(city: str, unit: Literal["celsius", "fahrenheit"] = "celsius") -> dict:
    """Get the current weather for a city.

    Args:
        city: Name of the city, for example "Kolkata".
        unit: Temperature unit for the reply.
    """
    temp, sky = _WEATHER.get(city.strip().lower(), (25, "unknown"))
    if unit == "fahrenheit":
        temp = round(temp * 9 / 5 + 32, 1)
    return {"city": city, "temperature": temp, "unit": unit, "conditions": sky}


def calculate(expression: str) -> float:
    """Evaluate an arithmetic expression such as "(12.5 * 4) / 3".

    Args:
        expression: Arithmetic expression using numbers, + - * / ** and brackets.
    """
    allowed = set("0123456789.+-*/() ")
    if not set(expression) <= allowed:
        raise ValueError("only numbers, + - * / ** and brackets are allowed")
    return eval(expression, {"__builtins__": {}}, {})  # noqa: S307 - input is filtered above


def convert_currency(amount: float, from_currency: Literal["INR", "USD", "EUR", "GBP", "JPY"],
                     to_currency: Literal["INR", "USD", "EUR", "GBP", "JPY"]) -> dict:
    """Convert an amount of money from one currency to another using fixed rates.

    Args:
        amount: Amount of money to convert.
        from_currency: ISO code of the currency to convert from.
        to_currency: ISO code of the currency to convert to.
    """
    inr = amount * _RATES_TO_INR[from_currency]
    return {"amount": round(inr / _RATES_TO_INR[to_currency], 2), "currency": to_currency}


def search_papers(query: str, year_from: int = 2000, max_results: int = 5) -> list:
    """Search an offline index of research papers by keyword.

    Args:
        query: Keywords describing the topic.
        year_from: Only return papers published in or after this year.
        max_results: Maximum number of papers to return.
    """
    return [{"title": f"A study of {query} ({year_from + i})", "year": year_from + i}
            for i in range(max_results)]


def send_email(to: str, subject: str, body: str) -> str:
    """Send an email to a single recipient.

    Args:
        to: Recipient email address.
        subject: Subject line of the email.
        body: Plain-text body of the email.
    """
    return f"email to {to} queued"
