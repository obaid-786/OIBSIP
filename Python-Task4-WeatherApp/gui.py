"""Advanced tier: tkinter weather app with icons, forecasts and unit toggle."""
import io
import queue
import threading
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageTk

import weather_core as wc

BG, CARD, TEXT, MUTED = "#12263f", "#1d3a5f", "#ffffff", "#b8cbe3"
ACCENT, ERROR = "#ffb347", "#ff9a9a"


def label(parent, text="", size=10, color=TEXT, bold=False, **kw):
    font = ("Helvetica", size, "bold" if bold else "normal")
    return tk.Label(parent, text=text, font=font, fg=color, bg=parent["bg"], **kw)


def fetch_report(query, detect):
    """Runs in a worker thread: no tkinter calls allowed here."""
    detected = None
    if detect:
        query, detected = wc.detect_location()
    api_key = wc.load_api_key()
    report = {"current": wc.get_current(query, api_key), "detected": detected}

    # A failed forecast must not hide the current weather.
    for key, fetch in (("hourly", lambda: wc.get_hourly(report["current"])),
                       ("daily", lambda: wc.get_daily(report["current"], api_key))):
        try:
            report[key] = fetch()
        except wc.WeatherError as error:
            report[key] = []
            report[key + "_error"] = str(error)

    codes = {report["current"]["icon"]}
    codes.update(item["icon"] for item in report["hourly"] + report["daily"])
    report["icons"] = {}
    for code in codes:
        raw = wc.get_icon_bytes(code)
        if raw:
            try:
                report["icons"][code] = Image.open(io.BytesIO(raw)).convert("RGBA")
            except OSError:
                pass
    return report


class WeatherApp(tk.Tk):
    def __init__(self, auto_detect=True):
        super().__init__()
        self.title("Weather App")
        self.configure(bg=BG, padx=18, pady=14)
        self.minsize(660, 600)
        self.unit = "C"
        self.report = None
        self.request_id = 0
        self.results = queue.Queue()
        self.images = []  # keeps PhotoImage objects alive
        self._build()
        self.after(100, self._poll)
        if auto_detect:
            self.search(detect=True)

    def _build(self):
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x")
        self.entry = ttk.Entry(bar, font=("Helvetica", 13))
        self.entry.pack(side="left", fill="x", expand=True, ipady=3)
        self.entry.bind("<Return>", lambda _event: self.search())
        self.entry.focus()
        ttk.Button(bar, text="Get Weather", command=self.search).pack(side="left", padx=(8, 0))
        ttk.Button(bar, text="My Location",
                   command=lambda: self.search(detect=True)).pack(side="left", padx=(8, 0))
        self.unit_button = ttk.Button(bar, text="Switch to °F", command=self.toggle_unit)
        self.unit_button.pack(side="left", padx=(8, 0))

        self.status = label(self, "Enter a city name or ZIP code.", color=MUTED,
                            wraplength=620, justify="left", anchor="w")
        self.status.pack(fill="x", pady=8)

        self.current_panel = tk.Frame(self, bg=CARD, padx=14, pady=10)
        self.current_panel.pack(fill="x")
        label(self, "Next 6 hours", 12, bold=True, anchor="w").pack(fill="x", pady=(14, 6))
        self.hourly_panel = tk.Frame(self, bg=BG)
        self.hourly_panel.pack(fill="x")
        label(self, "Next 5 days", 12, bold=True, anchor="w").pack(fill="x", pady=(14, 6))
        self.daily_panel = tk.Frame(self, bg=BG)
        self.daily_panel.pack(fill="x")
        label(self, "Weather: OpenWeatherMap · Hourly forecast: Open-Meteo.com",
              8, MUTED).pack(side="bottom", pady=(12, 0))

    def set_status(self, message, color=MUTED):
        self.status.config(text=message, fg=color)

    def search(self, detect=False):
        query = None
        if not detect:
            try:
                query = wc.parse_location(self.entry.get())
            except wc.WeatherError as error:
                self.request_id += 1  # discard any search still in flight
                self.clear()
                self.set_status(str(error), ERROR)
                return
        self.request_id += 1
        self.set_status("Detecting your location..." if detect else "Loading...")
        threading.Thread(target=self._work, args=(self.request_id, query, detect),
                         daemon=True).start()

    def _work(self, request_id, query, detect):
        try:
            self.results.put((request_id, fetch_report(query, detect), None))
        except wc.WeatherError as error:
            self.results.put((request_id, None, str(error)))
        except Exception:
            self.results.put((request_id, None, "Something went wrong. Please try again."))

    def _poll(self):
        """Apply worker results on the main thread, ignoring outdated ones."""
        while not self.results.empty():
            request_id, report, error = self.results.get()
            if request_id != self.request_id:
                continue
            if error:
                self.clear()
                self.set_status(error, ERROR)
            else:
                self.show_report(report)
        self.after(100, self._poll)

    def clear(self):
        self.report = None
        self.images = []
        for panel in (self.current_panel, self.hourly_panel, self.daily_panel):
            for child in panel.winfo_children():
                child.destroy()
            panel.config(height=1)

    def show_report(self, report):
        self.clear()
        self.report = report
        if report["detected"]:
            self.entry.delete(0, "end")
            self.entry.insert(0, report["detected"])
            self.set_status("Location estimated from your IP address; it may be approximate.")
        else:
            self.set_status("Updated.")
        self.render()

    def toggle_unit(self):
        self.unit = "F" if self.unit == "C" else "C"
        self.unit_button.config(text="Switch to °C" if self.unit == "F" else "Switch to °F")
        if self.report:
            report = self.report
            self.clear()
            self.report = report
            self.render()  # re-draws from stored data; no new API calls

    def icon(self, parent, code, size):
        image = self.report["icons"].get(code)
        if image is None:
            return label(parent, "—", 16, MUTED)
        photo = ImageTk.PhotoImage(image.resize((size, size)), master=self)
        self.images.append(photo)
        return tk.Label(parent, image=photo, bg=parent["bg"])

    def card(self, panel, column):
        frame = tk.Frame(panel, bg=CARD, padx=6, pady=8)
        frame.grid(row=0, column=column, sticky="nsew", padx=3)
        panel.columnconfigure(column, weight=1, uniform="cards")
        return frame

    def render(self):
        now = self.report["current"]
        u = self.unit

        self.icon(self.current_panel, now["icon"], 100).pack(side="left")
        info = tk.Frame(self.current_panel, bg=CARD)
        info.pack(side="left", padx=12)
        label(info, f"{now['city']}, {now['country']}", 16, bold=True, anchor="w").pack(fill="x")
        label(info, wc.format_temp(now["temp"], u), 30, ACCENT, True, anchor="w").pack(fill="x")
        label(info, now["description"], 12, anchor="w").pack(fill="x")
        extra = tk.Frame(self.current_panel, bg=CARD)
        extra.pack(side="right")
        for text in (f"Feels like: {wc.format_temp(now['feels_like'], u)}",
                     f"Humidity: {now['humidity']}%",
                     f"Wind: {wc.format_wind(now['wind'], u)}"):
            label(extra, text, 11, anchor="w").pack(fill="x", pady=2)

        for i, hour in enumerate(self.report["hourly"]):
            frame = self.card(self.hourly_panel, i)
            label(frame, hour["time"].strftime("%H:%M"), color=MUTED).pack()
            self.icon(frame, hour["icon"], 50).pack()
            label(frame, wc.format_temp(hour["temp"], u), 12, bold=True).pack()

        for i, day in enumerate(self.report["daily"]):
            frame = self.card(self.daily_panel, i)
            label(frame, day["date"].strftime("%a %d %b"), color=MUTED).pack()
            self.icon(frame, day["icon"], 50).pack()
            label(frame, f"{wc.format_temp(day['max'], u)} / {wc.format_temp(day['min'], u)}",
                  11, bold=True).pack()
            label(frame, day["description"], 8, wraplength=105).pack()

        for key, panel in (("hourly", self.hourly_panel), ("daily", self.daily_panel)):
            if self.report.get(key + "_error"):
                label(panel, self.report[key + "_error"], color=ERROR,
                      wraplength=600).grid(row=0, column=0, sticky="w")


if __name__ == "__main__":
    WeatherApp().mainloop()
