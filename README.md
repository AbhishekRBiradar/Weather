# Automated GitHub Profile Weather Dashboard

A custom, lightweight Python + GitHub Actions project that automatically updates a live 24-hour weather forecast dashboard inside your GitHub profile `README.md` using [WeatherAPI.com](https://www.weatherapi.com/).

Designed for [`AbhishekRBiradar`](https://github.com/AbhishekRBiradar) with default configuration for **Bengaluru, Karnataka, India (`Asia/Kolkata` / IST)**, and built solely with the **Python 3.12+ standard library** (no third-party packages or external template generators).

## Features

- **Custom Python 3.12+ implementation**: Uses only built-in modules (`urllib`, `json`, `datetime`, `zoneinfo`, `html`, `argparse`, `pathlib`).
- **Safe marker-based updates**: Updates only the content between the `WEATHER-START` and `WEATHER-END` HTML comment markers (see [README_WEATHER_SECTION.md](README_WEATHER_SECTION.md)), preserving all existing profile content.
- **GitHub-compatible Markdown + HTML**: Compact current summary above a collapsible `<details>` 24-hour (`00:00`–`23:00`) forecast table with WeatherAPI condition icons, descriptions, Celsius temperatures, and km/h wind speeds.
- **Automated 3× daily schedule**: Runs at `06:00 AM`, `12:00 PM`, and `06:00 PM` IST (`30 0,6,12 * * *` UTC) and supports manual runs via `workflow_dispatch`.
- **Secure & resilient**: Never logs or embeds `WEATHER_API_KEY`, validates all API responses, redacts secrets in error messages, and leaves valid existing README content untouched if an API request fails.

## Project Structure

```text
.
├── .github/
│   └── workflows/
│       └── weather.yml          # Scheduled & manual GitHub Actions workflow
├── scripts/
│   └── update_weather.py        # WeatherAPI client, validator, HTML/MD renderer & README updater
├── tests/
│   └── test_update_weather.py   # Offline unit test suite using mock WeatherAPI data
├── README.md                    # Repository README with live weather marker block
├── README_WEATHER_SECTION.md    # Drop-in marker template for your profile README.md
├── requirements.txt             # Standard-library only (no external packages needed)
└── SETUP.md                     # Step-by-step setup, PowerShell testing & troubleshooting guide
```

## Quick Start

See [SETUP.md](SETUP.md) for complete deployment, GitHub Secrets, PowerShell local testing, and troubleshooting instructions.

<!-- WEATHER-START -->
### 🌦️ Today's Weather Forecast in My Hometown

_Run the GitHub Actions workflow (`Update Weather Dashboard`) or execute `python scripts/update_weather.py` with `WEATHER_API_KEY` configured to populate live weather data._
<!-- WEATHER-END -->
