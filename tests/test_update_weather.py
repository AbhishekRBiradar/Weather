#!/usr/bin/env python3
"""Offline unit and integration tests for scripts/update_weather.py."""

from __future__ import annotations

import datetime as dt
import io
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import update_weather  # noqa: E402


def make_sample_payload(
    *,
    city: str = "Bengaluru",
    region: str = "Karnataka",
    country: str = "India",
    tz_id: str = "Asia/Kolkata",
    hours_count: int = 24,
) -> dict:
    """Build a realistic WeatherAPI forecast.json payload with IST-aligned UTC epochs."""
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30), name="IST")
    day_start_ist = dt.datetime(2026, 12, 5, 0, 0, tzinfo=ist)
    # 18:00 IST on 2026-12-05 -> 12:30 UTC
    current_ist = dt.datetime(2026, 12, 5, 18, 0, tzinfo=ist)

    sample_conditions = [
        ("Clear", "//cdn.weatherapi.com/weather/64x64/night/113.png"),
        ("Partly Cloudy", "//cdn.weatherapi.com/weather/64x64/day/116.png"),
        ("Sunny", "//cdn.weatherapi.com/weather/64x64/day/113.png"),
        ("Patchy rain nearby", "//cdn.weatherapi.com/weather/64x64/day/176.png"),
        ("Light rain", "//cdn.weatherapi.com/weather/64x64/night/296.png"),
    ]

    hours = []
    for hour in range(hours_count):
        hour_dt = day_start_ist + dt.timedelta(hours=hour)
        cond_text, cond_icon = sample_conditions[hour % len(sample_conditions)]
        if hour < 6 or hour >= 19:
            cond_icon = cond_icon.replace("/day/", "/night/")
        hours.append(
            {
                "time_epoch": int(hour_dt.timestamp()),
                "time": hour_dt.strftime("%Y-%m-%d %H:%M"),
                "temp_c": round(19.5 + (hour * 0.4 if hour <= 14 else (24 - hour) * 0.5), 1),
                "is_day": 1 if 6 <= hour < 19 else 0,
                "condition": {
                    "text": cond_text,
                    "icon": cond_icon,
                    "code": 1000 + hour,
                },
                "wind_kph": round(4.0 + (hour % 7) * 1.3, 1),
                "humidity": 55 + (hour % 20),
            }
        )

    return {
        "location": {
            "name": city,
            "region": region,
            "country": country,
            "lat": 12.98,
            "lon": 77.58,
            "tz_id": tz_id,
            "localtime_epoch": int(current_ist.timestamp()),
            "localtime": current_ist.strftime("%Y-%m-%d %H:%M"),
        },
        "current": {
            "last_updated_epoch": int(current_ist.timestamp()),
            "last_updated": current_ist.strftime("%Y-%m-%d %H:%M"),
            "temp_c": 24.5,
            "feelslike_c": 25.1,
            "humidity": 62,
            "wind_kph": 11.2,
            "condition": {
                "text": "Partly cloudy",
                "icon": "//cdn.weatherapi.com/weather/64x64/day/116.png",
                "code": 1003,
            },
        },
        "forecast": {
            "forecastday": [
                {
                    "date": "2026-12-05",
                    "date_epoch": int(day_start_ist.timestamp()),
                    "hour": hours,
                }
            ]
        },
    }


class TestWeatherParsingAndRendering(unittest.TestCase):
    def test_parses_and_renders_24_hours_in_ist(self) -> None:
        payload = make_sample_payload()
        forecast = update_weather.parse_weather_payload(payload)
        self.assertEqual(forecast.current.location_display, "Bengaluru, Karnataka, India")
        self.assertEqual(forecast.current.summary_location, "Bengaluru, India")
        self.assertEqual(forecast.current.date_str, "05/12/2026")
        self.assertEqual(forecast.current.last_updated_str, "05/12/2026 18:00 IST")
        self.assertEqual(forecast.current.icon_url, "https://cdn.weatherapi.com/weather/64x64/day/116.png")
        self.assertEqual(len(forecast.hourly), 24)

        rendered = update_weather.render_weather_section(forecast)
        self.assertIn("### 🌦️ Today's Weather Forecast in My Hometown", rendered)
        self.assertIn("<b>Bengaluru, Karnataka, India — 05/12/2026 (Partly cloudy)</b>", rendered)
        self.assertIn("<b>Temperature:</b> 24.5 °C (Feels like 25.1 °C)", rendered)
        self.assertIn("<b>Humidity:</b> 62%", rendered)
        self.assertIn("<b>Wind:</b> 11.2 km/h", rendered)
        self.assertIn("Last updated: 05/12/2026 18:00 IST", rendered)
        self.assertIn("<details>", rendered)
        self.assertIn("<summary><b>Bengaluru, India — 05/12/2026", rendered)
        self.assertIn("View hourly weather forecast</b></summary>", rendered)

        # Verify all 24 hours 00:00..23:00 and all 5 table rows exist.
        for hour in range(24):
            self.assertIn(f"<th>{hour:02d}:00</th>", rendered)
        for label in ("Hour", "Weather", "Condition", "Temperature", "Wind"):
            self.assertIn(f"<th>{label}</th>", rendered)

        self.assertEqual(rendered.count("<td align=\"center\"><img src=\"https://cdn.weatherapi.com/weather/64x64/"), 24)
        self.assertIn("19.5 °C", rendered)
        self.assertIn("4.0 kph", rendered)

    def test_timezone_conversion_and_override(self) -> None:
        payload = make_sample_payload()
        # Overriding to UTC shifts 18:00 IST (12:30 UTC) -> 12:30 UTC.
        forecast_utc = update_weather.parse_weather_payload(payload, timezone_override="UTC")
        self.assertEqual(forecast_utc.current.last_updated_str, "05/12/2026 12:30 UTC")

        with self.assertRaises(update_weather.ConfigurationError):
            update_weather.parse_weather_payload(payload, timezone_override="Invalid/Timezone_Name")

    def test_html_escaping_and_icon_validation(self) -> None:
        payload = make_sample_payload(city='<script>alert("x")</script>')
        payload["current"]["condition"]["text"] = 'Storm & "Lightning" <Severe>'
        payload["forecast"]["forecastday"][0]["hour"][0]["condition"]["text"] = '<b>Bad</b> & Rain'

        forecast = update_weather.parse_weather_payload(payload)
        rendered = update_weather.render_weather_section(forecast)

        self.assertNotIn("<script>", rendered)
        self.assertNotIn("<b>Bad</b>", rendered)
        self.assertIn("&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;", rendered)
        self.assertIn("Storm &amp; &quot;Lightning&quot; &lt;Severe&gt;", rendered)
        self.assertIn("&lt;b&gt;Bad&lt;/b&gt; &amp; Rain", rendered)

        bad_icon_payload = make_sample_payload()
        bad_icon_payload["current"]["condition"]["icon"] = "javascript:alert(1)"
        with self.assertRaises(update_weather.WeatherDataError):
            update_weather.parse_weather_payload(bad_icon_payload)


class TestReadmeMarkerHandling(unittest.TestCase):
    def test_replaces_only_between_markers_preserving_existing_content(self) -> None:
        original = (
            "# Abhishek Profile\n\n"
            "Intro SVG banner\n\n"
            "<!-- WEATHER-START -->\n"
            "Old weather block\n"
            "<!-- WEATHER-END -->\n\n"
            "Footer section stays untouched.\n"
        )
        updated = update_weather.update_readme_content(original, "New Weather Block")
        self.assertIn("# Abhishek Profile\n\nIntro SVG banner\n\n<!-- WEATHER-START -->", updated)
        self.assertIn("<!-- WEATHER-START -->\nNew Weather Block\n<!-- WEATHER-END -->", updated)
        self.assertIn("<!-- WEATHER-END -->\n\nFooter section stays untouched.\n", updated)
        self.assertNotIn("Old weather block", updated)

    def test_appends_when_both_markers_missing(self) -> None:
        original = "# Existing Profile\n\nCustom content here."
        updated = update_weather.update_readme_content(original, "Weather Content")
        self.assertTrue(updated.startswith("# Existing Profile\n\nCustom content here.\n\n<!-- WEATHER-START -->"))
        self.assertIn("Weather Content", updated)
        self.assertTrue(updated.endswith("<!-- WEATHER-END -->\n"))

    def test_errors_when_markers_malformed(self) -> None:
        only_start = "# Header\n<!-- WEATHER-START -->\nStuff\n"
        only_end = "# Header\n<!-- WEATHER-END -->\n"
        reversed_markers = "<!-- WEATHER-END -->\n<!-- WEATHER-START -->\n"
        duplicate_markers = (
            "<!-- WEATHER-START -->\n<!-- WEATHER-END -->\n"
            "<!-- WEATHER-START -->\n<!-- WEATHER-END -->\n"
        )
        for bad in (only_start, only_end, reversed_markers, duplicate_markers):
            with self.assertRaises(update_weather.ReadmeMarkerError):
                update_weather.update_readme_content(bad, "Weather Content")


class TestApiErrorsAndSafety(unittest.TestCase):
    def test_missing_api_key_fails_cleanly_without_touching_readme(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            readme = Path(tmpdir) / "README.md"
            initial = "# Keep Me\n<!-- WEATHER-START -->\nValid\n<!-- WEATHER-END -->\n"
            readme.write_text(initial, encoding="utf-8")

            stderr_buf = io.StringIO()
            with mock.patch.dict(os.environ, {"WEATHER_API_KEY": ""}, clear=False), \
                 mock.patch("sys.stderr", stderr_buf):
                exit_code = update_weather.run(["--readme", str(readme)])

            self.assertEqual(exit_code, 1)
            self.assertIn("WEATHER_API_KEY is missing", stderr_buf.getvalue())
            self.assertEqual(readme.read_text(encoding="utf-8"), initial)

    def test_http_auth_and_rate_limit_errors_redact_api_key(self) -> None:
        secret = "SUPER_SECRET_KEY_12345"
        for status, err_code, expected_text in (
            (401, 2006, "Authentication failed"),
            (403, 2007, "quota, access, or rate limit"),
            (429, 2007, "quota, access, or rate limit"),
            (400, 1006, "Invalid WeatherAPI request or location"),
        ):
            body = json.dumps({"error": {"code": err_code, "message": f"Error for key={secret}"}}).encode("utf-8")
            http_err = urllib.error.HTTPError(
                url=f"https://api.weatherapi.com/v1/forecast.json?key={secret}&q=Bengaluru",
                code=status,
                msg="Error",
                hdrs=None,
                fp=io.BytesIO(body),
            )
            with mock.patch("urllib.request.urlopen", side_effect=http_err):
                with self.assertRaises(update_weather.WeatherAPIError) as ctx:
                    update_weather.fetch_forecast(secret, "Bengaluru, Karnataka, India")
            msg = str(ctx.exception)
            self.assertIn(expected_text, msg)
            self.assertNotIn(secret, msg)

    def test_network_timeout_and_invalid_json_preserve_readme(self) -> None:
        secret = "SECRET_ABC_987"
        with tempfile.TemporaryDirectory() as tmpdir:
            readme = Path(tmpdir) / "README.md"
            initial = "# Profile\n<!-- WEATHER-START -->\nValid Existing Weather\n<!-- WEATHER-END -->\n"
            readme.write_text(initial, encoding="utf-8")

            for side_effect in (
                socket.timeout("timed out"),
                urllib.error.URLError(f"failed reaching ?key={secret}"),
            ):
                stderr_buf = io.StringIO()
                with mock.patch.dict(os.environ, {"WEATHER_API_KEY": secret}, clear=False), \
                     mock.patch("urllib.request.urlopen", side_effect=side_effect), \
                     mock.patch("sys.stderr", stderr_buf):
                    code = update_weather.run(["--readme", str(readme)])
                self.assertEqual(code, 1)
                self.assertNotIn(secret, stderr_buf.getvalue())
                self.assertEqual(readme.read_text(encoding="utf-8"), initial)

            # Invalid JSON response
            fake_resp = mock.MagicMock()
            fake_resp.status = 200
            fake_resp.read.return_value = b"{not-valid-json"
            fake_resp.__enter__.return_value = fake_resp
            fake_resp.__exit__.return_value = False

            stderr_buf = io.StringIO()
            with mock.patch.dict(os.environ, {"WEATHER_API_KEY": secret}, clear=False), \
                 mock.patch("urllib.request.urlopen", return_value=fake_resp), \
                 mock.patch("sys.stderr", stderr_buf):
                code = update_weather.run(["--readme", str(readme)])
            self.assertEqual(code, 1)
            self.assertIn("Invalid JSON", stderr_buf.getvalue())
            self.assertEqual(readme.read_text(encoding="utf-8"), initial)

    def test_malformed_payload_variants(self) -> None:
        # Missing hourly forecast (only 12 hours)
        incomplete_hours = make_sample_payload(hours_count=12)
        with self.assertRaises(update_weather.WeatherDataError):
            update_weather.parse_weather_payload(incomplete_hours)

        # Missing condition
        missing_cond = make_sample_payload()
        del missing_cond["forecast"]["forecastday"][0]["hour"][5]["condition"]
        with self.assertRaises(update_weather.WeatherDataError):
            update_weather.parse_weather_payload(missing_cond)

        # Invalid date/time
        bad_time = make_sample_payload()
        bad_time["forecast"]["forecastday"][0]["hour"][0]["time_epoch"] = None
        bad_time["forecast"]["forecastday"][0]["hour"][0]["time"] = "not-a-timestamp"
        with self.assertRaises(update_weather.WeatherDataError):
            update_weather.parse_weather_payload(bad_time)


class TestEndToEndCliAndWorkflow(unittest.TestCase):
    def test_cli_mock_file_updates_and_is_idempotent(self) -> None:
        payload = make_sample_payload()
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            mock_json = tmp / "mock.json"
            readme = tmp / "README.md"
            mock_json.write_text(json.dumps(payload), encoding="utf-8")
            readme.write_text(
                "# Abhishek R Biradar\n\n<!-- WEATHER-START -->\nPlaceholder\n<!-- WEATHER-END -->\n\nEnd.\n",
                encoding="utf-8",
            )

            first = subprocess.run(
                [sys.executable, str(PROJECT_ROOT / "scripts" / "update_weather.py"),
                 "--mock-file", str(mock_json), "--readme", str(readme)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(first.returncode, 0, msg=first.stderr)
            self.assertIn("[OK] Updated", first.stdout)
            content = readme.read_text(encoding="utf-8")
            self.assertIn("# Abhishek R Biradar", content)
            self.assertIn("End.", content)
            self.assertIn("Bengaluru, Karnataka, India — 05/12/2026", content)
            self.assertIn("<th>23:00</th>", content)

            second = subprocess.run(
                [sys.executable, str(PROJECT_ROOT / "scripts" / "update_weather.py"),
                 "--mock-file", str(mock_json), "--readme", str(readme)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(second.returncode, 0, msg=second.stderr)
            self.assertIn("already up to date", second.stdout)

    def test_repo_readme_accepts_dry_run_update(self) -> None:
        payload = make_sample_payload()
        with tempfile.TemporaryDirectory() as tmpdir:
            mock_json = Path(tmpdir) / "mock.json"
            mock_json.write_text(json.dumps(payload), encoding="utf-8")
            result = subprocess.run(
                [
                    sys.executable,
                    str(PROJECT_ROOT / "scripts" / "update_weather.py"),
                    "--mock-file",
                    str(mock_json),
                    "--readme",
                    str(PROJECT_ROOT / "README.md"),
                    "--dry-run",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("[DRY-RUN]", result.stdout)

    def test_workflow_yaml_structure_and_settings(self) -> None:
        workflow_path = PROJECT_ROOT / ".github" / "workflows" / "weather.yml"
        self.assertTrue(workflow_path.exists())
        text = workflow_path.read_text(encoding="utf-8")

        # YAML must not contain tabs.
        self.assertNotIn("\t", text)
        for lineno, line in enumerate(text.splitlines(), start=1):
            stripped = line.lstrip(" ")
            if not stripped or stripped.startswith("#"):
                continue
            indent = len(line) - len(stripped)
            self.assertEqual(indent % 2, 0, msg=f"Odd indentation on line {lineno}: {line!r}")

        self.assertIn('cron: "30 0,6,12 * * *"', text)
        self.assertIn("workflow_dispatch:", text)
        self.assertIn("contents: write", text)
        self.assertIn("concurrency:", text)
        self.assertIn("runs-on: ubuntu-latest", text)
        self.assertIn("actions/checkout@v4", text)
        self.assertIn("actions/setup-python@v5", text)
        self.assertIn('python-version: "3.12"', text)
        self.assertIn("secrets.WEATHER_API_KEY", text)
        self.assertIn("python scripts/update_weather.py", text)
        self.assertIn("git push", text)
        self.assertFalse(re.search(r"WEATHER_API_KEY\s*:\s*['\"]?[A-Za-z0-9]{16,}", text))


if __name__ == "__main__":
    unittest.main()
