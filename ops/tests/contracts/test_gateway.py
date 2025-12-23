"""
Contract test stubs for API gateway routing and legacy proxies.
"""
import yaml
import pathlib


def test_routes_load():
    routes_path = pathlib.Path(__file__).resolve().parents[2] / "api-gateway" / "routes.yaml"
    data = yaml.safe_load(routes_path.read_text())
    assert "services" in data
    assert "legacy_proxies" in data
