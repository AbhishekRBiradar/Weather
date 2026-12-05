# Setup & Deployment Guide

This guide explains how to deploy the **Automated GitHub Profile Weather Dashboard** into your existing GitHub profile repository (`AbhishekRBiradar/AbhishekRBiradar`), configure `WEATHER_API_KEY`, test locally on Windows PowerShell, and troubleshoot common issues.

---

## 1. Obtain a WeatherAPI.com API Key

1. Visit [https://www.weatherapi.com/](https://www.weatherapi.com/) and click **Sign Up** to create a free account.
2. Verify your email address and log in to your WeatherAPI dashboard.
3. Copy your **API Key** from the dashboard homepage.
4. Keep this key private—never commit it to `README.md`, workflow files, or Python source files.

---

## 2. Add the Project Files to Your GitHub Profile Repository

Your profile repository is **`https://github.com/AbhishekRBiradar/AbhishekRBiradar`** (default branch: `main`).

1. Clone your profile repository (or open your local copy):

   ```powershell
   git clone https://github.com/AbhishekRBiradar/AbhishekRBiradar.git
   cd AbhishekRBiradar
   ```

2. Copy these files from this weather project into the root of your `AbhishekRBiradar` repository:
   - `.github/workflows/weather.yml`
   - `scripts/update_weather.py`
   - `requirements.txt` (optional reference file; no external packages required)

3. Add the weather markers to your existing `AbhishekRBiradar/README.md` **without deleting your existing content** (for example, near the bottom above your footer or below your GitHub Activity section):

   ```markdown
   <!-- WEATHER-START -->
   ### 🌦️ Today's Weather Forecast in My Hometown

   _Weather forecast updates automatically via GitHub Actions._
   <!-- WEATHER-END -->
   ```

   > **Important:** Ensure **both** `<!-- WEATHER-START -->` and `<!-- WEATHER-END -->` appear exactly once in that order. The script replaces only the text between those two markers and preserves everything outside them.

4. Commit and push the added files to `main`:

   ```powershell
   git add .github/workflows/weather.yml scripts/update_weather.py requirements.txt README.md
   git commit -m "feat: add automated WeatherAPI profile dashboard"
   git push origin main
   ```

---

## 3. Configure `WEATHER_API_KEY` in GitHub Secrets

1. Open **`https://github.com/AbhishekRBiradar/AbhishekRBiradar`** on GitHub.
2. Go to **Settings** → **Secrets and variables** → **Actions**.
3. Under the **Secrets** tab, click **New repository secret**.
4. Set:
   - **Name:** `WEATHER_API_KEY`
   - **Secret:** `<your WeatherAPI.com API key>`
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
- **GitHub cron note:** GitHub Actions scheduled workflows can experience a few minutes of queue delay at top-of-hour/half-hour UTC boundaries on public runners.

---

## 7. How to Change the City (or Timezone)

The default location is `Bengaluru, Karnataka, India` (`Asia/Kolkata`). You can change it without modifying Python code:

### Option A — GitHub Repository Variable (Recommended)
1. Go to **Settings** → **Secrets and variables** → **Actions** → **Variables** tab.
2. Click **New repository variable**.
3. Name: `WEATHER_CITY`, Value: e.g. `Mumbai, Maharashtra, India` or `London, United Kingdom`.
4. *(Optional)* Add `WEATHER_TIMEZONE` (e.g., `Europe/London`) if you want to override the timezone returned by WeatherAPI.

### Option B — Edit Workflow Fallback
In `.github/workflows/weather.yml`, update the fallback string:

```yaml
WEATHER_CITY: ${{ vars.WEATHER_CITY || 'Your City, State, Country' }}
```

---

## 8. Local Testing on Windows (PowerShell)

Verify syntax, run offline unit tests (zero API calls consumed), and optionally test a live update locally from PowerShell.

### A. Run Offline Unit Tests & Syntax Validation

```powershell
# Check Python version (3.12+ recommended)
python --version

# Validate Python syntax
python -m py_compile scripts/update_weather.py tests/test_update_weather.py

# Run full offline test suite using mock WeatherAPI data
python -m unittest discover -s tests -v
```

### B. Dry-Run With a Mock JSON File

Create or point to a mock WeatherAPI JSON file and preview without changing `README.md`:

```powershell
python scripts/update_weather.py --mock-file .\path\to\sample_forecast.json --dry-run
```

### C. Test With a Live WeatherAPI Key (PowerShell)

Use temporary session environment variables so your API key is never saved to disk or shell history in files:

```powershell
$env:WEATHER_API_KEY = "your_weatherapi_key_here"
$env:WEATHER_CITY = "Bengaluru, Karnataka, India"
$env:WEATHER_TIMEZONE = "Asia/Kolkata"

# Preview first without modifying README.md
python scripts/update_weather.py --dry-run

# Or update a copy of README.md safely
Copy-Item README.md README.test.md
python scripts/update_weather.py --readme README.test.md

# Clear the key from your PowerShell session when finished
Remove-Item Env:WEATHER_API_KEY
```

---

## 9. Troubleshooting Failed Workflows

| Symptom / Log Message | Likely Cause | Fix |
|---|---|---|
| `[ERROR] WEATHER_API_KEY is missing or empty.` | Secret not created or misspelled | Add `WEATHER_API_KEY` under **Settings → Secrets and variables → Actions → Secrets**. |
| `Authentication failed (HTTP 401, API code 2006/2008)` | Invalid, expired, or disabled WeatherAPI key | Verify the active key in your WeatherAPI dashboard and update the `WEATHER_API_KEY` secret. |
| `WeatherAPI quota, access, or rate limit error (HTTP 403/429, API code 2007)` | Monthly WeatherAPI free-tier call limit reached | Check usage in WeatherAPI dashboard; wait for reset or upgrade plan. |
| `Invalid WeatherAPI request or location (HTTP 400, API code 1006)` | `WEATHER_CITY` could not be resolved by WeatherAPI | Verify spelling (e.g., `Bengaluru, Karnataka, India` or `lat,lon`). |
| `WeatherAPI request timed out` / `Network error` | Temporary upstream outage or network issue | Re-run manually; existing valid `README.md` weather content is preserved automatically. |
| `[ERROR] Invalid weather markers in README` | Only one of `<!-- WEATHER-START -->` / `<!-- WEATHER-END -->` exists, markers are reversed, or duplicated | Ensure both markers exist once in `README.md` in the order `START` then `END`. |
| `remote: Permission to .../AbhishekRBiradar.git denied to github-actions[bot]` (`403`) | Repository Actions token lacks write permission or `main` branch protection blocks bots | Enable **Read and write permissions** under **Settings → Actions → General → Workflow permissions**, and verify branch protection rules don't block `github-actions[bot]`. |
| Workflow succeeds but shows `"No weather changes detected"` | Rendered weather output matched `README.md` byte-for-byte | Normal behavior when data hasn't changed since the previous run. |
