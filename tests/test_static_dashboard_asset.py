"""Dashboard asset resolution tests for source and container layouts."""

from parsel_diagnostics.api.main import STATIC_DIR


def test_dashboard_html_is_resolved_from_application_working_directory():
  assert STATIC_DIR.name == "static"
  assert (STATIC_DIR / "dashboard.html").is_file()
