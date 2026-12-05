# Setup & Deployment Guide

This guide explains how to deploy the **Automated GitHub Profile Weather Dashboard** (powered by **OpenWeatherMap**) into your existing GitHub profile repository (`AbhishekRBiradar/AbhishekRBiradar`), configure your API key secret, test locally on Windows PowerShell, and troubleshoot common issues.

---

## 1. Obtain an OpenWeatherMap API Key

1. Visit [https://openweathermap.org/api](https://openweathermap.org/api) and create a free account.
2. Open **My API keys** in your OpenWeatherMap account dashboard and copy your key.
3. **Important activation delay:** Newly created OpenWeatherMap API keys take **10 minutes to 2 hours** before returning HTTP `200` (before activation, OpenWeatherMap returns HTTP `401 Invalid API key`).
4. **Forecast resolution note:**
   - Standard free OpenWeatherMap keys include **Geocoding `1.0`**, **Current Weather `2.5`**, and **5-Day / 3-Hour Forecast `2.5`** (8 × 3-hour slots covering the next 24 hours).
   - If you also activate **One Call API 3.0** (`1,000` free calls/day with billing enabled), `scripts/update_weather.py` automatically detects it in `auto` mode and renders **24 × 1-hour** columns.
5. Keep your API key private—never commit it to `README.md`, workflow files, or Python source files.

---

## 2. Add the Project Files to Your GitHub Profile Repository

Your profile repository is **`https://github.com/AbhishekRBiradar/AbhishekRBiradar`** (default branch: `main`).

1. Clone your profile repository (or open your local copy):

   ```powershell
   git clone https://github.com/AbhishekRBiradar/AbhishekRBiradar.git
   cd AbhishekRBiradar
   ```

2. Copy these files from this repository into the root of your `AbhishekRBiradar` repository:
   - `.github/workflows/weather.yml`
   - `scripts/update_weather.py`
   - `requirements.txt` (optional reference file; no external packages required)

3. Add the weather markers to your existing `AbhishekRBiradar/README.md` **without deleting your existing content**:

   ```markdown
   <!-- WEATHER-START -->
   ## #Today's Weather Forecast in My Hometown

   _Weather forecast updates automatically via GitHub Actions._
   <!-- WEATHER-END -->
   ```

   > **Important:** Ensure **both** `<!-- WEATHER-START -->` and `<!-- WEATHER-END -->` appear exactly once in that order. The script replaces only the text between those two markers and preserves everything outside them.

4. Commit and push the added files to `main`:

   ```powershell
   git add .github/workflows/weather.yml scripts/update_weather.py requirements.txt README.md
   git commit -m "feat: add automated OpenWeatherMap profile dashboard"
   git push origin main
   ```

---

## 3. Configure `OPENWEATHER_API_KEY` (or `WEATHER_API_KEY`) in GitHub Secrets

1. Open **`https://github.com/AbhishekRBiradar/AbhishekRBiradar`** on GitHub.
2. Go to **Settings** → **Secrets and variables** → **Actions**.
3. Under the **Secrets** tab, click **New repository secret**.
4. Set:
   - **Name:** `OPENWEATHER_API_KEY` *(or `WEATHER_API_KEY` — the workflow supports either name)*
   - **Secret:** `<your active OpenWeatherMap API key>`
5. Click **Add secret**.

---

## 4. Enable GitHub Actions Write Permissions

The workflow already declares `permissions: contents: write` in `.github/workflows/weather.yml`, and your repository settings must also permit workflows to push commits:

1. In your repository on GitHub, go to **Settings** → **Actions** → **General**.
2. Scroll down to **Workflow permissions**.
3. Select **Read and write permissions**.
4. Click **Save**.

---

## 5. Run the Workflow Manually

1. Open the **Actions** tab in your `AbhishekRBiradar/AbhishekRBiradar` repository.
2. Select **Update Weather Dashboard** from the left sidebar.
3. Click **Run workflow** → choose branch `main` → click **Run workflow**.
4. Wait ~15–30 seconds for the job to finish and refresh your GitHub profile page (`https://github.com/AbhishekRBiradar`) to see the live Bengaluru weather dashboard.

---

## 6. How Automatic Scheduling Works

The workflow in `.github/workflows/weather.yml` uses:

```yaml
on:
  schedule:
    - cron: "30 0,6,12 * * *"
  workflow_dispatch:
```

GitHub Actions schedules run in **UTC**, and IST is **UTC+05:30**:

| India Standard Time (IST) | UTC Cron Time | Purpose |
|---|---|---|
| `06:00 AM IST` | `00:30 UTC` | Morning forecast update |
| `12:00 PM IST` | `06:30 UTC` | Midday forecast update |
| `06:00 PM IST` | `12:30 UTC` | Evening forecast update |

- **No-op protection:** If the rendered weather block has not changed since the previous run, the workflow skips creating a commit.
- **Concurrency protection:** `concurrency` prevents parallel workflow runs from conflicting while pushing to `README.md`.

---

## 7. How to Change the City, Timezone, or Forecast Mode

The default location is `Bengaluru, Karnataka, India` (`Asia/Kolkata`). You can customize behavior using **Settings → Secrets and variables → Actions → Variables**:

- `WEATHER_CITY`: e.g., `Bengaluru,IN`, `Mumbai, Maharashtra, India`, `London,GB`, or coordinates `12.9716,77.5946`.
- `WEATHER_TIMEZONE`: optional IANA timezone override (e.g., `Europe/London`).
- `WEATHER_OWM_MODE`: `auto` (default: uses One Call `3.0` if active on your key, else falls back to `2.5/forecast`), `forecast25`, or `onecall30`.

---

## 8. Local Testing on Windows (PowerShell)

Verify syntax, run offline unit tests (zero API calls consumed), and optionally test a live update locally from PowerShell.

### A. Run Offline Unit Tests & Syntax Validation

```powershell
# Check Python version (3.12+ recommended)
python --version

# Validate Python syntax
python -m py_compile scripts/update_weather.py tests/test_update_weather.py

# Run full offline test suite using mock OpenWeatherMap data
python -m unittest discover -s tests -v
```

### B. Dry-Run With a Mock JSON File

```powershell
python scripts/update_weather.py --mock-file .\path\to\sample_owm_bundle.json --dry-run
```

### C. Test With a Live OpenWeatherMap Key (PowerShell)

Use temporary session environment variables so your API key is never saved to disk:

```powershell
$env:OPENWEATHER_API_KEY = "your_openweathermap_key_here"
$env:WEATHER_CITY = "Bengaluru, Karnataka, India"
$env:WEATHER_TIMEZONE = "Asia/Kolkata"

# Preview first without modifying README.md
python scripts/update_weather.py --dry-run

# Or update a copy of README.md safely
Copy-Item README.md README.test.md
python scripts/update_weather.py --readme README.test.md

# Clear the key from your PowerShell session when finished
Remove-Item Env:OPENWEATHER_API_KEY
```

---

## 9. Troubleshooting Failed Workflows

| Symptom / Log Message | Likely Cause | Fix |
|---|---|---|
| `[ERROR] OPENWEATHER_API_KEY / WEATHER_API_KEY is missing or empty.` | Secret not created or misspelled | Add `OPENWEATHER_API_KEY` (or `WEATHER_API_KEY`) under **Settings → Secrets and variables → Actions → Secrets**. |
| `OpenWeatherMap authentication failed (HTTP 401, cod=401)` | Newly generated OpenWeatherMap key not yet active, or invalid key | Wait 10–120 minutes after creating a new OpenWeatherMap key, verify the active key in your OpenWeatherMap dashboard, and update the secret. |
| `OpenWeatherMap quota or rate limit exceeded (HTTP 403/429)` | Free tier call limit reached (60 calls/min or 1,000/day on One Call 3.0) | Wait for quota reset or set repository variable `WEATHER_OWM_MODE=forecast25` to skip `3.0/onecall`. |
| `OpenWeatherMap could not find a location matching ...` | Unrecognized city query format | Try `City,CountryCode` (e.g., `Bengaluru,IN`) or `lat,lon` coordinates. |
| `OpenWeatherMap request timed out` / `Network error` | Temporary upstream outage or network issue | Re-run manually; existing valid `README.md` weather content is preserved automatically. |
| `[ERROR] Invalid weather markers in README` | Only one of `<!-- WEATHER-START -->` / `<!-- WEATHER-END -->` exists, markers are reversed, or duplicated | Ensure both markers exist once in `README.md` in the order `START` then `END`. |
| `remote: Permission to .../AbhishekRBiradar.git denied to github-actions[bot]` (`403`) | Repository Actions token lacks write permission or branch protection blocks bots | Enable **Read and write permissions** under **Settings → Actions → General → Workflow permissions**. |
