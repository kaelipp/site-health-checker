from fastapi.testclient import TestClient

from shc.api import app

client = TestClient(app)


def test_health_returns_ok():
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


def test_audit_returns_findings(server):
    base, _ = server
    r = client.post("/audit", json={"urls": [base + "/ok"], "max_pages": 2, "min_interval": 0})
    assert r.status_code == 200
    checks = {f["check"] for f in r.json()["findings"]}
    assert "header-hsts" in checks


def test_audit_rejects_invalid_url():
    r = client.post("/audit", json={"urls": ["not a url"], "max_pages": 1})
    assert r.status_code == 422


def test_audit_rejects_empty_urls():
    assert client.post("/audit", json={"urls": [], "max_pages": 1}).status_code == 422


def test_audit_rejects_max_pages_above_ten():
    r = client.post("/audit", json={"urls": ["http://example.test/"], "max_pages": 11})
    assert r.status_code == 422
