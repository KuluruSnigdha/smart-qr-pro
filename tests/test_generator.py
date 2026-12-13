"""
Unit and integration tests for QR Generator module.
"""

import os
import pytest
from PIL import Image

from qr_generator import (
    generate_qr_image,
    save_qr_code,
    generate_qr_poster,
    GENERATED_DIR,
    ERROR_CORRECTION_MAP
)


def test_generate_simple_qr():
    img, ec_used = generate_qr_image("https://example.com", "#000000", "#FFFFFF", size=8, error_correction="M")
    assert isinstance(img, Image.Image)
    assert ec_used == "M"
    assert img.size[0] > 100
    assert img.size[1] > 100


def test_empty_content_raises_error():
    with pytest.raises(ValueError):
        generate_qr_image("")


def test_custom_colors_and_error_correction():
    img, ec_used = generate_qr_image("Custom Color Test", "#FF0000", "#FFFF00", size=10, error_correction="H")
    assert ec_used == "H"
    assert isinstance(img, Image.Image)


def test_save_qr_code():
    rel_path, abs_path, ec_used = save_qr_code(
        content="Test Save Functionality",
        filename_prefix="pytest_sample",
        foreground_color="#000000",
        background_color="#FFFFFF"
    )
    assert os.path.exists(abs_path)
    assert rel_path.startswith("generated_qr/")
    assert ec_used == "M"

    # Cleanup generated test image
    if os.path.exists(abs_path):
        os.remove(abs_path)


def test_generate_qr_poster():
    # First create a temporary QR image
    _, abs_path, _ = save_qr_code("Poster Test QR", "poster_src")
    poster_path = generate_qr_poster(abs_path, title="SCAN THIS NOW", subtitle="Unit Test Subtitle")

    assert os.path.exists(poster_path)
    with Image.open(poster_path) as poster_img:
        assert poster_img.size == (600, 800)

    # Cleanup
    if os.path.exists(abs_path):
        os.remove(abs_path)
    if os.path.exists(poster_path):
        os.remove(poster_path)


def test_generate_lavender_and_pink_presets():
    """Verify QR generation using the lavender and light-pink presets."""
    # Lavender preset
    img_lav, ec_lav = generate_qr_image("https://example.com/lavender", "#5B4B8A", "#FAF7FD", size=6)
    assert isinstance(img_lav, Image.Image)
    assert ec_lav == "M"

    # Pink preset
    img_pink, ec_pink = generate_qr_image("https://example.com/pink", "#B83280", "#FFF5F7", size=6)
    assert isinstance(img_pink, Image.Image)
    assert ec_pink == "M"


def test_generate_different_content_payloads():
    """Verify QR generation across different payload formats."""
    payloads = [
        "WIFI:T:WPA;S:Home_Network;P:MySecretPass;H:false;;",
        "BEGIN:VCARD\nVERSION:3.0\nFN:John Doe\nTEL:1234567890\nEND:VCARD",
        "upi://pay?pa=test@upi&pn=TestUser&am=100.00&cu=INR",
        "https://wa.me/919876543210?text=Hello",
        "SMSTO:+919876543210:Hello SMS",
        "mailto:test@example.com?subject=Inquiry"
    ]
    for p in payloads:
        img, ec = generate_qr_image(p, "#111827", "#FFFFFF", size=6)
        assert isinstance(img, Image.Image)
        assert img.size[0] > 0

