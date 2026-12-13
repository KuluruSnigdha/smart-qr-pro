"""
Flask Web Application Integration Tests
=======================================
Tests all HTTP page routes, template rendering, REST API endpoints,
and dynamic redirection handling using Flask test client.
"""

import os
import io
import pytest
from app import app
from database import init_db
from dynamic_qr import create_dynamic_qr_entry

TEST_DB = os.path.join(os.path.dirname(__file__), "test_flask_app.db")


@pytest.fixture
def client():
    # Setup test DB
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
    init_db(TEST_DB)

    import database
    orig_db = database.DEFAULT_DB_PATH
    database.DEFAULT_DB_PATH = TEST_DB

    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client

    database.DEFAULT_DB_PATH = orig_db
    if os.path.exists(TEST_DB):
        try:
            os.remove(TEST_DB)
        except Exception:
            pass


def test_page_routes_status_codes(client):
    """Verifies that all primary page routes return HTTP 200."""
    routes = [
        "/",
        "/dashboard",
        "/generator",
        "/scanner",
        "/history",
        "/dynamic",
        "/analytics",
        "/batch",
        "/settings",
        "/help"
    ]
    for route in routes:
        response = client.get(route)
        assert response.status_code == 200, f"Route {route} failed with status {response.status_code}"


def test_api_generate_static_qr(client):
    """Tests /api/generate endpoint with a website URL."""
    payload = {
        "name": "Integration Test QR",
        "category": "Business",
        "qr_type": "url",
        "url": "https://example.com/test",
        "fg_color": "#000000",
        "bg_color": "#FFFFFF",
        "size": "8",
        "error_correction": "M"
    }
    response = client.post("/api/generate", data=payload)
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert data["name"] == "Integration Test QR"
    assert "qr_image_url" in data
    assert "record_id" in data


def test_api_generate_dynamic_qr(client):
    """Tests /api/generate endpoint with a dynamic QR code."""
    payload = {
        "name": "Dynamic Fest QR",
        "category": "Marketing",
        "qr_type": "url",
        "url": "https://campusfest.example.edu",
        "is_dynamic": "1",
        "fg_color": "#1E3A8A",
        "bg_color": "#FFFFFF"
    }
    response = client.post("/api/generate", data=payload)
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert data["is_dynamic"] is True
    assert data["dynamic_code"] is not None

    # Verify the generated dynamic link redirects with 302
    redir_resp = client.get(f"/r/{data['dynamic_code']}")
    assert redir_resp.status_code == 302
    assert redir_resp.headers["Location"] == "https://campusfest.example.edu"


def test_api_categories(client):
    """Tests categories GET and POST."""
    # GET
    res_get = client.get("/api/categories")
    assert res_get.status_code == 200
    cats = res_get.get_json()
    assert len(cats) >= 5

    # POST new category
    res_post = client.post("/api/categories", json={"name": "Campus Club", "color": "#10B981"})
    assert res_post.status_code == 200
    assert res_post.get_json()["success"] is True


def test_api_analytics_payload(client):
    """Tests /api/analytics_data format."""
    res = client.get("/api/analytics_data")
    assert res.status_code == 200
    data = res.get_json()
    assert "metrics" in data
    assert "daily_clicks" in data
    assert "category_dist" in data
    assert "type_dist" in data


def test_api_log_scan(client):
    """Tests logging webcam scan."""
    res = client.post("/api/log_scan", json={"content": "WIFI:T:WPA;S:TestNet;P:12345678;;"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert data["content_type"] == "Wi-Fi Network"


def test_csv_downloads(client):
    """Tests CSV export routes."""
    res_inv = client.get("/export/qr_records_csv")
    assert res_inv.status_code == 200
    assert "text/csv" in res_inv.headers["Content-Type"]

    res_sample = client.get("/download/sample_csv")
    assert res_sample.status_code == 200
    assert "text/csv" in res_sample.headers["Content-Type"]


def test_api_generate_blocks_unsafe_scheme(client):
    """Verifies that /api/generate blocks dangerous schemes like javascript: with HTTP 400."""
    payload = {
        "name": "Dangerous QR",
        "qr_type": "url",
        "url": "javascript:alert(1)"
    }
    response = client.post("/api/generate", data=payload)
    assert response.status_code == 400
    data = response.get_json()
    assert data["success"] is False
    assert "Blocked Protocol" in data["error"] or "Dangerous" in data["error"] or "Rejected" in data["error"]


def test_api_export_formats(client):
    """Verifies that /api/export/<id>/<format> returns valid PNG, SVG, and PDF files."""
    # First generate a valid QR
    payload = {
        "name": "Exportable QR",
        "qr_type": "url",
        "url": "https://example.com/export",
        "fg_color": "#5B4B8A",
        "bg_color": "#FAF7FD"
    }
    res = client.post("/api/generate", data=payload)
    assert res.status_code == 200
    rec_id = res.get_json()["record_id"]

    # Test PNG
    png_res = client.get(f"/api/export/{rec_id}/png")
    assert png_res.status_code == 200
    assert png_res.headers["Content-Type"] == "image/png"

    # Test SVG
    svg_res = client.get(f"/api/export/{rec_id}/svg")
    assert svg_res.status_code == 200
    assert "svg" in svg_res.headers["Content-Type"]

    # Test PDF
    pdf_res = client.get(f"/api/export/{rec_id}/pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.headers["Content-Type"] == "application/pdf"


def test_duplicate_detection_in_api(client):
    """Tests that generating identical payload returns is_duplicate=True."""
    payload = {
        "name": "First QR",
        "qr_type": "url",
        "url": "https://example.com/unique-endpoint-dup"
    }
    res1 = client.post("/api/generate", data=payload)
    assert res1.status_code == 200
    assert res1.get_json()["is_duplicate"] is False

    # Second generation with same URL
    payload2 = {
        "name": "Second QR",
        "qr_type": "url",
        "url": "https://example.com/unique-endpoint-dup"
    }
    res2 = client.post("/api/generate", data=payload2)
    assert res2.status_code == 200
    assert res2.get_json()["is_duplicate"] is True

