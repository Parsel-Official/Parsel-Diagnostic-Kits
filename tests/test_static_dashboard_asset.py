"""Dashboard asset resolution and live monitoring UI tests."""

from parsel_diagnostics.api.main import STATIC_DIR


def test_dashboard_html_is_resolved_from_application_working_directory():
  assert STATIC_DIR.name == "static"
  assert (STATIC_DIR / "dashboard.html").is_file()


def test_dashboard_includes_live_telemetry_and_five_second_refresh():
  html = (STATIC_DIR / "dashboard.html").read_text(encoding="utf-8")
  assert 'id="liveMonitor"' in html
  assert 'api("/dashboard/live")' in html
  assert "window.setTimeout(pollDashboard, 5000)" in html
