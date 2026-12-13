"""
Unit and integration tests for Dynamic QR Codes and redirection logic.
"""

import os
import pytest
from datetime import datetime, timedelta
from database import init_db, get_dynamic_link, update_dynamic_link
from dynamic_qr import (
    generate_short_code,
    create_dynamic_qr_entry,
    check_dynamic_link_status,
    handle_redirect
)

TEST_DB = os.path.join(os.path.dirname(__file__), "test_dynamic.db")


@pytest.fixture(autouse=True)
def run_around_tests():
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
    init_db(TEST_DB)
    # Monkeypatch database path in module for tests
    import database
    orig_path = database.DEFAULT_DB_PATH
    database.DEFAULT_DB_PATH = TEST_DB
    yield
    database.DEFAULT_DB_PATH = orig_path
    if os.path.exists(TEST_DB):
        try:
            os.remove(TEST_DB)
        except Exception:
            pass


def test_generate_short_code():
    code1 = generate_short_code(6)
    code2 = generate_short_code(6)
    assert len(code1) == 6
    assert len(code2) == 6
    assert code1 != code2


def test_create_and_redirect_dynamic_qr():
    success, msg, code = create_dynamic_qr_entry(
        title="College Portal",
        target_url="https://portal.example.edu"
    )
    assert success is True
    assert code is not None

    # Simulate redirect
    result = handle_redirect(code, "127.0.0.1", "TestBrowser", "Direct")
    assert result["status"] == "valid"
    assert result["target_url"] == "https://portal.example.edu"

    # Verify click increment
    link = get_dynamic_link(code, TEST_DB)
    assert link["total_clicks"] == 1


def test_dynamic_qr_update_target():
    _, _, code = create_dynamic_qr_entry("Update Test", "https://site-v1.com")
    update_dynamic_link(code, target_url="https://site-v2.com", db_path=TEST_DB)

    result = handle_redirect(code)
    assert result["target_url"] == "https://site-v2.com"


def test_dynamic_qr_disabled_status():
    _, _, code = create_dynamic_qr_entry("Disable Test", "https://site.com")
    update_dynamic_link(code, is_active=0, db_path=TEST_DB)

    check = check_dynamic_link_status(code)
    assert check["status"] == "disabled"
    assert "paused" in check["message"]


def test_dynamic_qr_expired_status():
    # Set expiration date in the past
    past_date = (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d %H:%M")
    _, _, code = create_dynamic_qr_entry("Expired Test", "https://site.com", expires_at=past_date)

    check = check_dynamic_link_status(code)
    assert check["status"] == "expired"
    assert "expired" in check["message"]
