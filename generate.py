#!/usr/bin/env python3
"""Generuje index.html (XHTML MP dla Siemens S65) z aktualna data i pogoda."""
import json, os, time, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

MIASTO = "Trzebinia"
LAT, LON = 50.1578, 19.4747
CACHE = "weather.json"
ST = "&#176;C"

DNI = ["poniedzialek", "wtorek", "sroda", "czwartek", "piatek", "sobota", "niedziela"]
DNI_K = ["Pn", "Wt", "Sr", "Cz", "Pt", "So", "Nd"]
MIES = ["", "stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca",
        "sierpnia", "wrzesnia", "pazdziernika", "listopada", "grudnia"]


def opis(c):
    if c == 0: return "bezchmurnie"
    if c <= 2: return "maly zachmurz."
    if c == 3: return "pochmurno"
    if c in (45, 48): return "mgla"
    if 51 <= c <= 57: return "mzawka"
    if 61 <= c <= 67: return "deszcz"
    if 71 <= c <= 77: return "snieg"
    if 80 <= c <= 82: return "przel. deszcz"
    if c in (85, 86): return "przel. snieg"
    if c >= 95: return "burza"
    return "-"


def ikona(c):
    if c == 0: return "slonce"
    if c <= 2: return "chmury_slonce"
    if c == 3: return "pochmurno"
    if c in (45, 48): return "mgla"
    if 51 <= c <= 67 or 80 <= c <= 82: return "deszcz"
    if 71 <= c <= 77 or c in (85, 86): return "snieg"
    if c >= 95: return "burza"
    return "pochmurno"


def pobierz():
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
           "&current=temperature_2m,apparent_temperature,weather_code,wind_speed_10m"
           "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
           "&timezone=Europe%%2FWarsaw&forecast_days=3&wind_speed_unit=kmh" % (LAT, LON))
    req = urllib.request.Request(url, headers={"User-Agent": "s65-centrum/1.0"})
    for proba in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                w = json.load(r)
            if "current" in w and "daily" in w:
                w["_czas"] = datetime.now(ZoneInfo("Europe/Warsaw")).strftime("%H:%M")
                with open(CACHE, "w", encoding="utf-8") as f:
                    json.dump(w, f)
                return w, False
        except Exception as ex:
            print("Blad pogody (proba %d): %s" % (proba + 1, ex))
            time.sleep(3)
    # fallback: ostatnia udana pogoda
    if os.path.exists(CACHE):
        with open(CACHE, encoding="utf-8") as f:
            return json.load(f), True
    return None, False


def main():
    now = datetime.now(ZoneInfo("Europe/Warsaw"))
    w, stare = pobierz()
    data = "%s, %d %s %d" % (DNI[now.weekday()], now.day, MIES[now.month], now.year)

    if w:
        c, d = w["current"], w["daily"]
        kod = c["weather_code"]
        pog = ('<img src="ikony/%s.gif" alt="%s" width="40" height="40"/><br/>\n'
               "<b>%d%s</b> (odcz. %d%s)<br/>\n%s, wiatr %d km/h<br/>\n" % (
                   ikona(kod), opis(kod),
                   round(c["temperature_2m"]), ST,
                   round(c["apparent_temperature"]), ST,
                   opis(kod), round(c["wind_speed_10m"])))
        if stare:
            pog += "(dane z %s)<br/>\n" % w.get("_czas", "?")
        pog += "<br/>\n"
        for i in range(3):
            dt = datetime.strptime(d["time"][i], "%Y-%m-%d")
            nazwa = "Dzis" if i == 0 else "Jutro" if i == 1 else DNI_K[dt.weekday()]
            pog += "%s: %d/%d%s, %s, opady %d%%<br/>\n" % (
                nazwa, round(d["temperature_2m_min"][i]), round(d["temperature_2m_max"][i]), ST,
                opis(d["weather_code"][i]), round(d["precipitation_probability_max"][i] or 0))
    else:
        pog = "Brak danych o pogodzie.<br/>\n"

    html = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html PUBLIC "-//WAPFORUM//DTD XHTML Mobile 1.0//EN" "http://www.wapforum.org/DTD/xhtml-mobile10.dtd">
<html xmlns="http://www.w3.org/1999/xhtml">
<head>
<title>Centrum</title>
</head>
<body>
<p><b>%(godz)s</b> (stan na)<br/>
%(data)s</p>
<hr/>
<p><b>Pogoda: %(miasto)s</b><br/>
%(pog)s</p>
<hr/>
<p><b>Skroty</b><br/>
<a href="http://m.wikipedia.org" accesskey="1">1. Wikipedia</a><br/>
<a href="http://wap.google.com" accesskey="2">2. Google</a><br/>
<a href="http://m.onet.pl" accesskey="3">3. Onet</a><br/>
<a href="http://m.wp.pl" accesskey="4">4. WP</a><br/>
<a href="http://frogfind.com" accesskey="5">5. FrogFind</a><br/>
<a href="http://dedomil.net" accesskey="6">6. Dedomil (Java)</a></p>
</body>
</html>
""" % {"godz": now.strftime("%H:%M"), "data": data, "miasto": MIASTO, "pog": pog}

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)


if __name__ == "__main__":
    main()
