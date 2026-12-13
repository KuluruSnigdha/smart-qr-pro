"""
Tests for Phase 1 Advanced Features:
- qr_intelligence.py (Content Detector & Recommendations)
- qr_quality.py (Quality Score & Scannability Assessment)
- qr_security.py (Dangerous Scheme Blocking & Security Heuristics)
"""

import pytest
from qr_intelligence import detect_content_type, recommend_qr_settings
from qr_quality import calculate_qr_quality_score
from qr_security import check_payload_security, sanitize_for_display


def test_detect_content_type_urls():
    res = detect_content_type("https://www.python.org")
    assert res["type"] == "url"
    assert res["is_valid"] is True
    assert res["details"]["domain"] == "www.python.org"


def test_detect_content_type_wifi():
    wifi_raw = "WIFI:T:WPA;S:MyWiFiNet;P:Secret123;H:false;;"
    res = detect_content_type(wifi_raw)
    assert res["type"] == "wifi"
    assert res["is_valid"] is True
    assert res["details"]["ssid"] == "MyWiFiNet"


def test_detect_content_type_vcard():
    vcard_raw = "BEGIN:VCARD\nVERSION:3.0\nFN:Jane Doe\nTEL:+1234567890\nEND:VCARD"
    res = detect_content_type(vcard_raw)
    assert res["type"] == "vcard"
    assert res["is_valid"] is True
    assert res["details"]["full_name"] == "Jane Doe"


def test_detect_content_type_upi():
    upi_raw = "upi://pay?pa=student@upi&pn=Student&am=50.00"
    res = detect_content_type(upi_raw)
    assert res["type"] == "upi"
    assert res["is_valid"] is True
    assert res["details"]["vpa"] == "student@upi"


def test_recommend_qr_settings_logo():
    res = recommend_qr_settings("https://example.com", has_logo=True)
    assert res["recommended_error_correction"] == "H"


def test_calculate_qr_quality_score_excellent():
    score_res = calculate_qr_quality_score(
        content="https://example.com",
        fg_color="#000000",
        bg_color="#FFFFFF",
        size=10,
        border=4,
        error_correction="M"
    )
    assert score_res["score"] >= 85
    assert score_res["rating"] == "Excellent"


def test_calculate_qr_quality_score_poor_contrast():
    score_res = calculate_qr_quality_score(
        content="https://example.com",
        fg_color="#E0E0E0",
        bg_color="#FFFFFF",
        size=6,
        border=1,
        error_correction="L"
    )
    assert score_res["score"] < 50
    assert score_res["rating"] in ("Poor", "Needs Improvement")
    assert len(score_res["recommendations"]) > 0


def test_security_blocks_javascript_scheme():
    sec_res = check_payload_security("javascript:alert(document.cookie)")
    assert sec_res["is_allowed"] is False
    assert sec_res["risk_level"] == "High Risk"
    assert any("Blocked Protocol" in w for w in sec_res["warnings"])


def test_security_detects_shorteners_and_binaries():
    sec_res = check_payload_security("https://bit.ly/malicious-link")
    assert sec_res["is_allowed"] is True
    assert any("URL Shortener" in w for w in sec_res["warnings"])

    sec_exe = check_payload_security("https://example.com/downloads/setup.exe")
    assert sec_exe["risk_level"] == "High Risk"
    assert any("executable" in w for w in sec_exe["warnings"])


def test_sanitize_for_display():
    raw = "<script>alert('xss')</script>"
    sanitized = sanitize_for_display(raw)
    assert "<script>" not in sanitized
    assert "&lt;script&gt;" in sanitized


def test_svg_and_pdf_generation():
    import os
    from qr_generator import save_qr_code_svg, save_qr_code_pdf

    rel_svg, abs_svg = save_qr_code_svg("https://example.com", "Test SVG", "#5B4B8A", "#FAF7FD")
    assert os.path.exists(abs_svg)
    with open(abs_svg, "r", encoding="utf-8") as f:
        svg_content = f.read()
    assert "<svg" in svg_content
    assert "</svg>" in svg_content

    rel_pdf, abs_pdf = save_qr_code_pdf("https://example.com", "Test PDF", "#5B4B8A", "#FAF7FD")
    assert os.path.exists(abs_pdf)
    assert os.path.getsize(abs_pdf) > 500

    # Clean up test files
    for p in (abs_svg, abs_pdf):
        if os.path.exists(p):
            try:
                os.remove(p)
            except Exception:
                pass


def test_find_duplicate_qr_and_summary_metrics():
    import os
    from database import init_db, insert_qr_record, find_duplicate_qr, get_qr_summary_metrics

    test_db = os.path.join(os.path.dirname(__file__), "test_metrics.db")
    if os.path.exists(test_db):
        os.remove(test_db)
    init_db(test_db)

    try:
        # Initially empty
        metrics = get_qr_summary_metrics(db_path=test_db)
        assert metrics["total_qrs"] == 0
        assert metrics["most_common_type"] == "None"

        # Insert a record
        rec = {
            "name": "Metrics Test QR",
            "category": "Test",
            "qr_type": "url",
            "raw_content": "https://python.org",
            "qr_image_path": "test.png",
            "foreground_color": "#000000",
            "background_color": "#ffffff",
            "size": 10,
            "error_correction": "M",
            "has_logo": False,
            "is_dynamic": False,
            "dynamic_code": None,
            "is_favorite": False
        }
        insert_qr_record(rec, db_path=test_db)

        # Check duplicate
        dup = find_duplicate_qr("https://python.org", db_path=test_db)
        assert dup is not None
        assert dup["name"] == "Metrics Test QR"

        # Check non-duplicate
        no_dup = find_duplicate_qr("https://notfound.com", db_path=test_db)
        assert no_dup is None

        # Check updated metrics
        metrics = get_qr_summary_metrics(db_path=test_db)
        assert metrics["total_qrs"] == 1
        assert metrics["most_common_type"] == "url"
        assert metrics["recent_24h"] == 1

    finally:
        if os.path.exists(test_db):
            os.remove(test_db)


def test_designer_qr_styles_gradients_and_frames():
    """Verify module shapes, gradient color masks, and CTA frames render cleanly."""
    from qr_customizer import generate_customized_qr

    img, ec, report = generate_customized_qr(
        content="https://www.python.org",
        foreground_color="#5B4B8A",
        background_color="#FAF7FD",
        size=8,
        error_correction="M",
        module_style="rounded",
        gradient_mode="horizontal",
        fg_color_end="#D46A88",
        frame_style="card",
        frame_text="SCAN ME"
    )
    assert img is not None
    assert img.size[0] > 200
    assert img.size[1] > img.size[0]  # Framed image includes bottom CTA banner
    assert ec == "M"
    assert report["is_scannable"] is True


def test_api_preview_and_health_endpoints():
    """Verify /health and /api/preview endpoints behave properly."""
    from app import app
    app.config["TESTING"] = True
    with app.test_client() as client:
        health_res = client.get("/health")
        assert health_res.status_code == 200
        assert health_res.get_json()["status"] == "ok"

        preview_res = client.post("/api/preview", json={
            "content": "https://www.python.org",
            "fg_color": "#5B4B8A",
            "fg_color_end": "#D46A88",
            "bg_color": "#FAF7FD",
            "module_style": "circle",
            "gradient_mode": "radial",
            "frame_style": "pill",
            "frame_text": "OPEN"
        })
        assert preview_res.status_code == 200
        assert preview_res.mimetype == "image/png"
        assert len(preview_res.data) > 500

        blocked_res = client.post("/api/preview", json={"content": "javascript:alert(1)"})
        assert blocked_res.status_code == 400


def test_scanner_reports_winning_stage(tmp_path):
    """Verify qr_scanner includes stage_used diagnostic field."""
    from qr_generator import generate_qr_image
    from qr_scanner import detect_and_decode_qr

    img, _ = generate_qr_image("https://example.org/stage-test", size=10)
    qr_path = tmp_path / "stage_test.png"
    img.save(str(qr_path))

    res = detect_and_decode_qr(str(qr_path))
    assert res["success"] is True
    assert res["content"] == "https://example.org/stage-test"
    assert "Stage" in res["stage_used"]


