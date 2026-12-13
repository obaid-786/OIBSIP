# Weather App (Beginner + Advanced)

## Setup
1. Install Python 3.9 or newer.
2. `pip install -r requirements.txt`
3. Get a free key at https://openweathermap.org (new keys can take a few hours to activate).
4. Create a file named `api_key.txt` in this folder containing only the key,
   or set the `OPENWEATHER_API_KEY` environment variable. Never upload the key to GitHub.

## Run
- Command line: `python cli.py`
- Graphical app: `python gui.py`
- Tests: `python -m unittest -v`

On Linux, if tkinter is missing: `sudo apt install python3-tk python3-pil.imagetk`

## Checklist
| Requirement | Where |
|---|---|
| City / ZIP prompt, empty input rejected | `parse_location`, `cli.py` |
| API call and JSON parsing | `get_current` |
| °C and °F, humidity, description, wind | `cli.py` |
| City not found, timeout, invalid key | `_get_json` |
| GUI input, button, results panel | `gui.py` |
| Weather icons | `get_icon_bytes`, `WeatherApp.icon` |
| Next 6 hours | `get_hourly` |
| Next 5 days | `summarise_daily` |
| °C / °F toggle | `toggle_unit` |
| IP location detection (bonus) | `detect_location` |
| Errors shown in the GUI | status line and forecast panels |

## Design notes
- OpenWeatherMap's free forecast uses 3-hour steps, so the hourly panel uses Open-Meteo
  (no key needed). The two sources can differ slightly.
- The 5th day may be based on only part of that day's data.
- ZIP codes without a country code are treated as US ZIPs.
- The GUI detects your location at startup, which sends your IP address to ipinfo.io.
  To turn this off, use `WeatherApp(auto_detect=False)` at the bottom of `gui.py`.
- Network calls run in a background thread so the window does not freeze.
