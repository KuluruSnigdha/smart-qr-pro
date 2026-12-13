"""
Unit and integration tests for SQLite Database operations.
Uses an isolated temporary SQLite database file to ensure tests are repeatable.
"""

import os
import pytest
from database import (
    init_db,
    insert_qr_record,
    get_qr_records,
    get_qr_record_by_id,
    update_qr_record,
    toggle_favorite,
    delete_qr_record,
    get_categories,
    insert_scan_history,
    get_scan_history
)

TEST_DB = os.path.join(os.path.dirname(__file__), "test_smart_qr.db")


@pytest.fixture(autouse=True)
def run_around_tests():
    # Setup test DB
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
    init_db(TEST_DB)
    yield
    # Teardown test DB
    if os.path.exists(TEST_DB):
        try:
            os.remove(TEST_DB)
        except Exception:
            pass


def test_init_db_and_default_categories():
    categories = get_categories(TEST_DB)
    assert len(categories) >= 5
    cat_names = [c["name"] for c in categories]
    assert "General" in cat_names
    assert "Business" in cat_names


def test_insert_and_retrieve_qr_record():
    record_data = {
        "name": "Library Portal",
        "category": "General",
        "qr_type": "url",
        "raw_content": "https://library.edu",
        "qr_image_path": "generated_qr/lib.png",
        "foreground_color": "#000000",
        "background_color": "#FFFFFF",
        "size": 10,
        "error_correction": "M",
        "is_dynamic": False,
        "is_favorite": False
    }

    new_id = insert_qr_record(record_data, TEST_DB)
    assert new_id > 0

    record = get_qr_record_by_id(new_id, TEST_DB)
    assert record is not None
    assert record["name"] == "Library Portal"
    assert record["raw_content"] == "https://library.edu"


def test_update_and_toggle_favorite():
    rec_id = insert_qr_record({
        "name": "Initial Name",
        "category": "General",
        "qr_type": "text",
        "raw_content": "Hello World",
        "qr_image_path": "test.png",
        "is_favorite": False
    }, TEST_DB)

    # Test update
    update_qr_record(rec_id, {"name": "Updated Name", "category": "Business"}, TEST_DB)
    updated = get_qr_record_by_id(rec_id, TEST_DB)
    assert updated["name"] == "Updated Name"
    assert updated["category"] == "Business"

    # Test toggle favorite
    assert updated["is_favorite"] == 0
    toggle_favorite(rec_id, TEST_DB)
    fav_rec = get_qr_record_by_id(rec_id, TEST_DB)
    assert fav_rec["is_favorite"] == 1


def test_delete_qr_record():
    rec_id = insert_qr_record({
        "name": "To Delete",
        "category": "General",
        "qr_type": "text",
        "raw_content": "Temporary",
        "qr_image_path": "to_del.png"
    }, TEST_DB)

    image_path = delete_qr_record(rec_id, TEST_DB)
    assert image_path == "to_del.png"
    assert get_qr_record_by_id(rec_id, TEST_DB) is None


def test_scan_history_insert_and_retrieve():
    scan_id = insert_scan_history("https://google.com", "Website URL", source="test", db_path=TEST_DB)
    assert scan_id > 0

    history = get_scan_history(limit=10, db_path=TEST_DB)
    assert len(history) >= 1
    assert history[0]["qr_content"] == "https://google.com"
