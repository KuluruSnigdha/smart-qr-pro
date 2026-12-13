"""
Smart QR Pro - QR Code Customization Engine
============================================
Handles advanced visual styling, color presets, error correction management,
center logo embedding with safe boundary badges, color contrast calculations,
and QR scannability validation using Python, Pillow, and qrcode.
"""

import os
import math
import qrcode
from qrcode.constants import (
    ERROR_CORRECT_L,
    ERROR_CORRECT_M,
    ERROR_CORRECT_Q,
    ERROR_CORRECT_H
)
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.moduledrawers.pil import (
    SquareModuleDrawer,
    GappedSquareModuleDrawer,
    CircleModuleDrawer,
    RoundedModuleDrawer,
    VerticalBarsDrawer,
    HorizontalBarsDrawer
)
from qrcode.image.styles.colormasks import (
    SolidFillColorMask,
    RadialGradiantColorMask,
    SquareGradiantColorMask,
    HorizontalGradiantColorMask,
    VerticalGradiantColorMask
)
from PIL import Image, ImageDraw, ImageFont
from typing import Optional, Tuple, Dict, Any, List

from validators import validate_hex_color, sanitize_filename

# Predefined color presets adhering to the elegant lavender & light-pink design system
COLOR_PRESETS: Dict[str, Dict[str, str]] = {
    "lavender_white": {
        "name": "Lavender & White",
        "fg": "#5B4B8A",
        "bg": "#FAF7FD",
        "accent": "#9B72CF"
    },
    "pink_white": {
        "name": "Light Pink & White",
        "fg": "#B83280",
        "bg": "#FFF5F7",
        "accent": "#D46A88"
    },
    "purple_white": {
        "name": "Purple & White",
        "fg": "#4A154B",
        "bg": "#FFFFFF",
        "accent": "#6B4E9B"
    },
    "black_white": {
        "name": "Classic Black & White",
        "fg": "#111827",
        "bg": "#FFFFFF",
        "accent": "#374151"
    },
    "deep_violet": {
        "name": "Deep Violet",
        "fg": "#3B2864",
        "bg": "#F5F0FB",
        "accent": "#7356A5"
    }
}

# Error correction mapping
ERROR_CORRECTION_LEVELS = {
    "L": ERROR_CORRECT_L,  # ~7% error recovery
    "M": ERROR_CORRECT_M,  # ~15% error recovery (Standard)
    "Q": ERROR_CORRECT_Q,  # ~25% error recovery
    "H": ERROR_CORRECT_H   # ~30% error recovery (Required for logos)
}


def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    """Converts a sanitized 6-character hex color to an (R, G, B) tuple."""
    clean_hex = hex_color.lstrip('#')
    if len(clean_hex) != 6:
        clean_hex = "000000"
    return tuple(int(clean_hex[i:i+2], 16) for i in (0, 2, 4))


def calculate_relative_luminance(hex_color: str) -> float:
    """
    Calculates relative luminance of a color based on W3C WCAG 2.1 specifications.
    L = 0.2126 * R + 0.7152 * G + 0.0722 * B after sRGB gamma correction.
    """
    r, g, b = hex_to_rgb(hex_color)
    rgb_normalized = [c / 255.0 for c in (r, g, b)]
    transformed = []
    for c in rgb_normalized:
        if c <= 0.03928:
            transformed.append(c / 12.92)
        else:
            transformed.append(((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * transformed[0] + 0.7152 * transformed[1] + 0.0722 * transformed[2]


def calculate_contrast_ratio(fg_color: str, bg_color: str) -> float:
    """
    Calculates contrast ratio between foreground and background colors.
    Formula: (L1 + 0.05) / (L2 + 0.05) where L1 is the lighter luminance.
    Range: 1.0 (no contrast) to 21.0 (maximum contrast).
    """
    lum_fg = calculate_relative_luminance(fg_color)
    lum_bg = calculate_relative_luminance(bg_color)
    l1 = max(lum_fg, lum_bg)
    l2 = min(lum_fg, lum_bg)
    return round((l1 + 0.05) / (l2 + 0.05), 2)


def validate_scannability(
    fg_color: str,
    bg_color: str,
    error_correction: str = "M",
    has_logo: bool = False,
    border: int = 4
) -> Dict[str, Any]:
    """
    Analyzes QR code color choices, error correction, and logo options
    to evaluate real-world camera scannability.
    Warns users if colors or contrast will cause scanning failures.
    """
    fg = validate_hex_color(fg_color, "#000000")
    bg = validate_hex_color(bg_color, "#FFFFFF")
    ratio = calculate_contrast_ratio(fg, bg)
    warnings: List[str] = []

    lum_fg = calculate_relative_luminance(fg)
    lum_bg = calculate_relative_luminance(bg)

    # Inverted QR codes: foreground is lighter than background
    is_inverted = lum_fg > lum_bg
    if is_inverted:
        warnings.append(
            "Inverted Colors: Foreground is lighter than background. Some physical barcode scanners and older camera apps struggle with light-on-dark QR codes."
        )

    # Contrast threshold evaluation
    if ratio < 2.5:
        rating = "Poor"
        is_scannable = False
        warnings.append(
            f"Critically Low Contrast ({ratio}:1): This QR code will likely NOT be readable by standard smartphone cameras. Choose contrasting colors."
        )
    elif ratio < 4.0:
        rating = "Fair"
        is_scannable = True
        warnings.append(
            f"Moderate Contrast ({ratio}:1): QR code should scan in good lighting, but may fail under dim conditions or screen reflections."
        )
    elif ratio < 7.0:
        rating = "Good"
        is_scannable = True
    else:
        rating = "Excellent"
        is_scannable = True

    # Border / Quiet Zone check
    if border < 2:
        warnings.append(
            "Minimal Border: A quiet zone of at least 2 to 4 modules is strongly recommended so camera sensors can isolate the QR boundaries."
        )

    # Logo error correction requirement
    if has_logo and error_correction.upper() != "H":
        warnings.append(
            "Logo Embedded: Error correction will be automatically elevated to 'High' (Level H, 30% redundancy) to preserve scannability."
        )

    return {
        "is_scannable": is_scannable,
        "contrast_ratio": ratio,
        "rating": rating,
        "is_inverted": is_inverted,
        "warnings": warnings
    }


def embed_center_logo(
    qr_image: Image.Image,
    logo_path: str,
    background_color: str = "#FFFFFF"
) -> Image.Image:
    """
    Safely embeds a center logo into the QR image without breaking data modules.
    Adds a neat padded circular/rounded background badge behind the logo.
    """
    if not os.path.exists(logo_path):
        return qr_image

    logo = Image.open(logo_path).convert("RGBA")
    qr_w, qr_h = qr_image.size

    # Limit logo to 22% of QR code width for optimal scannability
    max_logo_size = int(qr_w * 0.22)
    logo.thumbnail((max_logo_size, max_logo_size), Image.Resampling.LANCZOS)
    logo_w, logo_h = logo.size

    # Create background badge (padding around logo)
    padding = 8
    badge_w = logo_w + padding * 2
    badge_h = logo_h + padding * 2

    # Draw rounded rectangle badge matching background color
    badge = Image.new("RGBA", (badge_w, badge_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(badge)
    radius = 10

    rgb_bg = hex_to_rgb(background_color) + (255,)

    draw.rounded_rectangle(
        [(0, 0), (badge_w, badge_h)],
        radius=radius,
        fill=rgb_bg,
        outline=(210, 200, 225, 200),
        width=2
    )

    # Paste logo onto badge
    badge.paste(logo, (padding, padding), mask=logo)

    # Calculate center position on QR code
    pos_x = (qr_w - badge_w) // 2
    pos_y = (qr_h - badge_h) // 2

    qr_image.paste(badge, (pos_x, pos_y), mask=badge)
    return qr_image


# Supported module drawer styles and gradient modes
MODULE_STYLES: Dict[str, Any] = {
    "square": SquareModuleDrawer,
    "gapped": GappedSquareModuleDrawer,
    "rounded": RoundedModuleDrawer,
    "circle": CircleModuleDrawer,
    "vertical_bars": VerticalBarsDrawer,
    "horizontal_bars": HorizontalBarsDrawer,
}

GRADIENT_MODES = ("solid", "horizontal", "vertical", "diagonal", "radial")
FRAME_STYLES = ("none", "card", "pill", "top_badge")


def _build_color_mask(
    gradient_mode: str,
    fg_rgb: Tuple[int, int, int],
    fg_end_rgb: Tuple[int, int, int],
    bg_rgb: Tuple[int, int, int]
):
    """Builds the appropriate qrcode ColorMask for solid or gradient rendering."""
    mode = (gradient_mode or "solid").lower()
    if mode == "horizontal":
        return HorizontalGradiantColorMask(back_color=bg_rgb, left_color=fg_rgb, right_color=fg_end_rgb)
    if mode == "vertical":
        return VerticalGradiantColorMask(back_color=bg_rgb, top_color=fg_rgb, bottom_color=fg_end_rgb)
    if mode == "diagonal":
        return SquareGradiantColorMask(back_color=bg_rgb, center_color=fg_rgb, edge_color=fg_end_rgb)
    if mode == "radial":
        return RadialGradiantColorMask(back_color=bg_rgb, center_color=fg_rgb, edge_color=fg_end_rgb)
    return SolidFillColorMask(back_color=bg_rgb, front_color=fg_rgb)


def apply_qr_frame(
    qr_image: Image.Image,
    frame_style: str = "none",
    frame_text: str = "SCAN ME",
    accent_color: str = "#5B4B8A",
    background_color: str = "#FFFFFF"
) -> Image.Image:
    """
    Wraps a QR code image inside a stylized Call-To-Action (CTA) frame.
    Supported styles: 'none', 'card', 'pill', 'top_badge'.
    """
    style = (frame_style or "none").lower()
    if style == "none" or style not in FRAME_STYLES:
        return qr_image

    qr_w, qr_h = qr_image.size
    clean_accent = validate_hex_color(accent_color, "#5B4B8A")
    clean_bg = validate_hex_color(background_color, "#FFFFFF")
    label = (frame_text or "SCAN ME").strip()[:28].upper() or "SCAN ME"

    # Choose crisp text color on accent banner using luminance
    text_color = "#FFFFFF" if calculate_relative_luminance(clean_accent) < 0.45 else "#111827"

    pad = max(18, int(qr_w * 0.065))
    banner_h = max(44, int(qr_w * 0.16))
    font_size = max(14, min(28, int(qr_w * 0.068)))
    try:
        font = ImageFont.load_default(size=font_size)
    except Exception:
        font = ImageFont.load_default()

    canvas_w = qr_w + pad * 2
    canvas_h = qr_h + pad * 2 + banner_h
    framed = Image.new("RGBA", (canvas_w, canvas_h), (255, 255, 255, 0))
    draw = ImageDraw.Draw(framed)

    radius = max(14, int(qr_w * 0.05))
    # Outer card container
    draw.rounded_rectangle(
        [(2, 2), (canvas_w - 3, canvas_h - 3)],
        radius=radius,
        fill=clean_bg,
        outline=clean_accent,
        width=max(3, int(qr_w * 0.012))
    )

    if style == "top_badge":
        # Top header bar + QR below
        draw.rounded_rectangle(
            [(pad, pad // 2 + 4), (canvas_w - pad, pad // 2 + banner_h - 4)],
            radius=banner_h // 2,
            fill=clean_accent
        )
        bbox = draw.textbbox((0, 0), label, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text(
            ((canvas_w - tw) // 2, pad // 2 + 4 + (banner_h - 8 - th) // 2 - 2),
            label,
            fill=text_color,
            font=font
        )
        framed.paste(qr_image, (pad, pad // 2 + banner_h + 6), mask=qr_image)
    elif style == "pill":
        # QR on top + centered pill CTA at bottom
        framed.paste(qr_image, (pad, pad), mask=qr_image)
        pill_y1 = qr_h + pad + 6
        pill_y2 = canvas_h - max(10, pad // 2)
        pill_x1 = max(pad, int(canvas_w * 0.14))
        pill_x2 = canvas_w - pill_x1
        draw.rounded_rectangle(
            [(pill_x1, pill_y1), (pill_x2, pill_y2)],
            radius=(pill_y2 - pill_y1) // 2,
            fill=clean_accent
        )
        bbox = draw.textbbox((0, 0), label, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text(
            ((canvas_w - tw) // 2, pill_y1 + (pill_y2 - pill_y1 - th) // 2 - 2),
            label,
            fill=text_color,
            font=font
        )
    else:
        # "card": QR on top + full-width bottom accent banner
        framed.paste(qr_image, (pad, pad), mask=qr_image)
        ban_y1 = qr_h + pad + 4
        ban_y2 = canvas_h - 4
        draw.rounded_rectangle(
            [(6, ban_y1), (canvas_w - 7, ban_y2)],
            radius=max(10, radius - 4),
            fill=clean_accent
        )
        bbox = draw.textbbox((0, 0), label, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text(
            ((canvas_w - tw) // 2, ban_y1 + (ban_y2 - ban_y1 - th) // 2 - 2),
            label,
            fill=text_color,
            font=font
        )

    return framed


def generate_customized_qr(
    content: str,
    foreground_color: str = "#5B4B8A",
    background_color: str = "#FAF7FD",
    size: int = 10,
    border: int = 4,
    error_correction: str = "M",
    logo_path: Optional[str] = None,
    module_style: str = "square",
    gradient_mode: str = "solid",
    fg_color_end: Optional[str] = None,
    frame_style: str = "none",
    frame_text: str = "SCAN ME"
) -> Tuple[Image.Image, str, Dict[str, Any]]:
    """
    Generates a customized QR code PIL Image with full styling, module shapes,
    color gradients, center logo embedding, and CTA framing applied.
    Returns:
        (pil_image, effective_error_correction, scannability_report)
    """
    if not content or not content.strip():
        raise ValueError("QR code content cannot be empty.")

    fg = validate_hex_color(foreground_color, "#5B4B8A")
    bg = validate_hex_color(background_color, "#FAF7FD")
    grad_mode = (gradient_mode or "solid").lower()
    if grad_mode not in GRADIENT_MODES:
        grad_mode = "solid"
    fg_end = validate_hex_color(fg_color_end or "#D46A88", "#D46A88") if grad_mode != "solid" else fg

    # If center logo is present, elevate error correction to 'H'
    has_logo = bool(logo_path and os.path.exists(logo_path))
    ec_level_str = "H" if has_logo else (error_correction.upper() if error_correction in ERROR_CORRECTION_LEVELS else "M")
    ec_level = ERROR_CORRECTION_LEVELS[ec_level_str]

    # Constrain size and border
    box_size = max(4, min(int(size), 30))
    border_size = max(1, min(int(border), 10))

    # Evaluate scannability (use worst-case contrast if gradient is active)
    scannability = validate_scannability(
        fg_color=fg,
        bg_color=bg,
        error_correction=ec_level_str,
        has_logo=has_logo,
        border=border_size
    )
    if grad_mode != "solid" and fg_end != fg:
        end_contrast = calculate_contrast_ratio(fg_end, bg)
        if end_contrast < scannability["contrast_ratio"]:
            scannability["contrast_ratio"] = end_contrast
            if end_contrast < 2.5:
                scannability["rating"] = "Poor"
                scannability["is_scannable"] = False
                scannability["warnings"].append(
                    f"Gradient end color has critically low contrast ({end_contrast}:1) against background."
                )

    qr = qrcode.QRCode(
        version=None,
        error_correction=ec_level,
        box_size=box_size,
        border=border_size,
    )
    qr.add_data(content.strip())
    qr.make(fit=True)

    style_key = (module_style or "square").lower()
    use_styled = style_key != "square" or grad_mode != "solid"

    if use_styled and style_key in MODULE_STYLES:
        drawer_cls = MODULE_STYLES.get(style_key, SquareModuleDrawer)
        color_mask = _build_color_mask(
            grad_mode,
            hex_to_rgb(fg),
            hex_to_rgb(fg_end),
            hex_to_rgb(bg)
        )
        img = qr.make_image(
            image_factory=StyledPilImage,
            module_drawer=drawer_cls(),
            color_mask=color_mask
        ).convert("RGBA")
    else:
        img = qr.make_image(fill_color=fg, back_color=bg).convert("RGBA")

    # Embed center logo if provided
    if has_logo:
        try:
            img = embed_center_logo(img, logo_path, bg)
        except Exception as e:
            scannability["warnings"].append(f"Logo embedding note: {str(e)}")

    # Apply CTA frame if selected
    if frame_style and frame_style.lower() != "none":
        img = apply_qr_frame(
            img,
            frame_style=frame_style,
            frame_text=frame_text,
            accent_color=fg,
            background_color=bg
        )

    return img, ec_level_str, scannability
