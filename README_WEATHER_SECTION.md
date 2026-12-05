# Weather Section Template for GitHub Profile `README.md`

Paste the two marker lines below anywhere in your existing `README.md` where you want the live weather forecast section to appear. Everything outside these markers will remain completely untouched.

```markdown
<!-- WEATHER-START -->
## #Today's Weather Forecast in My Hometown

_Weather data is updated automatically three times daily via GitHub Actions (06:00 AM, 12:00 PM, and 06:00 PM IST)._
<!-- WEATHER-END -->
```

## Rendered Layout Overview

When `scripts/update_weather.py` runs, it replaces only the content between `<!-- WEATHER-START -->` and `<!-- WEATHER-END -->` with live data from OpenWeatherMap:

1. **Section Heading**
   `## #Today's Weather Forecast in My Hometown`
2. **Compact Current Summary** (above the collapsible forecast)
   - Current temperature (`°C`), feels-like temperature (`°C`), humidity (`%`), wind speed (`km/h`), and last updated timestamp (`IST`)
3. **Collapsible Forecast (`<details open>` / `<summary>`)**
   - Summary line matching the reference layout: `City, Country - DD/MM/YYYY ([icon] Condition)`
   - 5-row HTML table immediately below `<summary>` (24 × 1-hour columns under One Call `3.0`, or 8 × 3-hour columns covering the next 24 hours under free `2.5/forecast`):
     - **Hour**: Local `HH:MM` timestamps (`IST`)
     - **Weather**: OpenWeatherMap condition icons (`https://openweathermap.org/img/wn/...@2x.png`)
     - **Condition**: Condition descriptions
     - **Temperature**: Forecast temperatures in `°C`
     - **Wind**: Forecast wind speeds converted from `m/s` to `kph`
   - Right-aligned update timestamp footer (`Updated at: ... - by AbhishekRBiradar/Weather`) inside `<details>`
