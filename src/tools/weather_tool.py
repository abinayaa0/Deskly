import requests
import os
from dotenv import load_dotenv

# Ensure env vars are loaded
load_dotenv()

class WeatherTool:
    def get_weather(self, location: str = None, city: str = None, units: str = "metric"):
        """
        Get current weather for a city using OpenWeatherMap API.
        """
        # Allow 'location' or 'city' parameter
        target_city = location if location else city
        if not target_city:
            target_city = "Chennai"

        api_key = os.getenv("OPENWEATHERMAP_API_KEY")
        # Check for placeholder or missing key
        if not api_key or "xxxx" in api_key:
            return "Error: OPENWEATHERMAP_API_KEY is missing or invalid (still contains placeholder) in .env file."

        base_url = "https://api.openweathermap.org/data/2.5/weather"
        params = {
            "q": target_city,
            "units": units,
            "appid": api_key
        }

        try:
            response = requests.get(base_url, params=params, timeout=10)
            
            if response.status_code != 200:
                try:
                    error_data = response.json()
                    return f"Error: Failed to get weather. API returned {response.status_code}: {error_data.get('message', 'Unknown error')}"
                except:
                    return f"Error: Failed to get weather. API returned {response.status_code}"

            data = response.json()
            
            # Parse key information
            main = data.get("main", {})
            weather = data.get("weather", [{}])[0]
            wind = data.get("wind", {})
            sys_data = data.get("sys", {})
            
            temp = main.get("temp", "N/A")
            feels_like = main.get("feels_like", "N/A")
            description = weather.get("description", "N/A").title()
            humidity = main.get("humidity", "N/A")
            wind_speed = wind.get("speed", "N/A")
            country = sys_data.get("country", "")
            city_name = data.get("name", city)
            
            unit_symbol = "°C" if units == "metric" else "°F"
            
            result_str = (
                f"Weather in {city_name}, {country}:\n"
                f"- Condition: {description}\n"
                f"- Temperature: {temp}{unit_symbol} (Feels like {feels_like}{unit_symbol})\n"
                f"- Humidity: {humidity}%\n"
                f"- Wind: {wind_speed} m/s"
            )
            return result_str

        except Exception as e:
            return f"Error executing weather request: {str(e)}"
