# Automated GitHub Profile Weather Dashboard

A custom, lightweight Python + GitHub Actions project that automatically updates a live 24-hour weather forecast dashboard inside your GitHub profile `README.md` using [OpenWeatherMap](https://openweathermap.org/api).

Designed for [`AbhishekRBiradar`](https://github.com/AbhishekRBiradar) with default configuration for **Bengaluru, Karnataka, India (`Asia/Kolkata` / IST)**, and built solely with the **Python 3.12+ standard library** (no third-party packages or external template generators).

## Features

- **Custom Python 3.12+ implementation**: Uses only built-in modules (`urllib`, `json`, `datetime`, `zoneinfo`, `html`, `argparse`, `pathlib`).
- **OpenWeatherMap integration**: Resolves location via Geocoding `1.0`, fetches Current Weather `2.5`, and automatically uses One Call `3.0` (24 × 1-hour forecast) when subscribed or falls back seamlessly to the free `2.5/forecast` API (upcoming 24 hours in 3-hour steps).
- **Safe marker-based updates**: Updates only the content between the `WEATHER-START` and `WEATHER-END` HTML comment markers (see [README_WEATHER_SECTION.md](README_WEATHER_SECTION.md)), preserving all existing profile content.
- **GitHub-compatible Markdown + HTML**: Compact current summary above a collapsible `<details>` forecast table with OpenWeatherMap condition icons, descriptions, Celsius temperatures, and km/h wind speeds (`m/s × 3.6`).
- **Automated 3× daily schedule**: Runs at `06:00 AM`, `12:00 PM`, and `06:00 PM` IST (`30 0,6,12 * * *` UTC) and supports manual runs via `workflow_dispatch`.
- **Secure & resilient**: Never logs or embeds `OPENWEATHER_API_KEY` / `WEATHER_API_KEY`, validates all API responses, redacts secrets in error messages, and leaves valid existing README content untouched if an API request fails.

## Project Structure

```text
.
├── .github/
│   └── workflows/
│       └── weather.yml          # Scheduled & manual GitHub Actions workflow
├── scripts/
│   └── update_weather.py        # OpenWeatherMap client, validator, HTML/MD renderer & README updater
├── tests/
│   └── test_update_weather.py   # Offline unit test suite using mock OpenWeatherMap data
├── README.md                    # Repository README with live weather marker block
├── README_WEATHER_SECTION.md    # Drop-in marker template for your profile README.md
├── requirements.txt             # Standard-library only (no external packages needed)
└── SETUP.md                     # Step-by-step setup, PowerShell testing & troubleshooting guide
```

## Quick Start

See [SETUP.md](SETUP.md) for complete deployment, GitHub Secrets, PowerShell local testing, and troubleshooting instructions.

<!-- WEATHER-START -->
## #Today's Weather Forecast in My Hometown

<p>
<sub><b>Now:</b> 19.9 °C (Feels like 19.7 °C) &middot; <b>Humidity:</b> 66% &middot; <b>Wind:</b> 7.4 km/h &middot; Last updated: 06/12/2026 22:24 IST</sub>
</p>

<details open>
<summary><b>Bengaluru, India - 06/12/2026 (<img src="https://openweathermap.org/img/wn/04n@2x.png" width="25" height="25" alt="Overcast Clouds" /> Overcast Clouds)</b></summary>
<table>
<tr>
<th>Hour</th>
<td align="center">23:30</td>
<td align="center">02:30</td>
<td align="center">05:30</td>
<td align="center">08:30</td>
<td align="center">11:30</td>
<td align="center">14:30</td>
<td align="center">17:30</td>
<td align="center">20:30</td>
</tr>
<tr>
<th>Weather</th>
<td align="center"><img src="https://openweathermap.org/img/wn/04n@2x.png" width="40" height="40" alt="Overcast Clouds" /></td>
<td align="center"><img src="https://openweathermap.org/img/wn/04n@2x.png" width="40" height="40" alt="Broken Clouds" /></td>
<td align="center"><img src="https://openweathermap.org/img/wn/04n@2x.png" width="40" height="40" alt="Broken Clouds" /></td>
<td align="center"><img src="https://openweathermap.org/img/wn/04d@2x.png" width="40" height="40" alt="Overcast Clouds" /></td>
<td align="center"><img src="https://openweathermap.org/img/wn/04d@2x.png" width="40" height="40" alt="Overcast Clouds" /></td>
<td align="center"><img src="https://openweathermap.org/img/wn/04d@2x.png" width="40" height="40" alt="Broken Clouds" /></td>
<td align="center"><img src="https://openweathermap.org/img/wn/04d@2x.png" width="40" height="40" alt="Broken Clouds" /></td>
<td align="center"><img src="https://openweathermap.org/img/wn/04n@2x.png" width="40" height="40" alt="Broken Clouds" /></td>
</tr>
<tr>
<th>Condition</th>
<td align="center">Overcast Clouds</td>
<td align="center">Broken Clouds</td>
<td align="center">Broken Clouds</td>
<td align="center">Overcast Clouds</td>
<td align="center">Overcast Clouds</td>
<td align="center">Broken Clouds</td>
<td align="center">Broken Clouds</td>
<td align="center">Broken Clouds</td>
</tr>
<tr>
<th>Temperature</th>
<td align="center">19.9 °C</td>
<td align="center">19.5 °C</td>
<td align="center">18.1 °C</td>
<td align="center">19.8 °C</td>
<td align="center">26.6 °C</td>
<td align="center">27.8 °C</td>
<td align="center">27.1 °C</td>
<td align="center">24.5 °C</td>
</tr>
<tr>
<th>Wind</th>
<td align="center">10.3 kph</td>
<td align="center">8.2 kph</td>
<td align="center">7.6 kph</td>
<td align="center">8.8 kph</td>
<td align="center">13.0 kph</td>
<td align="center">13.5 kph</td>
<td align="center">12.1 kph</td>
<td align="center">14.3 kph</td>
</tr>
</table>
<div align="right"><sub>Updated at: 06/12/2026 22:24 IST - by <a href="https://github.com/AbhishekRBiradar/Weather">AbhishekRBiradar/Weather</a></sub></div>
</details>
<!-- WEATHER-END -->
