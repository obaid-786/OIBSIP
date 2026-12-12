"""Offline tests (no API key or internet needed): python -m unittest -v"""
import unittest
from unittest.mock import Mock, patch

import requests

import weather_core as wc


class WeatherTests(unittest.TestCase):
    def test_rejects_empty_input(self):
        for bad in ("", "   ", ",IN", "!!!"):
            with self.assertRaises(wc.WeatherError):
                wc.parse_location(bad)

    def test_city_and_zip(self):
        self.assertEqual(wc.parse_location(" London, GB "), {"q": "London,GB"})
        self.assertEqual(wc.parse_location("110001, IN"), {"zip": "110001,IN"})
        self.assertEqual(wc.parse_location("São Paulo"), {"q": "São Paulo"})

    def test_http_errors(self):
        for status, words in ((401, "Invalid API key"), (404, "not found"),
                              (429, "Too many"), (500, "HTTP 500")):
            reply = Mock(status_code=status, ok=False)
            with patch("requests.get", return_value=reply):
                with self.assertRaisesRegex(wc.WeatherError, words):
                    wc.get_current({"q": "x"}, "key")

    def test_network_errors(self):
        for error, words in ((requests.Timeout, "timed out"),
                             (requests.ConnectionError, "Network error")):
            with patch("requests.get", side_effect=error):
                with self.assertRaisesRegex(wc.WeatherError, words):
                    wc.get_current({"q": "x"}, "key")

    def test_daily_gives_five_days_after_today(self):
        entries = [{"dt": i * 10800,
                    "main": {"temp_min": i, "temp_max": i + 1},
                    "weather": [{"main": "Clear", "description": "clear sky", "icon": "01n"}]}
                   for i in range(1, 49)]
        days = wc.summarise_daily(entries, 0, now=0)
        self.assertEqual(len(days), 5)
        self.assertEqual((days[0]["min"], days[0]["max"], days[0]["icon"]), (8, 16, "01d"))

    def test_hourly_returns_next_six(self):
        data = {"hourly": {"time": [i * 3600 for i in range(8)],
                           "temperature_2m": [20] * 8,
                           "weather_code": [0] * 8, "is_day": [1] * 8}}
        with patch.object(wc, "_get_json", return_value=data):
            hours = wc.get_hourly({"lat": 0, "lon": 0, "tz_offset": 0}, now=100)
        self.assertEqual([h["time"].hour for h in hours], [1, 2, 3, 4, 5, 6])

    def test_units(self):
        self.assertEqual(wc.format_temp(100, "F"), "212°F")
        self.assertEqual(wc.format_temp(21.4, "C"), "21°C")


if __name__ == "__main__":
    unittest.main()
