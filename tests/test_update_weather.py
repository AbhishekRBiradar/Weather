#!/usr/bin/env python3
"""Offline unit and integration tests for OpenWeatherMap scripts/update_weather.py."""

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


def make_owm_onecall_bundle(
    *,
    city: str = "Bengaluru",
    state: str = "Karnataka",
    country: str = "IN",
    tz_id: str = "Asia/Kolkata",
    hours_count: int = 24,
) -> dict:
    """Build a realistic OpenWeatherMap Geocoding + 2.5 Current + 3.0 One Call bundle."""
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30), name="IST")
    day_start_ist = dt.datetime(2026, 12, 6, 0, 0, tzinfo=ist)
    current_ist = dt.datetime(2026, 12, 6, 0, 15, tzinfo=ist)

    conditions = [
        ("overcast clouds", "04n"),
        ("few clouds", "02n"),
        ("clear sky", "01d"),
        ("scattered clouds", "03d"),
        ("light rain", "10d"),
    ]

    hourly = []
    for hour in range(hours_count):
        hour_dt = day_start_ist + dt.timedelta(hours=hour)
        desc, icon = conditions[hour % len(conditions)]
        hourly.append(
            {
                "dt": int(hour_dt.timestamp()),
                "temp": round(19.0 + (hour * 0.4 if hour <= 14 else (24 - hour) * 0.45), 1),
                "feels_like": 19.5,
                "humidity": 75,
                "wind_speed": round(2.0 + (hour % 5) * 0.5, 2),  # m/s
                "weather": [{"id": 800 + hour, "main": "Clouds", "description": desc, "icon": icon}],
            }
        )

    return {
        "provider": "openweathermap",
        "location": {
            "name": city,
            "state": state,
            "country": country,
            "lat": 12.9767936,
            "lon": 77.590082,
        },
        "current": {
            "dt": int(current_ist.timestamp()),
            "timezone": 19800,
            "name": city,
            "sys": {"country": country},
            "main": {"temp": 19.5, "feels_like": 19.7, "humidity": 81},
            "wind": {"speed": 2.7},  # 2.7 m/s * 3.6 = 9.72 -> 9.7 km/h
            "weather": [{"id": 804, "main": "Clouds", "description": "overcast clouds", "icon": "04n"}],
        },
        "onecall": {
            "lat": 12.9767936,
            "lon": 77.590082,
            "timezone": tz_id,
            "timezone_offset": 19800,
            "current": {
                "dt": int(current_ist.timestamp()),
                "temp": 19.5,
                "feels_like": 19.7,
                "humidity": 81,
                "wind_speed": 2.7,
                "weather": [{"id": 804, "main": "Clouds", "description": "overcast clouds", "icon": "04n"}],
            },
            "hourly": hourly,
        },
        "forecast25": None,
    }


def make_owm_forecast25_bundle(*, steps_count: int = 8) -> dict:
    """Build a standard free-tier OpenWeatherMap Geocoding + 2.5 Weather + 2.5 Forecast bundle."""
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30), name="IST")
    start_ist = dt.datetime(2026, 12, 6, 2, 30, tzinfo=ist)
    current_ist = dt.datetime(2026, 12, 6, 0, 15, tzinfo=ist)

    forecast_list = []
    for idx in range(steps_count):
        step_dt = start_ist + dt.timedelta(hours=idx * 3)
        forecast_list.append(
            {
                "dt": int(step_dt.timestamp()),
                "main": {"temp": round(18.5 + idx * 1.1, 1), "feels_like": 19.0, "humidity": 70},
                "wind": {"speed": round(2.5 + idx * 0.2, 2)},  # m/s
                "weather": [{"id": 803, "main": "Clouds", "description": "broken clouds", "icon": "04d"}],
            }
        )

    return {
        "provider": "openweathermap",
        "location": {
            "name": "Bengaluru",
            "state": "Karnataka",
            "country": "IN",
            "lat": 12.9767936,
            "lon": 77.590082,
        },
        "current": {
            "dt": int(current_ist.timestamp()),
            "timezone": 19800,
            "name": "Bengaluru",
            "sys": {"country": "IN"},
            "main": {"temp": 19.5, "feels_like": 19.7, "humidity": 81},
            "wind": {"speed": 2.7},
            "weather": [{"id": 804, "main": "Clouds", "description": "overcast clouds", "icon": "04n"}],
        },
        "onecall": None,
        "forecast25": {
            "city": {"name": "Bengaluru", "country": "IN", "timezone": 19800},
            "list": forecast_list,
        },
    }


class TestOpenWeatherParsingAndRendering(unittest.TestCase):
    def test_parses_and_renders_onecall_24_hours_with_ms_to_kph(self) -> None:
        payload = make_owm_onecall_bundle()
        forecast = update_weather.parse_weather_payload(payload)

        self.assertEqual(forecast.current.location_display, "Bengaluru, Karnataka, India")
        self.assertEqual(forecast.current.summary_location, "Bengaluru, India")
        self.assertEqual(forecast.current.date_str, "06/12/2026")
        self.assertEqual(forecast.current.last_updated_str, "06/12/2026 00:15 IST")
        self.assertEqual(forecast.current.condition_text, "Overcast Clouds")
        self.assertEqual(forecast.current.icon_url, "https://openweathermap.org/img/wn/04n@2x.png")
        self.assertAlmostEqual(forecast.current.wind_kph, 9.72, places=2)
        self.assertEqual(len(forecast.hourly), 24)

        rendered = update_weather.render_weather_section(forecast)
        self.assertIn("## #Today's Weather Forecast in My Hometown", rendered)
        self.assertIn("<b>Now:</b> 19.5 °C (Feels like 19.7 °C)", rendered)
        self.assertIn("<b>Humidity:</b> 81%", rendered)
        self.assertIn("<b>Wind:</b> 9.7 km/h", rendered)
        self.assertIn("Last updated: 06/12/2026 00:15 IST", rendered)
        self.assertIn("<details open>", rendered)
        self.assertIn("<summary><b>Bengaluru, India - 06/12/2026 (", rendered)
        self.assertIn("Overcast Clouds)</b></summary>", rendered)
        self.assertIn("https://github.com/AbhishekRBiradar/Weather", rendered)

        for hour in range(24):
            self.assertIn(f'<td align="center">{hour:02d}:00</td>', rendered)
        for label in ("Hour", "Weather", "Condition", "Temperature", "Wind"):
            self.assertIn(f"<th>{label}</th>", rendered)
        self.assertEqual(rendered.count('<td align="center"><img src="https://openweathermap.org/img/wn/'), 24)
        self.assertIn("7.2 kph", rendered)  # 2.0 m/s * 3.6 = 7.2 kph

    def test_parses_and_renders_free_forecast25_bundle(self) -> None:
        payload = make_owm_forecast25_bundle()
        forecast = update_weather.parse_weather_payload(payload)
        self.assertEqual(len(forecast.hourly), 8)
        self.assertEqual(forecast.hourly[0].hour_label, "02:30")
        self.assertAlmostEqual(forecast.hourly[0].wind_kph, 9.0, places=2)  # 2.5 m/s * 3.6
        rendered = update_weather.render_weather_section(forecast)
        self.assertIn('<td align="center">02:30</td>', rendered)
        self.assertIn("Broken Clouds", rendered)
        self.assertIn("9.0 kph", rendered)

    def test_timezone_override_and_query_candidates(self) -> None:
        payload = make_owm_onecall_bundle()
        forecast_utc = update_weather.parse_weather_payload(payload, timezone_override="UTC")
        # 2026-12-06 00:15 IST == 2026-12-05 18:45 UTC
        self.assertEqual(forecast_utc.current.last_updated_str, "05/12/2026 18:45 UTC")

        with self.assertRaises(update_weather.ConfigurationError):
            update_weather.parse_weather_payload(payload, timezone_override="Invalid/Timezone")

        self.assertEqual(
            update_weather._build_owm_query_candidates("Bengaluru, Karnataka, India"),
            ["Bengaluru,IN", "Bengaluru,Karnataka,IN", "Bengaluru"],
        )
        self.assertEqual(update_weather._parse_lat_lon("12.9716, 77.5946"), (12.9716, 77.5946))

    def test_html_escaping_and_icon_validation(self) -> None:
        payload = make_owm_onecall_bundle(city='<script>alert("x")</script>')
        payload["current"]["weather"][0]["description"] = 'storm & "lightning" <severe>'
        payload["onecall"]["hourly"][0]["weather"][0]["description"] = '<b>bad</b> & rain'

        forecast = update_weather.parse_weather_payload(payload)
        rendered = update_weather.render_weather_section(forecast)

        self.assertNotIn("<script>", rendered)
        self.assertNotIn("<b>Bad</b>", rendered)
        self.assertIn("&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;", rendered)
        self.assertIn("Storm &amp; &quot;Lightning&quot; &lt;Severe&gt;", rendered)
        self.assertIn("&lt;B&gt;Bad&lt;/B&gt; &amp; Rain", rendered)

        bad_icon_payload = make_owm_onecall_bundle()
        bad_icon_payload["current"]["weather"][0]["icon"] = "javascript:alert(1)"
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
        self.assertIn("<!-- WEATHER-START -->\nNew Weather Block\n<!-- WEATHER-END -->", updated)
        self.assertIn("Footer section stays untouched.\n", updated)
        self.assertNotIn("Old weather block", updated)

    def test_appends_when_both_markers_missing(self) -> None:
        original = "# Existing Profile\n\nCustom content."
        updated = update_weather.update_readme_content(original, "Weather Content")
        self.assertTrue(updated.startswith("# Existing Profile\n\nCustom content.\n\n<!-- WEATHER-START -->"))
        self.assertTrue(updated.endswith("<!-- WEATHER-END -->\n"))

    def test_errors_when_markers_malformed(self) -> None:
        for bad in (
            "<!-- WEATHER-START -->\nStuff\n",
            "<!-- WEATHER-END -->\n",
            "<!-- WEATHER-END -->\n<!-- WEATHER-START -->\n",
            "<!-- WEATHER-START --><!-- WEATHER-END --><!-- WEATHER-START --><!-- WEATHER-END -->",
        ):
            with self.assertRaises(update_weather.ReadmeMarkerError):
                update_weather.update_readme_content(bad, "Weather Content")


class TestOpenWeatherApiErrorsAndFallback(unittest.TestCase):
    def test_missing_api_key_fails_cleanly_without_touching_readme(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            readme = Path(tmpdir) / "README.md"
            initial = "# Keep Me\n<!-- WEATHER-START -->\nValid\n<!-- WEATHER-END -->\n"
            readme.write_text(initial, encoding="utf-8")

            stderr_buf = io.StringIO()
            with mock.patch.dict(os.environ, {"OPENWEATHER_API_KEY": "", "WEATHER_API_KEY": ""}, clear=False), \
                 mock.patch("sys.stderr", stderr_buf):
                exit_code = update_weather.run(["--readme", str(readme)])

            self.assertEqual(exit_code, 1)
            self.assertIn("missing or empty", stderr_buf.getvalue())
            self.assertEqual(readme.read_text(encoding="utf-8"), initial)

    def test_fetch_forecast_falls_back_to_25_when_onecall30_returns_401(self) -> None:
        secret = "OWM_SECRET_KEY_12345"
        geo_body = json.dumps([{"name": "Bengaluru", "state": "Karnataka", "country": "IN", "lat": 12.97, "lon": 77.59}]).encode()
        cur_body = json.dumps(make_owm_forecast25_bundle()["current"]).encode()
        fc_body = json.dumps(make_owm_forecast25_bundle()["forecast25"]).encode()

        def fake_urlopen(req, timeout=15):
            url = req.full_url
            if "/geo/1.0/direct" in url:
                resp = mock.MagicMock(status=200)
                resp.read.return_value = geo_body
                resp.__enter__.return_value = resp
                return resp
            if "/data/2.5/weather" in url:
                resp = mock.MagicMock(status=200)
                resp.read.return_value = cur_body
                resp.__enter__.return_value = resp
                return resp
            if "/data/3.0/onecall" in url:
                raise urllib.error.HTTPError(
                    url=url,
                    code=401,
                    msg="Unauthorized",
                    hdrs=None,
                    fp=io.BytesIO(b'{"cod":401,"message":"One Call 3.0 subscription required"}'),
                )
            if "/data/2.5/forecast" in url:
                resp = mock.MagicMock(status=200)
                resp.read.return_value = fc_body
                resp.__enter__.return_value = resp
                return resp
            raise AssertionError(f"Unexpected URL: {url}")

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            bundle = update_weather.fetch_forecast(secret, "Bengaluru, Karnataka, India")

        self.assertIsNone(bundle["onecall"])
        self.assertIsNotNone(bundle["forecast25"])
        parsed = update_weather.parse_weather_payload(bundle)
        self.assertEqual(len(parsed.hourly), 8)

    def test_http_errors_redact_appid_secret(self) -> None:
        secret = "SUPER_SECRET_OWM_KEY"
        for status, cod, expected_text in (
            (401, 401, "OpenWeatherMap authentication failed"),
            (429, 429, "quota or rate limit"),
            (404, "404", "Invalid OpenWeatherMap request or location"),
        ):
            body = json.dumps({"cod": cod, "message": f"Failed for appid={secret}"}).encode("utf-8")
            http_err = urllib.error.HTTPError(
                url=f"https://api.openweathermap.org/data/2.5/weather?appid={secret}&q=Bengaluru",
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

    def test_timeout_network_and_invalid_json_preserve_readme(self) -> None:
        secret = "SECRET_OWM_987"
        with tempfile.TemporaryDirectory() as tmpdir:
            readme = Path(tmpdir) / "README.md"
            initial = "# Profile\n<!-- WEATHER-START -->\nValid Existing Weather\n<!-- WEATHER-END -->\n"
            readme.write_text(initial, encoding="utf-8")

            for side_effect in (
                socket.timeout("timed out"),
                urllib.error.URLError(f"failed reaching ?appid={secret}"),
            ):
                stderr_buf = io.StringIO()
                with mock.patch.dict(os.environ, {"OPENWEATHER_API_KEY": secret}, clear=False), \
                     mock.patch("urllib.request.urlopen", side_effect=side_effect), \
                     mock.patch("sys.stderr", stderr_buf):
                    code = update_weather.run(["--readme", str(readme)])
                self.assertEqual(code, 1)
                self.assertNotIn(secret, stderr_buf.getvalue())
                self.assertEqual(readme.read_text(encoding="utf-8"), initial)

            fake_resp = mock.MagicMock(status=200)
            fake_resp.read.return_value = b"{bad-json"
            fake_resp.__enter__.return_value = fake_resp
            fake_resp.__exit__.return_value = False

            stderr_buf = io.StringIO()
            with mock.patch.dict(os.environ, {"OPENWEATHER_API_KEY": secret}, clear=False), \
                 mock.patch("urllib.request.urlopen", return_value=fake_resp), \
                 mock.patch("sys.stderr", stderr_buf):
                code = update_weather.run(["--readme", str(readme)])
            self.assertEqual(code, 1)
            self.assertIn("Invalid JSON", stderr_buf.getvalue())
            self.assertEqual(readme.read_text(encoding="utf-8"), initial)

    def test_malformed_payload_variants(self) -> None:
        incomplete_onecall = make_owm_onecall_bundle(hours_count=10)
        with self.assertRaises(update_weather.WeatherDataError):
            update_weather.parse_weather_payload(incomplete_onecall)

        missing_cond = make_owm_onecall_bundle()
        missing_cond["onecall"]["hourly"][3]["weather"] = []
        with self.assertRaises(update_weather.WeatherDataError):
            update_weather.parse_weather_payload(missing_cond)

        bad_time = make_owm_onecall_bundle()
        bad_time["onecall"]["hourly"][0]["dt"] = "bad-timestamp"
        with self.assertRaises(update_weather.WeatherDataError):
            update_weather.parse_weather_payload(bad_time)


class TestEndToEndCliAndWorkflow(unittest.TestCase):
    def test_cli_mock_file_updates_and_is_idempotent(self) -> None:
        payload = make_owm_onecall_bundle()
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
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(first.returncode, 0, msg=first.stderr)
            self.assertIn("[OK] Updated", first.stdout)
            content = readme.read_text(encoding="utf-8")
            self.assertIn("Bengaluru, India - 06/12/2026", content)
            self.assertIn('<td align="center">23:00</td>', content)

            second = subprocess.run(
                [sys.executable, str(PROJECT_ROOT / "scripts" / "update_weather.py"),
                 "--mock-file", str(mock_json), "--readme", str(readme)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(second.returncode, 0, msg=second.stderr)
            self.assertIn("already up to date", second.stdout)

    def test_repo_readme_accepts_dry_run_update(self) -> None:
        payload = make_owm_onecall_bundle()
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
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("[DRY-RUN]", result.stdout)

    def test_workflow_yaml_structure_and_settings(self) -> None:
        workflow_path = PROJECT_ROOT / ".github" / "workflows" / "weather.yml"
        self.assertTrue(workflow_path.exists())
        text = workflow_path.read_text(encoding="utf-8")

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
        self.assertIn("actions/checkout@v5", text)
        self.assertIn("actions/setup-python@v6", text)
        self.assertIn('python-version: "3.12"', text)
        self.assertIn("secrets.OPENWEATHER_API_KEY", text)
        self.assertIn("secrets.WEATHER_API_KEY", text)
        self.assertIn("python scripts/update_weather.py", text)
        self.assertIn("git push", text)
        self.assertFalse(re.search(r"(?:OPENWEATHER|WEATHER)_API_KEY\s*:\s*['\"]?[A-Za-z0-9]{16,}", text))


if __name__ == "__main__":
    unittest.main()
