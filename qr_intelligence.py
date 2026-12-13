"""
Smart QR Pro - Content Detection & Intelligence Engine
======================================================
Automatically detects QR content types, validates structured payload formats,
provides helpful validation error messages, and recommends optimal QR settings.
"""

import re
import urllib.parse
from typing import Dict, Any, Tuple, Optional


def detect_content_type(raw_content: str) -> Dict[str, Any]:
    """
    Analyzes raw text to detect its content type and extract metadata.
    Supported types: URL, Text, Wi-Fi, vCard, UPI, WhatsApp, Email, Phone, SMS, Maps.
    """
    text = (raw_content or "").strip()
    if not text:
        return {
            "type": "empty",
            "display_name": "Empty Payload",
            "is_valid": False,
            "error": "Content cannot be empty.",
            "details": {}
        }

    # 1. Wi-Fi Configuration
    if text.upper().startswith("WIFI:"):
        ssid_match = re.search(r"S:([^;]+);", text, re.IGNORECASE)
        pass_match = re.search(r"P:([^;]+);", text, re.IGNORECASE)
        auth_match = re.search(r"T:([^;]+);", text, re.IGNORECASE)
        ssid = ssid_match.group(1) if ssid_match else ""
        return {
            "type": "wifi",
            "display_name": "Wi-Fi Network Configuration",
            "is_valid": bool(ssid),
            "error": None if ssid else "Wi-Fi network SSID (name) is missing.",
            "details": {
                "ssid": ssid,
                "encryption": auth_match.group(1) if auth_match else "WPA",
                "has_password": bool(pass_match)
            }
        }

    # 2. Digital Contact Card (vCard)
    if "BEGIN:VCARD" in text.upper():
        has_end = "END:VCARD" in text.upper()
        fn_match = re.search(r"FN:([^\r\n]+)", text, re.IGNORECASE)
        full_name = fn_match.group(1).strip() if fn_match else ""
        return {
            "type": "vcard",
            "display_name": "Digital Contact Card (vCard)",
            "is_valid": has_end and bool(full_name),
            "error": None if (has_end and bool(full_name)) else "vCard must include FN (Full Name) and END:VCARD termination.",
            "details": {
                "full_name": full_name
            }
        }

    # 3. UPI Payment Link
    if text.startswith("upi://pay"):
        parsed = urllib.parse.urlparse(text)
        params = urllib.parse.parse_qs(parsed.query)
        vpa = params.get("pa", [""])[0]
        payee = params.get("pn", [""])[0]
        amount = params.get("am", [""])[0]
        return {
            "type": "upi",
            "display_name": "UPI Indian Payment",
            "is_valid": bool(vpa),
            "error": None if vpa else "UPI payment URI is missing the 'pa' (Virtual Payment Address) parameter.",
            "details": {
                "vpa": vpa,
                "payee": payee,
                "amount": amount
            }
        }

    # 4. WhatsApp Direct Link
    if "wa.me/" in text.lower() or "api.whatsapp.com/send" in text.lower():
        phone_match = re.search(r"wa\.me/(\d+)", text, re.IGNORECASE)
        return {
            "type": "whatsapp",
            "display_name": "WhatsApp Chat Link",
            "is_valid": True,
            "error": None,
            "details": {
                "phone": phone_match.group(1) if phone_match else ""
            }
        }

    # 5. SMS Link
    if text.upper().startswith(("SMSTO:", "SMS:")):
        parts = text.split(":", 2)
        phone = parts[1] if len(parts) > 1 else ""
        return {
            "type": "sms",
            "display_name": "SMS Text Message",
            "is_valid": bool(phone),
            "error": None if phone else "SMS recipient phone number is missing.",
            "details": {
                "phone": phone
            }
        }

    # 6. Telephone Dialer
    if text.lower().startswith("tel:"):
        phone = text[4:].strip()
        return {
            "type": "phone",
            "display_name": "Telephone Number",
            "is_valid": bool(phone),
            "error": None if phone else "Phone number is empty.",
            "details": {
                "phone": phone
            }
        }

    # 7. Email Dispatch
    if text.lower().startswith("mailto:") or (re.match(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$", text)):
        email_addr = text.replace("mailto:", "").split("?")[0].strip()
        return {
            "type": "email",
            "display_name": "Email Address",
            "is_valid": "@" in email_addr and "." in email_addr,
            "error": None if ("@" in email_addr and "." in email_addr) else "Invalid email address format.",
            "details": {
                "email": email_addr
            }
        }

    # 8. Geolocation / Maps
    if text.lower().startswith("geo:") or "google.com/maps" in text.lower() or "maps.google.com" in text.lower():
        return {
            "type": "maps",
            "display_name": "Google Maps Location",
            "is_valid": True,
            "error": None,
            "details": {}
        }

    # 9. Website URL
    if text.lower().startswith(("http://", "https://")) or re.match(r"^[a-zA-Z0-9-]+\.[a-zA-Z]{2,}(/.*)?$", text):
        parsed = urllib.parse.urlparse(text if "://" in text else f"https://{text}")
        is_valid = bool(parsed.netloc and "." in parsed.netloc)
        return {
            "type": "url",
            "display_name": "Website URL",
            "is_valid": is_valid,
            "error": None if is_valid else "Malformed website domain name.",
            "details": {
                "domain": parsed.netloc,
                "scheme": parsed.scheme or "https"
            }
        }

    # 10. Fallback: Plain Text
    return {
        "type": "text",
        "display_name": "Plain Text",
        "is_valid": True,
        "error": None,
        "details": {
            "character_count": len(text)
        }
    }


def recommend_qr_settings(
    raw_content: str,
    has_logo: bool = False,
    requested_error_correction: str = "M"
) -> Dict[str, Any]:
    """
    Recommends optimal QR code settings (error correction, box size, border)
    based on payload length and logo presence.
    """
    content_len = len(raw_content or "")
    detection = detect_content_type(raw_content)

    # Error Correction recommendation
    if has_logo:
        recommended_ec = "H"
        ec_reason = "High (30% redundancy) is required when embedding a logo so missing center modules can be recovered."
    elif content_len > 300:
        recommended_ec = "M"
        ec_reason = "Level M (15%) is recommended for long payloads to prevent excessive matrix density."
    elif content_len > 150:
        recommended_ec = "M"
        ec_reason = "Standard Level M (15%) provides balanced scannability and moderate module density."
    else:
        recommended_ec = requested_error_correction if requested_error_correction in ("L", "M", "Q", "H") else "M"
        ec_reason = "Level M provides reliable error tolerance for standard length payloads."

    # Sizing recommendation
    if content_len > 250:
        recommended_size = 12
        min_print_size_cm = 4.0
    elif content_len > 100:
        recommended_size = 10
        min_print_size_cm = 3.0
    else:
        recommended_size = 8
        min_print_size_cm = 2.5

    return {
        "detected_type": detection["type"],
        "display_name": detection["display_name"],
        "recommended_error_correction": recommended_ec,
        "error_correction_reason": ec_reason,
        "recommended_size": recommended_size,
        "recommended_border": 4,
        "min_print_size_cm": min_print_size_cm,
        "payload_length": content_len
    }
