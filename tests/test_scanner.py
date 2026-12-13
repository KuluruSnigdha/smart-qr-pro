"""
Unit and integration tests for QR Scanner module (OpenCV decoder).
"""

import os
import pytest
from qr_generator import save_qr_code
from qr_scanner import detect_and_decode_qr, identify_content_type
from validators import format_wifi_payload, format_upi_payload


def test_decode_valid_qr_image():
    test_content = "https://www.collegeproject.edu/smartqr"
    _, abs_path, _ = save_qr_code(test_content, "scanner_test_1")

    try:
        result = detect_and_decode_qr(abs_path)
        assert result["success"] is True
        assert result["content"] == test_content
        assert result["content_type"] == "Website URL"
        assert result["safety"]["risk_level"] == "Safe"
    finally:
        if os.path.exists(abs_path):
            os.remove(abs_path)


def test_decode_wifi_payload():
    wifi_str = format_wifi_payload("HomeOffice_WiFi", "StrongPass@123", "WPA")
    _, abs_path, _ = save_qr_code(wifi_str, "scanner_test_wifi")

    try:
        result = detect_and_decode_qr(abs_path)
        assert result["success"] is True
        assert result["content_type"] == "Wi-Fi Network"
        assert result["details"]["ssid"] == "HomeOffice_WiFi"
        assert result["details"]["encryption"] == "WPA"
    finally:
        if os.path.exists(abs_path):
            os.remove(abs_path)


def test_decode_upi_payload():
    upi_str = format_upi_payload("merchant@okaxis", "Campus Store", 150.0, "Notebooks")
    content_type, details = identify_content_type(upi_str)
    assert content_type == "UPI Payment"
    assert details["vpa"] == "merchant@okaxis"
    assert details["amount"] == "150.00"


def test_decode_nonexistent_image():
    result = detect_and_decode_qr("non_existent_image_12345.png")
    assert result["success"] is False
    assert "does not exist" in result["error"]


def test_decode_lavender_preset_qr():
    """Verify that OpenCV can detect and decode a QR code styled with Lavender preset."""
    test_content = "https://www.python.org/lavender_test"
    _, abs_path, _ = save_qr_code(
        content=test_content,
        filename_prefix="scanner_lavender",
        foreground_color="#5B4B8A",
        background_color="#FAF7FD",
        size=10
    )

    try:
        result = detect_and_decode_qr(abs_path)
        assert result["success"] is True
        assert result["content"] == test_content
    finally:
        if os.path.exists(abs_path):
            os.remove(abs_path)
