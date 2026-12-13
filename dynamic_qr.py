"""
Smart QR Pro - Dynamic QR Code Manager & Redirection Engine
===========================================================
Generates and manages dynamic QR redirect links (/r/<short_code>).
Allows updating destination URLs without reprinting QR images,
supports link expiry dates, active/inactive states, and visit tracking.
"""

import string
import secrets
from datetime import datetime
from typing import Tuple, Optional, Dict, Any

from database import (
    create_dynamic_link,
    get_dynamic_link,
    update_dynamic_link,
    record_dynamic_click
)
from validators import validate_url, check_url_safety


def generate_short_code(length: int = 6) -> str:
    """
    Generates a cryptographically secure random alphanumeric short code.
    Example: '7xK9pQ'
    """
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def create_dynamic_qr_entry(
    title: str,
    target_url: str,
    expires_at: Optional[str] = None
) -> Tuple[bool, str, Optional[str]]:
    """
    Validates target URL and creates a new dynamic link record.
    Returns (success, message_or_short_code, short_code_or_none).
    """
    is_valid, validated_or_err = validate_url(target_url)
    if not is_valid:
        return False, validated_or_err, None

    # Generate unique code (retry if collision occurs)
    for _ in range(5):
        code = generate_short_code(6)
        if not get_dynamic_link(code):
            break
    else:
        return False, "Failed to generate unique redirect code. Please retry.", None

    try:
        create_dynamic_link(
            short_code=code,
            title=title.strip() or f"Dynamic Link {code}",
            target_url=validated_or_err,
            expires_at=expires_at if expires_at else None
        )
        return True, "Dynamic QR link successfully created.", code
    except Exception as e:
        return False, f"Database error creating dynamic link: {str(e)}", None


def check_dynamic_link_status(short_code: str) -> Dict[str, Any]:
    """
    Evaluates dynamic link state:
    - Exists in database
    - Is active / enabled
    - Has not passed its expiration date
    Returns status dictionary with 'status' in ('valid', 'disabled', 'expired', 'not_found').
    """
    link = get_dynamic_link(short_code)
    if not link:
        return {
            "status": "not_found",
            "message": "This QR code link does not exist or has been deleted.",
            "link": None
        }

    # Check enabled status
    if not link["is_active"]:
        return {
            "status": "disabled",
            "message": "This dynamic QR code has been temporarily paused by its owner.",
            "link": link
        }

    # Check expiration date
    expires_at_str = link.get("expires_at")
    if expires_at_str:
        try:
            # Handle various common datetime formats: 'YYYY-MM-DDTHH:MM', 'YYYY-MM-DD HH:MM:SS', etc.
            clean_str = expires_at_str.replace("T", " ")
            if len(clean_str) == 16:
                exp_dt = datetime.strptime(clean_str, "%Y-%m-%d %H:%M")
            elif len(clean_str) == 19:
                exp_dt = datetime.strptime(clean_str, "%Y-%m-%d %H:%M:%S")
            elif len(clean_str) == 10:
                exp_dt = datetime.strptime(clean_str, "%Y-%m-%d")
            else:
                exp_dt = None

            if exp_dt and datetime.now() > exp_dt:
                return {
                    "status": "expired",
                    "message": f"This dynamic QR code expired on {expires_at_str}.",
                    "link": link
                }
        except Exception:
            pass  # If expiry date format fails to parse, proceed with caution

    return {
        "status": "valid",
        "message": "Active dynamic redirect.",
        "link": link
    }


def handle_redirect(
    short_code: str,
    ip_address: str = "",
    user_agent: str = "",
    referrer: str = ""
) -> Dict[str, Any]:
    """
    Validates dynamic redirect, logs analytics, and returns redirection details.
    """
    check = check_dynamic_link_status(short_code)
    if check["status"] != "valid":
        return check

    link = check["link"]
    # Log visit to dynamic analytics table
    try:
        record_dynamic_click(
            short_code=short_code,
            ip_address=ip_address,
            user_agent=user_agent,
            referrer=referrer
        )
    except Exception as e:
        print(f"[Warning] Failed to log click analytics: {e}")

    # Return target URL for safe redirect
    return {
        "status": "valid",
        "target_url": link["target_url"],
        "title": link["title"],
        "link": link
    }
