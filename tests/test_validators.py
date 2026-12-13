"""
Unit tests for input validation and payload formatting.
"""

from validators import (
    validate_hex_color,
    sanitize_filename,
    validate_url,
    check_url_safety,
    format_wifi_payload,
    format_vcard_payload,
    format_upi_payload,
    format_whatsapp_payload,
    format_sms_payload,
    format_email_payload
)


def test_validate_hex_color():
    assert validate_hex_color("#fff") == "#FFFFFF"
    assert validate_hex_color("#1E3A8A") == "#1E3A8A"
    assert validate_hex_color("invalid", "#000000") == "#000000"


def test_sanitize_filename():
    assert sanitize_filename("My File / Name @ 2026!") == "My_File_Name_2026"
    assert sanitize_filename("../../../etc/passwd") == "etc_passwd"


def test_validate_url():
    valid, url = validate_url("example.com")
    assert valid is True
    assert url == "https://example.com"

    valid_bad, err = validate_url("not_a_valid_url")
    assert valid_bad is False
    assert "Missing domain" in err


def test_check_url_safety():
    safe = check_url_safety("https://github.com/torvalds/linux")
    assert safe["is_suspicious"] is False
    assert safe["risk_level"] == "Safe"

    ip_url = check_url_safety("http://192.168.1.1/admin")
    assert ip_url["is_suspicious"] is True
    assert ip_url["risk_level"] == "Caution"

    js_url = check_url_safety("javascript:alert(1)")
    assert js_url["is_suspicious"] is True
    assert js_url["risk_level"] == "High Risk"


def test_format_wifi_payload():
    wifi = format_wifi_payload("CampusWiFi", "Pass123", "WPA", hidden=True)
    assert "S:CampusWiFi;" in wifi
    assert "P:Pass123;" in wifi
    assert "T:WPA;" in wifi
    assert "H:true;;" in wifi


def test_format_vcard_payload():
    vcard = format_vcard_payload({
        "first_name": "Alan",
        "last_name": "Turing",
        "phone": "+44123456",
        "email": "turing@cambridge.edu"
    })
    assert "BEGIN:VCARD" in vcard
    assert "FN:Alan Turing" in vcard
    assert "TEL;TYPE=CELL:+44123456" in vcard
    assert "END:VCARD" in vcard


def test_format_upi_payload():
    upi = format_upi_payload("student@okaxis", "Student Council", 250.0, "Fest Entry")
    assert "upi://pay?" in upi
    assert "pa=student%40okaxis" in upi
    assert "am=250.00" in upi
