"""
Smart QR Pro - Advanced QR Code Scanner & Decoder (OpenCV)
==========================================================
Decodes QR codes from image files using OpenCV's QRCodeDetector.
Employs robust multi-stage image preprocessing:
  Stage 1: Direct decoding
  Stage 2: Grayscale conversion
  Stage 3: CLAHE adaptive contrast boost
  Stage 4: Otsu's binarization thresholding
  Stage 5: Inverted thresholding
  Stage 6: Unsharp masking (blur & soft-edge de-noising)
  Stage 7: Adaptive Gaussian thresholding
  Stage 8: Rotations (90 deg, 180 deg, 270 deg) for misoriented smartphone photos
Integrates with qr_intelligence and qr_security for deep payload analysis.
"""

import os
import re
import urllib.parse
import cv2
import numpy as np
from typing import Dict, Any, Tuple, Optional

from validators import check_url_safety
from qr_intelligence import detect_content_type
from qr_security import check_payload_security, sanitize_for_display


def detect_and_decode_qr(image_path: str) -> Dict[str, Any]:
    """
    Reads an image file from disk and attempts to decode any QR code present.
    Executes an 8-stage image preprocessing pipeline if direct decoding fails.
    Returns:
        {
            "success": bool,
            "content": str,
            "content_type": str,
            "details": dict,
            "safety": dict,
            "error": Optional[str]
        }
    """
    if not os.path.exists(image_path):
        return {
            "success": False,
            "error": "The specified image file does not exist.",
            "content": "",
            "content_type": "Unknown"
        }

    # Safe binary read handling unicode filepaths on Windows
    try:
        with open(image_path, "rb") as f:
            file_bytes = np.frombuffer(f.read(), dtype=np.uint8)
        img = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
    except Exception as e:
        return {
            "success": False,
            "error": f"Unable to read or parse image file: {str(e)}",
            "content": "",
            "content_type": "Unknown"
        }

    if img is None:
        return {
            "success": False,
            "error": "Uploaded file is not a valid or readable image.",
            "content": "",
            "content_type": "Unknown"
        }

    detector = cv2.QRCodeDetector()

    # Stage 1: Direct decoding on original color image
    decoded_text, points, _ = detector.detectAndDecode(img)
    if decoded_text and decoded_text.strip():
        return _format_scan_success(decoded_text.strip(), "Stage 1: Direct Decode")

    # Stage 2: Grayscale conversion
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    decoded_text, points, _ = detector.detectAndDecode(gray)
    if decoded_text and decoded_text.strip():
        return _format_scan_success(decoded_text.strip(), "Stage 2: Grayscale Luminance")

    # Stage 3: Contrast Limited Adaptive Histogram Equalization (CLAHE)
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    decoded_text, points, _ = detector.detectAndDecode(enhanced)
    if decoded_text and decoded_text.strip():
        return _format_scan_success(decoded_text.strip(), "Stage 3: CLAHE Low-Light Enhancement")

    # Stage 4: Otsu's automatic thresholding
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    decoded_text, points, _ = detector.detectAndDecode(thresh)
    if decoded_text and decoded_text.strip():
        return _format_scan_success(decoded_text.strip(), "Stage 4: Otsu Binarization")

    # Stage 5: Inverted thresholding (light modules on dark background)
    inverted = cv2.bitwise_not(thresh)
    decoded_text, points, _ = detector.detectAndDecode(inverted)
    if decoded_text and decoded_text.strip():
        return _format_scan_success(decoded_text.strip(), "Stage 5: Dark-Mode Inverted")

    # Stage 6: Unsharp Masking / Sharpening (for blurry or slightly out-of-focus captures)
    kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]])
    sharpened = cv2.filter2D(gray, -1, kernel)
    decoded_text, points, _ = detector.detectAndDecode(sharpened)
    if decoded_text and decoded_text.strip():
        return _format_scan_success(decoded_text.strip(), "Stage 6: Unsharp Mask Sharpening")

    # Stage 7: Adaptive Gaussian Thresholding
    try:
        adaptive_thresh = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
        decoded_text, points, _ = detector.detectAndDecode(adaptive_thresh)
        if decoded_text and decoded_text.strip():
            return _format_scan_success(decoded_text.strip(), "Stage 7: Adaptive Shadow Thresholding")
    except Exception:
        pass

    # Stage 8: Orientation Rotations (90 deg, 180 deg, 270 deg)
    rotations = [
        (cv2.ROTATE_90_CLOCKWISE, "90 deg"),
        (cv2.ROTATE_180, "180 deg"),
        (cv2.ROTATE_90_COUNTERCLOCKWISE, "270 deg")
    ]
    for rot, angle_label in rotations:
        try:
            rot_img = cv2.rotate(gray, rot)
            decoded_text, points, _ = detector.detectAndDecode(rot_img)
            if decoded_text and decoded_text.strip():
                return _format_scan_success(decoded_text.strip(), f"Stage 8: Auto-Rotated ({angle_label})")
        except Exception:
            continue

    # If all stages fail, return clear, descriptive error
    return {
        "success": False,
        "error": "No QR code could be detected. Please ensure the image is well-lit, in focus, and contains a complete QR code.",
        "content": "",
        "content_type": "Unknown"
    }


def identify_content_type(raw_content: str) -> Tuple[str, Dict[str, Any]]:
    """
    Backwards-compatible wrapper around qr_intelligence.detect_content_type.
    Returns (content_type_str, parsed_details_dict).
    """
    detection = detect_content_type(raw_content)
    type_name_map = {
        "url": "Website URL",
        "wifi": "Wi-Fi Network",
        "vcard": "Contact Card (vCard)",
        "upi": "UPI Payment",
        "whatsapp": "WhatsApp Message",
        "sms": "SMS Message",
        "phone": "Phone Number",
        "email": "Email Address",
        "maps": "Google Maps Location",
        "text": "Plain Text"
    }
    content_type = type_name_map.get(detection["type"], detection["display_name"])
    return content_type, detection.get("details", {})


def _format_scan_success(content: str, stage_used: str = "Stage 1: Direct Decode") -> Dict[str, Any]:
    """Structures decoded scan results with intelligence and security heuristics."""
    content_type, parsed_details = identify_content_type(content)
    sec_report = check_payload_security(content)

    return {
        "success": True,
        "content": content,
        "content_type": content_type,
        "stage_used": stage_used,
        "details": parsed_details,
        "safety": {
            "is_suspicious": sec_report["risk_level"] != "Safe",
            "risk_level": sec_report["risk_level"],
            "warnings": sec_report["warnings"],
            "disclaimer": sec_report["disclaimer"]
        },
        "sanitized_display": sec_report["sanitized_display"],
        "error": None
    }
