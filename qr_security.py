"""
Smart QR Pro - Payload Security & Safety Inspector
==================================================
Inspects QR payloads for dangerous schemes (e.g. javascript:), obfuscated
shorteners, direct IP address hosts, executable binaries, and punycode domains.
Ensures payloads are sanitized to prevent XSS before rendering in templates.
"""

import re
import html
import urllib.parse
from typing import Dict, Any, List, Tuple

# Dangerous schemes that must be strictly rejected
BLOCKED_SCHEMES = {
    "javascript",
    "vbscript",
    "data",
    "file",
    "about",
    "blob",
    "chrome",
    "view-source"
}

# Known common URL shortener domains (which mask true destinations)
URL_SHORTENERS = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "goo.gl",
    "is.gd",
    "buff.ly",
    "ow.ly",
    "cutt.ly",
    "rb.gy",
    "rebrand.ly",
    "shorturl.at"
}

# Suspicious executable or script file extensions
EXECUTABLE_EXTENSIONS = {
    ".exe", ".scr", ".bat", ".vbs", ".cmd", ".msi", ".apk", ".sh", ".ps1", ".jar"
}


def sanitize_for_display(raw_content: str) -> str:
    """Safely escapes HTML and JavaScript characters to prevent XSS vulnerabilities."""
    return html.escape(raw_content or "", quote=True)


def check_payload_security(payload: str) -> Dict[str, Any]:
    """
    Performs security heuristic analysis on raw QR payloads.
    Returns:
        {
            "is_allowed": bool,
            "risk_level": "Safe" | "Caution" | "High Risk",
            "warnings": List[str],
            "sanitized_display": str,
            "disclaimer": str
        }
    """
    text = (payload or "").strip()
    warnings: List[str] = []
    is_allowed = True
    risk_level = "Safe"

    if not text:
        return {
            "is_allowed": False,
            "is_dangerous": True,
            "is_suspicious": True,
            "risk_level": "High Risk",
            "warnings": ["Payload is empty."],
            "sanitized_display": "",
            "disclaimer": "Security heuristics inspect payload structure."
        }

    # 1. Scheme Check for Dangerous Protocols
    colon_idx = text.find(":")
    if colon_idx != -1:
        scheme = text[:colon_idx].strip().lower()
        if scheme in BLOCKED_SCHEMES:
            is_allowed = False
            risk_level = "High Risk"
            warnings.append(
                f"Blocked Protocol '{scheme}:': Unsafe script or local URI schemes are forbidden to prevent client-side execution."
            )
            return {
                "is_allowed": is_allowed,
                "is_dangerous": True,
                "is_suspicious": True,
                "risk_level": risk_level,
                "warnings": warnings,
                "sanitized_display": sanitize_for_display(text),
                "disclaimer": "Heuristic analysis inspects payload structure and does not guarantee complete malware protection."
            }

    # 2. Web URL Inspection
    if text.lower().startswith(("http://", "https://")) or ("://" not in text and "." in text and " " not in text):
        full_url = text if "://" in text else f"https://{text}"
        try:
            parsed = urllib.parse.urlparse(full_url)
            host = (parsed.hostname or "").lower()

            # Plain HTTP Warning
            if parsed.scheme == "http":
                warnings.append("Unencrypted connection (HTTP). Destination site does not enforce SSL/TLS encryption.")
                if risk_level != "High Risk":
                    risk_level = "Caution"

            # URL Shortener Detection
            if host in URL_SHORTENERS:
                warnings.append(f"URL Shortener detected ('{host}'). The true destination address is concealed.")
                if risk_level != "High Risk":
                    risk_level = "Caution"

            # Direct IP Address Detection
            if re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", host):
                warnings.append(f"Direct IP address host ('{host}') used instead of a verified domain name.")
                risk_level = "High Risk"

            # Embedded Credentials check (user:pass@host)
            if "@" in (parsed.netloc or ""):
                warnings.append("URL contains embedded authentication credentials.")
                risk_level = "High Risk"

            # Executable file extensions check
            path_lower = (parsed.path or "").lower()
            for ext in EXECUTABLE_EXTENSIONS:
                if path_lower.endswith(ext):
                    warnings.append(f"Direct link to an executable or script binary ('{ext}').")
                    risk_level = "High Risk"
                    break

            # Punycode / IDN Homograph check
            if "xn--" in host:
                warnings.append("Internationalized domain name (Punycode 'xn--') detected. Verify domain authenticity.")
                if risk_level != "High Risk":
                    risk_level = "Caution"

            # Excessive Subdomains
            if host.count(".") > 4:
                warnings.append("Unusually high number of subdomains detected.")
                if risk_level != "High Risk":
                    risk_level = "Caution"

        except Exception as e:
            warnings.append(f"URL parsing anomaly: {str(e)}")
            risk_level = "Caution"

    is_dangerous = (not is_allowed) or (risk_level == "High Risk")
    is_suspicious = (risk_level in ("Caution", "High Risk")) or bool(warnings)

    return {
        "is_allowed": is_allowed,
        "is_dangerous": is_dangerous,
        "is_suspicious": is_suspicious,
        "risk_level": risk_level,
        "warnings": warnings,
        "sanitized_display": sanitize_for_display(text),
        "disclaimer": "Heuristic analysis inspects payload structure and does not guarantee complete malware protection."
    }
