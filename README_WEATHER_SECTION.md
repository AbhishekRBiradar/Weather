# Weather Section Template for GitHub Profile `README.md`

Paste the two marker lines below anywhere in your existing `README.md` where you want the live weather forecast section to appear. Everything outside these markers will remain completely untouched.

```markdown
<!-- WEATHER-START -->
### 🌦️ Today's Weather Forecast in My Hometown

_Weather data is updated automatically three times daily via GitHub Actions (06:00 AM, 12:00 PM, and 06:00 PM IST)._
<!-- WEATHER-END -->
```

## Rendered Layout Overview

When `scripts/update_weather.py` runs, it replaces only the content between `<!-- WEATHER-START -->` and `<!-- WEATHER-END -->` with live data from WeatherAPI.com:

1. **Section Heading**
   `### 🌦️ Today's Weather Forecast in My Hometown`
2. **Compact Current Summary** (above the collapsible forecast)
   - Weather condition icon + Location (`Bengaluru, Karnataka, India`) + Date (`DD/MM/YYYY`) + Condition
   - Current temperature (`°C`), feels-like temperature (`°C`), condition, humidity (`%`), wind speed (`km/h`), and last updated timestamp (`IST`)
3. **Collapsible Hourly Forecast (`<details>` / `<summary>`)**
   - Summary line showing City & Country, Date, Weather Icon, Weather Condition, and `View hourly weather forecast`
   - 5-row × 24-hour (`00:00`–`23:00`) HTML table:
     - **Hour**: `00:00` through `23:00`
     - **Weather**: WeatherAPI condition icons
     - **Condition**: API condition descriptions
     - **Temperature**: Hourly values in `°C`
     - **Wind**: Hourly speeds in `kph`
   - Right-aligned update timestamp footer inside `<details>`
