"""
Smart QR Pro - Test Suite for Customization Engine (tests/test_customizer.py)
=============================================================================
Verifies color presets, WCAG luminance & contrast ratio math,
scannability evaluation thresholds, and logo badge embedding.
"""

import os
import pytest
from PIL import Image

from qr_customizer import (
    COLOR_PRESETS,
    hex_to_rgb,
    calculate_relative_luminance,
    calculate_contrast_ratio,
    validate_scannability,
    generate_customized_qr,
    embed_center_logo
)


def test_color_presets_structure():
    """Verify predefined presets contain required keys and valid hex codes."""
    assert "lavender_white" in COLOR_PRESETS
    assert "pink_white" in COLOR_PRESETS
    assert "purple_white" in COLOR_PRESETS
    assert "black_white" in COLOR_PRESETS

    for key, preset in COLOR_PRESETS.items():
        assert "name" in preset
        assert "fg" in preset
        assert "bg" in preset
        assert preset["fg"].startswith("#")
        assert preset["bg"].startswith("#")


def test_hex_to_rgb():
    """Verify hex color translation to RGB integer tuples."""
    assert hex_to_rgb("#FFFFFF") == (255, 255, 255)
    assert hex_to_rgb("#000000") == (0, 0, 0)
    assert hex_to_rgb("5B4B8A") == (91, 75, 138)


def test_luminance_and_contrast_ratio():
    """Verify relative luminance and WCAG contrast ratio calculations."""
    lum_white = calculate_relative_luminance("#FFFFFF")
    lum_black = calculate_relative_luminance("#000000")

    assert lum_white == pytest.approx(1.0, 0.01)
    assert lum_black == pytest.approx(0.0, 0.01)

    contrast_bw = calculate_contrast_ratio("#000000", "#FFFFFF")
    assert contrast_bw == pytest.approx(21.0, 0.1)

    contrast_same = calculate_contrast_ratio("#FFFFFF", "#FFFFFF")
    assert contrast_same == pytest.approx(1.0, 0.01)


def test_scannability_validation():
    """Verify contrast warnings and scannability ratings."""
    # High contrast: Black on White
    report_good = validate_scannability("#000000", "#FFFFFF")
    assert report_good["is_scannable"] is True
    assert report_good["rating"] in ["Good", "Excellent"]
    assert report_good["contrast_ratio"] >= 7.0

    # Low contrast: Light Gray on White
    report_poor = validate_scannability("#E0E0E0", "#FFFFFF")
    assert report_poor["rating"] == "Poor"
    assert report_poor["is_scannable"] is False
    assert any("Low Contrast" in w for w in report_poor["warnings"])

    # Inverted colors: White on Black
    report_inv = validate_scannability("#FFFFFF", "#000000")
    assert report_inv["is_inverted"] is True
    assert any("Inverted" in w for w in report_inv["warnings"])


def test_generate_customized_qr():
    """Verify customized QR image generation with lavender palette."""
    preset = COLOR_PRESETS["lavender_white"]
    img, ec_used, scannability = generate_customized_qr(
        content="https://github.com",
        foreground_color=preset["fg"],
        background_color=preset["bg"],
        size=8,
        border=3,
        error_correction="Q"
    )

    assert isinstance(img, Image.Image)
    assert ec_used == "Q"
    assert scannability["is_scannable"] is True
    assert img.size[0] > 0 and img.size[1] > 0


def test_logo_elevation_to_high_error_correction(tmp_path):
    """Verify error correction automatically upgrades to 'H' when a center logo is provided."""
    # Create temporary dummy logo
    dummy_logo_path = tmp_path / "test_logo.png"
    dummy_img = Image.new("RGBA", (50, 50), color=(200, 50, 80, 255))
    dummy_img.save(dummy_logo_path)

    img, ec_used, scannability = generate_customized_qr(
        content="https://example.com/smartqr",
        foreground_color="#4A154B",
        background_color="#FFFFFF",
        error_correction="L",  # Requested L, but should elevate to H due to logo
        logo_path=str(dummy_logo_path)
    )

    assert ec_used == "H"
    assert isinstance(img, Image.Image)
