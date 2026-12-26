import json
import os
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

from dotenv import load_dotenv


def _load_api_key(env_file: Path) -> str:
    """Load the weather API key from the given dotenv file."""
    load_dotenv(dotenv_path=env_file)
    api_key = os.environ.get("OPENWEATHER_API_KEY")
    if not api_key:
        raise RuntimeError(
            "OPENWEATHER_API_KEY was not found. Add it to the project-root "
            ".env file."
        )
    return api_key


# WEATHER TOOL IMPLEMENTATION: fetches live conditions for the requested city.
def get_weather(city: str) -> dict[str, object]:
    """Fetch current weather for a city and return structured data."""
    city = city.strip()
    if not city:
        raise ValueError("A city is required to fetch current weather.")

    env_file = Path(__file__).resolve().parents[1] / ".env"
    api_key = _load_api_key(env_file)

    query = urlencode(
        {
            "q": city,
            "appid": api_key,
            "units": "metric",
        }
    )
    url = "https://api.openweathermap.org/data/2.5/weather?{}".format(query)

    try:
        with urlopen(url, timeout=10) as response:
            weather = json.load(response)
    except HTTPError as error:
        raise RuntimeError(
            "Weather API returned HTTP {}.".format(error.code)
        ) from error

    return {
        "city": weather["name"],
        "temperature_c": weather["main"]["temp"],
        "conditions": weather["weather"][0]["description"],
    }


def main() -> None:
    try:
        weather = get_weather("Bengaluru")
    except (RuntimeError, ValueError) as error:
        raise SystemExit(str(error)) from error

    print("City:", weather["city"])
    print("Temperature:", weather["temperature_c"], "°C")
    print("Conditions:", weather["conditions"])


if __name__ == "__main__":
    main()