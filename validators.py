"""
Smart QR Pro - Input Validation & Content Formatters
===================================================
Module for validating user inputs, formatting specialized QR payloads
(Wi-Fi, vCard, UPI, etc.), and performing basic security checks.
"""

import re
import urllib.parse
from datetime import datetime
from typing import Dict, Any, Tuple, Optional


# Regular expressions for validation
EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
PHONE_REGEX = re.compile(r"^\+?[0-9\s\-()]{7,20}$")
HEX_COLOR_REGEX = re.compile(r"^#(?:[0-9a-fA-F]{3}){1,2}$")
UPI_VPA_REGEX = re.compile(r"^[\w.\-_]{2,256}@[a-zA-Z]{2,64}$")


def validate_hex_color(color_str: str, default: str = "#000000") -> str:
    """Validates and returns a valid 6-character hex color string."""
    if not color_str:
        return default
    color_str = color_str.strip()
    if HEX_COLOR_REGEX.match(color_str):
        if len(color_str) == 4:
            # Expand #rgb to #rrggbb
            return f"#{color_str[1]*2}{color_str[2]*2}{color_str[3]*2}".upper()
        return color_str.upper()
    return default


def sanitize_filename(filename: str) -> str:
    """
    Sanitizes filenames to prevent directory traversal and remove illegal chars.
    """
    clean = filename.replace("..", "").replace("/", "_").replace("\\", "_")
    clean = re.sub(r"[^\w\s-]", "", clean).strip()
    clean = re.sub(r"[-\s]+", "_", clean)
    clean = re.sub(r"_+", "_", clean).strip("_")
    return clean or "qr_code"


def validate_url(url: str) -> Tuple[bool, str]:
    """
    Validates whether a URL has a valid structure and safe scheme (http/https).
    Returns (is_valid, error_or_normalized_url).
    """
    if not url or not isinstance(url, str):
        return False, "URL cannot be empty."

    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    try:
        parsed = urllib.parse.urlparse(url)
        if not parsed.netloc or "." not in parsed.netloc:
            return False, "Invalid web address. Missing domain name."
        if parsed.scheme.lower() not in ("http", "https"):
            return False, "Only HTTP and HTTPS protocols are permitted."
        return True, url
    except Exception as e:
        return False, f"Malformed URL: {str(e)}"


def check_url_safety(url: str) -> Dict[str, Any]:
    """
    Heuristic safety check for suspicious URLs.
    Flags IP addresses as hostnames, dangerous schemes, or unusual patterns.
    Note: Heuristic checks do not guarantee safety.
    """
    result = {
        "is_suspicious": False,
        "warnings": [],
        "risk_level": "Safe"  # 'Safe', 'Caution', 'High Risk'
    }

    if not url:
        return result

    try:
        parsed = urllib.parse.urlparse(url)
        scheme = parsed.scheme.lower()
        host = parsed.netloc.lower()

        # Check for dangerous schemes
        if scheme in ("javascript", "data", "file", "vbscript"):
            result["is_suspicious"] = True
            result["risk_level"] = "High Risk"
            result["warnings"].append(f"Dangerous URI scheme detected: {scheme}:")

        # Check for raw IP address in hostname (often used in phishing/malware)
        ip_pattern = re.compile(r"^(\d{1,3}\.){3}\d{1,3}(:\d+)?$")
        if ip_pattern.match(host):
            result["is_suspicious"] = True
            result["risk_level"] = "Caution"
            result["warnings"].append("Host is a raw IP address instead of a domain name.")

        # Check for excessive subdomains or suspicious characters
        if host.count(".") > 4:
            result["is_suspicious"] = True
            result["risk_level"] = "Caution"
            result["warnings"].append("Unusually high number of subdomains detected.")

        # Check for lookalike characters / non-ascii punycode
        if "xn--" in host:
            result["is_suspicious"] = True
            result["risk_level"] = "Caution"
            result["warnings"].append("Internationalized domain name (Punycode) detected.")

    except Exception:
        result["is_suspicious"] = True
        result["risk_level"] = "High Risk"
        result["warnings"].append("Failed to parse URL components safely.")

    return result


def format_wifi_payload(ssid: str, password: str = "", encryption: str = "WPA", hidden: bool = False) -> str:
    """
    Formats standard Wi-Fi configuration string for QR scanners:
    WIFI:T:<encryption>;S:<ssid>;P:<password>;H:<hidden>;;
    """
    ssid = (ssid or "").replace(";", r"\;").replace(":", r"\:").replace(",", r"\,")
    password = (password or "").replace(";", r"\;").replace(":", r"\:").replace(",", r"\,")
    enc = encryption.upper() if encryption else "nopass"
    if enc not in ("WPA", "WEP", "nopass"):
        enc = "WPA"

    hidden_flag = "true" if hidden else "false"
    return f"WIFI:T:{enc};S:{ssid};P:{password};H:{hidden_flag};;"


def format_vcard_payload(data: Dict[str, str]) -> str:
    """
    Formats standard vCard 3.0 string for digital contact cards.
    """
    first_name = data.get("first_name", "").strip()
    last_name = data.get("last_name", "").strip()
    full_name = f"{first_name} {last_name}".strip() or data.get("org", "Contact")
    phone = data.get("phone", "").strip()
    email = data.get("email", "").strip()
    org = data.get("org", "").strip()
    title = data.get("title", "").strip()
    url = data.get("url", "").strip()
    note = data.get("note", "").strip()
    address = data.get("address", "").strip()

    lines = [
        "BEGIN:VCARD",
        "VERSION:3.0",
        f"N:{last_name};{first_name};;;",
        f"FN:{full_name}",
    ]
    if org:
        lines.append(f"ORG:{org}")
    if title:
        lines.append(f"TITLE:{title}")
    if phone:
        lines.append(f"TEL;TYPE=CELL:{phone}")
    if email:
        lines.append(f"EMAIL;TYPE=INTERNET:{email}")
    if url:
        lines.append(f"URL:{url}")
    if address:
        lines.append(f"ADR;TYPE=WORK:;;{address};;;;")
    if note:
        lines.append(f"NOTE:{note}")
    lines.append("END:VCARD")

    return "\n".join(lines)


def format_upi_payload(vpa: str, payee_name: str, amount: Optional[float] = None, note: str = "") -> str:
    """
    Formats Indian Unified Payments Interface (UPI) deep link for payments:
    upi://pay?pa=<vpa>&pn=<name>&am=<amount>&cu=INR&tn=<note>
    """
    vpa = vpa.strip()
    payee_name = payee_name.strip()
    params = {
        "pa": vpa,
        "pn": payee_name,
        "cu": "INR"
    }
    if amount is not None and amount > 0:
        params["am"] = f"{amount:.2f}"
    if note:
        params["tn"] = note.strip()

    return "upi://pay?" + urllib.parse.urlencode(params)


def format_whatsapp_payload(phone: str, message: str = "") -> str:
    """Formats WhatsApp click-to-chat URL."""
    clean_phone = re.sub(r"[^\d]", "", phone)
    url = f"https://wa.me/{clean_phone}"
    if message:
        url += f"?text={urllib.parse.quote(message.strip())}"
    return url


def format_maps_payload(query_or_coords: str) -> str:
    """Formats Google Maps location or query search link."""
    return f"https://www.google.com/maps/search/?api=1&query={urllib.parse.quote(query_or_coords.strip())}"


def format_calendar_event(title: str, start_dt: str, end_dt: str, location: str = "", description: str = "") -> str:
    """
    Formats iCalendar VEVENT for standard calendar addition.
    Expected date format: 'YYYY-MM-DDTHH:MM' or similar.
    """
    def clean_dt(dt_str: str) -> str:
        dt_clean = re.sub(r"[^\d]", "", dt_str)
        if len(dt_clean) == 8:  # YYYYMMDD
            return dt_clean + "T000000Z"
        if len(dt_clean) >= 12:
            return dt_clean[:14] + "Z"
        return datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")

    dt_start = clean_dt(start_dt)
    dt_end = clean_dt(end_dt) if end_dt else dt_start

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "BEGIN:VEVENT",
        f"SUMMARY:{title.strip()}",
        f"DTSTART:{dt_start}",
        f"DTEND:{dt_end}",
    ]
    if location:
        lines.append(f"LOCATION:{location.strip()}")
    if description:
        lines.append(f"DESCRIPTION:{description.strip()}")
    lines.extend(["END:VEVENT", "END:VCALENDAR"])
    return "\n".join(lines)


def format_sms_payload(phone: str, message: str = "") -> str:
    """Formats standard SMS URI: SMSTO:<phone>:<message>"""
    clean_phone = re.sub(r"[^\d+]", "", phone)
    if message:
        return f"SMSTO:{clean_phone}:{message}"
    return f"SMSTO:{clean_phone}"


def format_email_payload(email: str, subject: str = "", body: str = "") -> str:
    """Formats mailto: URI with optional subject and body."""
    params = {}
    if subject:
        params["subject"] = subject
    if body:
        params["body"] = body
    query = "?" + urllib.parse.urlencode(params) if params else ""
    return f"mailto:{email.strip()}{query}"
