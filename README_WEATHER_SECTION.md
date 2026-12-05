# Weather Section Template for GitHub Profile `README.md`

Paste the two marker lines below anywhere in your existing `README.md` where you want the live weather forecast section to appear. Everything outside these markers will remain completely untouched.

```markdown
<!-- WEATHER-START -->
## #Today's Weather Forecast in My Hometown

_Weather data is updated automatically three times daily via GitHub Actions (06:00 AM, 12:00 PM, and 06:00 PM IST)._
<!-- WEATHER-END -->
```

## Rendered Layout Overview

When `scripts/update_weather.py` runs, it replaces only the content between `<!-- WEATHER-START -->` and `<!-- WEATHER-END -->` with live data from WeatherAPI.com:

1. **Section Heading**
   `## #Today's Weather Forecast in My Hometown`
2. **Compact Current Summary** (above the collapsible forecast)
   - Current temperature (`°C`), feels-like temperature (`°C`), humidity (`%`), wind speed (`km/h`), and last updated timestamp (`IST`)
3. **Collapsible Hourly Forecast (`<details open>` / `<summary>`)**
   - Summary line matching the reference layout: `City, Country - DD/MM/YYYY ([icon] Condition)`
   - 5-row × 24-hour (`00:00`–`23:00`) HTML table immediately below `<summary>`:
     - **Hour**: `00:00` through `23:00`
     - **Weather**: WeatherAPI condition icons
     - **Condition**: API condition descriptions
     - **Temperature**: Hourly values in `°C`
     - **Wind**: Hourly speeds in `kph`
   - Right-aligned update timestamp footer (`Updated at: ... - by AbhishekRBiradar/Weather`) inside `<details>`
