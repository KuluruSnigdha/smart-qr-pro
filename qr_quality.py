"""
Smart QR Pro - Quality Score Engine
===================================
Evaluates generated QR codes using a multi-factor 0-100 scoring algorithm:
  1. WCAG Color Contrast & Polar Inversion (0-35 points)
  2. Resolution & Quiet Zone Boundaries (0-25 points)
  3. Payload Complexity vs Error Correction (0-25 points)
  4. Logo Obstruction & Parity Redundancy (0-15 points)
Produces actionable recommendations to help users improve low scores.
"""

from typing import Dict, Any, List
from qr_customizer import calculate_contrast_ratio, calculate_relative_luminance, validate_hex_color


def calculate_qr_quality_score(
    content: str,
    fg_color: str = "#000000",
    bg_color: str = "#FFFFFF",
    size: int = 10,
    border: int = 4,
    error_correction: str = "M",
    has_logo: bool = False,
    logo_ratio: float = 0.20
) -> Dict[str, Any]:
    """
    Computes an objective, deterministic quality score (0-100) based on
    physical scannability metrics and returns constructive advice.
    """
    score = 0
    breakdown = {}
    recommendations: List[str] = []

    # -------------------------------------------------------------------------
    # 1. Color Contrast & Inversion Analysis (Max 35 points)
    # -------------------------------------------------------------------------
    fg = validate_hex_color(fg_color, "#000000")
    bg = validate_hex_color(bg_color, "#FFFFFF")
    contrast_ratio = calculate_contrast_ratio(fg, bg)

    lum_fg = calculate_relative_luminance(fg)
    lum_bg = calculate_relative_luminance(bg)
    is_inverted = lum_fg > lum_bg

    if contrast_ratio >= 7.0:
        contrast_score = 35
    elif contrast_ratio >= 4.5:
        contrast_score = 28
    elif contrast_ratio >= 3.0:
        contrast_score = 18
    elif contrast_ratio >= 2.0:
        contrast_score = 8
    else:
        contrast_score = 2

    # Inverted QR codes penalty (-8)
    if is_inverted:
        contrast_score = max(0, contrast_score - 8)
        recommendations.append(
            "Color polarity is inverted (light modules on dark background). Many optical scanner apps and barcode readers struggle with inverted colors. Prefer a darker pattern on a lighter background."
        )

    if contrast_ratio < 4.5:
        recommendations.append(
            f"Color contrast ratio is {contrast_ratio}:1. Increase the contrast between foreground and background to at least 4.5:1 (ideally 7.0:1+) for reliable reading in dim light."
        )

    breakdown["contrast"] = {
        "score": contrast_score,
        "max": 35,
        "contrast_ratio": contrast_ratio,
        "is_inverted": is_inverted
    }
    score += contrast_score

    # -------------------------------------------------------------------------
    # 2. Image Resolution & Quiet Zone (Max 25 points)
    # -------------------------------------------------------------------------
    box_size = max(4, min(int(size), 30))
    border_modules = max(1, min(int(border), 10))

    res_score = 0
    if box_size >= 10:
        res_score += 15
    elif box_size >= 8:
        res_score += 12
    elif box_size >= 6:
        res_score += 8
    else:
        res_score += 4
        recommendations.append("Box size is low. Increase module size to 8 or 10 for crisper scanning on mobile displays.")

    if border_modules >= 4:
        res_score += 10
    elif border_modules >= 2:
        res_score += 7
    else:
        res_score += 2
        recommendations.append("Quiet zone (border) is below 2 modules. Increase the border to at least 4 modules so camera sensors can isolate the finder patterns.")

    breakdown["resolution"] = {
        "score": res_score,
        "max": 25,
        "box_size": box_size,
        "border": border_modules
    }
    score += res_score

    # -------------------------------------------------------------------------
    # 3. Payload Complexity vs Error Correction (Max 25 points)
    # -------------------------------------------------------------------------
    content_len = len(content or "")
    ec = error_correction.upper() if error_correction in ("L", "M", "Q", "H") else "M"
    complexity_score = 0

    if content_len <= 80:
        complexity_score = 25
    elif content_len <= 200:
        complexity_score = 22 if ec in ("M", "Q", "H") else 18
    elif content_len <= 400:
        complexity_score = 20 if ec in ("M", "Q") else 14
    else:
        complexity_score = 15 if ec in ("M", "Q") else 10
        recommendations.append("High payload character length creates a dense grid of modules. Consider shortening URL links to improve optical scannability.")

    breakdown["complexity"] = {
        "score": complexity_score,
        "max": 25,
        "character_length": content_len,
        "error_correction": ec
    }
    score += complexity_score

    # -------------------------------------------------------------------------
    # 4. Logo Obstruction & Parity Redundancy (Max 15 points)
    # -------------------------------------------------------------------------
    logo_score = 15
    if has_logo:
        if ec == "H":
            logo_score = 15
        elif ec == "Q":
            logo_score = 9
            recommendations.append("A center logo is embedded with Level Q redundancy. Elevate error correction to Level H (30%) to ensure all data can be recovered.")
        else:
            logo_score = 3
            recommendations.append("Warning: Logo embedded with low error correction (Level L or M). QR codes with logos may fail to scan without Level H error correction.")

        if logo_ratio > 0.25:
            logo_score = max(0, logo_score - 5)
            recommendations.append("Logo size exceeds 25% of the total QR area. Reduce logo dimensions to under 22% to avoid covering data codewords.")

    breakdown["logo"] = {
        "score": logo_score,
        "max": 15,
        "has_logo": has_logo,
        "effective_ec": ec
    }
    score += logo_score

    # Clamp base score
    total_score = max(0, min(100, score))

    # Critical contrast bottleneck cap: If contrast ratio is critically low (< 2.5),
    # physical smartphone cameras cannot differentiate modules regardless of resolution.
    if contrast_ratio < 2.5:
        total_score = min(total_score, 45)
    elif contrast_ratio < 3.5:
        total_score = min(total_score, 65)

    # Rating categorization
    if total_score >= 85:
        rating = "Excellent"
        summary = "Optimal scannability across standard and budget smartphone cameras in all lighting conditions."
    elif total_score >= 70:
        rating = "Good"
        summary = "High scanning reliability in regular lighting conditions."
    elif total_score >= 50:
        rating = "Needs Improvement"
        summary = "May encounter scanning delays on low-resolution cameras or in dim environments."
    else:
        rating = "Poor"
        summary = "High risk of scanning failure. Review the recommendations below to improve scannability."

    return {
        "score": total_score,
        "rating": rating,
        "summary": summary,
        "recommendations": recommendations,
        "breakdown": breakdown
    }
