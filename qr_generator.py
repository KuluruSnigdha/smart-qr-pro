"""
Smart QR Pro - QR Code Generator & Designer
===========================================
Generates highly customizable QR codes with custom colors, size,
error correction levels, center logos, and printable posters.
Integrates with qr_customizer for scannability validation and color presets.
"""

import os
import uuid
from typing import Optional, Tuple, Dict, Any
from PIL import Image, ImageDraw, ImageFont

from validators import validate_hex_color, sanitize_filename
from qr_customizer import (
    generate_customized_qr,
    embed_center_logo,
    validate_scannability,
    ERROR_CORRECTION_LEVELS,
    COLOR_PRESETS
)

# Output directories (uses /tmp on read-only serverless hosts like Vercel)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_IS_SERVERLESS = bool(os.environ.get("VERCEL") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME")) or not os.access(BASE_DIR, os.W_OK)
GENERATED_DIR = "/tmp/generated_qr" if _IS_SERVERLESS else os.path.join(BASE_DIR, "generated_qr")
UPLOADS_DIR = "/tmp/uploads" if _IS_SERVERLESS else os.path.join(BASE_DIR, "uploads")

os.makedirs(GENERATED_DIR, exist_ok=True)
os.makedirs(UPLOADS_DIR, exist_ok=True)

# Backwards compatible alias
ERROR_CORRECTION_MAP = ERROR_CORRECTION_LEVELS


def generate_qr_image(
    content: str,
    foreground_color: str = "#000000",
    background_color: str = "#FFFFFF",
    size: int = 10,
    border: int = 4,
    error_correction: str = "M",
    logo_path: Optional[str] = None,
    module_style: str = "square",
    gradient_mode: str = "solid",
    fg_color_end: Optional[str] = None,
    frame_style: str = "none",
    frame_text: str = "SCAN ME"
) -> Tuple[Image.Image, str]:
    """
    Generates a PIL Image representing the QR code with given configurations.
    Returns (pil_image, error_correction_used).
    """
    img, ec_used, _ = generate_customized_qr(
        content=content,
        foreground_color=foreground_color,
        background_color=background_color,
        size=size,
        border=border,
        error_correction=error_correction,
        logo_path=logo_path,
        module_style=module_style,
        gradient_mode=gradient_mode,
        fg_color_end=fg_color_end,
        frame_style=frame_style,
        frame_text=frame_text
    )
    return img, ec_used


def save_qr_code(
    content: str,
    filename_prefix: str = "qr",
    foreground_color: str = "#000000",
    background_color: str = "#FFFFFF",
    size: int = 10,
    border: int = 4,
    error_correction: str = "M",
    logo_path: Optional[str] = None,
    module_style: str = "square",
    gradient_mode: str = "solid",
    fg_color_end: Optional[str] = None,
    frame_style: str = "none",
    frame_text: str = "SCAN ME"
) -> Tuple[str, str, str]:
    """
    Generates and saves the QR code PNG file into generated_qr directory.
    Returns (relative_file_path, absolute_file_path, error_correction_used).
    """
    clean_prefix = sanitize_filename(filename_prefix)
    unique_suffix = uuid.uuid4().hex[:8]
    filename = f"{clean_prefix}_{unique_suffix}.png"
    abs_path = os.path.join(GENERATED_DIR, filename)

    img, ec_used = generate_qr_image(
        content=content,
        foreground_color=foreground_color,
        background_color=background_color,
        size=size,
        border=border,
        error_correction=error_correction,
        logo_path=logo_path,
        module_style=module_style,
        gradient_mode=gradient_mode,
        fg_color_end=fg_color_end,
        frame_style=frame_style,
        frame_text=frame_text
    )

    img.save(abs_path, format="PNG")
    rel_path = f"generated_qr/{filename}"

    return rel_path, abs_path, ec_used


def save_qr_code_svg(
    content: str,
    filename_prefix: str = "qr",
    foreground_color: str = "#000000",
    background_color: str = "#FFFFFF",
    size: int = 10,
    border: int = 4,
    error_correction: str = "M"
) -> Tuple[str, str]:
    """
    Generates a Scalable Vector Graphics (SVG) QR code file into generated_qr directory.
    Returns (relative_file_path, absolute_file_path).
    """
    import qrcode.image.svg
    clean_prefix = sanitize_filename(filename_prefix)
    filename = f"{clean_prefix}_{uuid.uuid4().hex[:8]}.svg"
    abs_path = os.path.join(GENERATED_DIR, filename)

    ec_level_str = error_correction.upper() if error_correction in ERROR_CORRECTION_LEVELS else "M"
    ec_level = ERROR_CORRECTION_LEVELS[ec_level_str]

    qr = qrcode.QRCode(
        version=None,
        error_correction=ec_level,
        box_size=max(4, min(int(size), 30)),
        border=max(1, min(int(border), 10)),
        image_factory=qrcode.image.svg.SvgPathImage
    )
    qr.add_data((content or "").strip())
    qr.make(fit=True)

    svg_img = qr.make_image(
        fill_color=validate_hex_color(foreground_color, "#000000"),
        back_color=validate_hex_color(background_color, "#FFFFFF")
    )
    svg_img.save(abs_path)
    rel_path = f"generated_qr/{filename}"
    return rel_path, abs_path


def save_qr_code_pdf(
    content: str,
    filename_prefix: str = "qr",
    foreground_color: str = "#000000",
    background_color: str = "#FFFFFF",
    size: int = 10,
    border: int = 4,
    error_correction: str = "M",
    logo_path: Optional[str] = None,
    module_style: str = "square",
    gradient_mode: str = "solid",
    fg_color_end: Optional[str] = None,
    frame_style: str = "none",
    frame_text: str = "SCAN ME"
) -> Tuple[str, str]:
    """
    Generates a print-ready 300 DPI PDF document containing the QR code.
    Returns (relative_file_path, absolute_file_path).
    """
    clean_prefix = sanitize_filename(filename_prefix)
    filename = f"{clean_prefix}_{uuid.uuid4().hex[:8]}.pdf"
    abs_path = os.path.join(GENERATED_DIR, filename)

    img, _ = generate_qr_image(
        content=content,
        foreground_color=foreground_color,
        background_color=background_color,
        size=size,
        border=border,
        error_correction=error_correction,
        logo_path=logo_path,
        module_style=module_style,
        gradient_mode=gradient_mode,
        fg_color_end=fg_color_end,
        frame_style=frame_style,
        frame_text=frame_text
    )

    rgb_img = Image.new("RGB", img.size, (255, 255, 255))
    if img.mode == "RGBA":
        rgb_img.paste(img, mask=img.split()[3])
    else:
        rgb_img.paste(img)

    rgb_img.save(abs_path, "PDF", resolution=300.0)
    rel_path = f"generated_qr/{filename}"
    return rel_path, abs_path


def generate_qr_poster(
    qr_image_path: str,
    title: str = "SCAN ME",
    subtitle: str = "Use your smartphone camera",
    output_filename: Optional[str] = None
) -> str:
    """
    Creates a printable presentation poster card containing the QR code,
    a high-contrast header in lavender tones, descriptive subtitle, and professional border.
    Returns the absolute path to the generated poster image.
    """
    if not os.path.exists(qr_image_path):
        raise FileNotFoundError(f"QR image not found: {qr_image_path}")

    qr_img = Image.open(qr_image_path).convert("RGBA")

    # Standard poster dimensions: 600 x 800 px
    poster_w, poster_h = 600, 800
    poster = Image.new("RGBA", (poster_w, poster_h), (255, 255, 255, 255))
    draw = ImageDraw.Draw(poster)

    # Lavender top banner
    banner_height = 140
    draw.rectangle([(0, 0), (poster_w, banner_height)], fill="#6B4E9B")

    # Draw Title text on banner
    try:
        title_font = ImageFont.load_default(size=28)
        subtitle_font = ImageFont.load_default(size=18)
        footer_font = ImageFont.load_default(size=14)
    except Exception:
        title_font = ImageFont.load_default()
        subtitle_font = ImageFont.load_default()
        footer_font = ImageFont.load_default()

    # Draw title
    title_text = (title or "SCAN ME").upper()
    title_bbox = draw.textbbox((0, 0), title_text, font=title_font)
    title_w = title_bbox[2] - title_bbox[0]
    draw.text(((poster_w - title_w) // 2, 40), title_text, fill="#FFFFFF", font=title_font)

    # Draw banner subtitle
    sub_text = subtitle or "Quick Scan & Connect"
    sub_bbox = draw.textbbox((0, 0), sub_text, font=subtitle_font)
    sub_w = sub_bbox[2] - sub_bbox[0]
    draw.text(((poster_w - sub_w) // 2, 85), sub_text, fill="#F3EEF9", font=subtitle_font)

    # Scale and center QR code on poster
    target_qr_size = 420
    qr_img.thumbnail((target_qr_size, target_qr_size), Image.Resampling.LANCZOS)
    q_w, q_h = qr_img.size
    qr_x = (poster_w - q_w) // 2
    qr_y = banner_height + ((poster_h - banner_height - 80) - q_h) // 2

    # Draw card shadow box around QR code
    box_pad = 16
    draw.rounded_rectangle(
        [(qr_x - box_pad, qr_y - box_pad), (qr_x + q_w + box_pad, qr_y + q_h + box_pad)],
        radius=14,
        fill="#FAF7FD",
        outline="#EADAEE",
        width=2
    )

    poster.paste(qr_img, (qr_x, qr_y), mask=qr_img)

    # Footer note
    footer_text = "Generated with Smart QR Pro"
    f_bbox = draw.textbbox((0, 0), footer_text, font=footer_font)
    f_w = f_bbox[2] - f_bbox[0]
    draw.text(((poster_w - f_w) // 2, poster_h - 45), footer_text, fill="#766885", font=footer_font)

    # Save poster
    if not output_filename:
        output_filename = f"poster_{uuid.uuid4().hex[:8]}.png"

    poster_path = os.path.join(GENERATED_DIR, output_filename)
    poster.save(poster_path, format="PNG")
    return poster_path
