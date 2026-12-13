"""Beginner tier: command-line weather tool."""
import sys

import weather_core as wc


def show(w):
    print(f"\nWeather in {w['city']}, {w['country']}")
    print("-" * 34)
    print(f"Condition   : {w['description']}")
    print(f"Temperature : {w['temp']:.1f}°C / {wc.to_fahrenheit(w['temp']):.1f}°F")
    print(f"Humidity    : {w['humidity']}%")
    print(f"Wind speed  : {w['wind']:.1f} m/s ({w['wind'] * 2.23694:.1f} mph)\n")


def main():
    try:
        api_key = wc.load_api_key()
    except wc.WeatherError as error:
        sys.exit(f"Error: {error}")

    print("Basic Weather App (type 'q' to quit)")
    while True:
        try:
            text = input("Enter city or ZIP (e.g. London or 110001,IN): ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if text.strip().lower() == "q":
            break
        try:
            show(wc.get_current(wc.parse_location(text), api_key))
        except wc.WeatherError as error:
            print(f"Error: {error}\n")


if __name__ == "__main__":
    main()
