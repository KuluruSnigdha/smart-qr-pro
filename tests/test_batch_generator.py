"""
Unit and integration tests for Batch QR Generator.
"""

import os
import pytest
from database import init_db
from batch_generator import process_batch_csv, generate_sample_csv_content

TEST_DB = os.path.join(os.path.dirname(__file__), "test_batch.db")
TEST_CSV = os.path.join(os.path.dirname(__file__), "test_batch.csv")


@pytest.fixture(autouse=True)
def run_around_tests():
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
    init_db(TEST_DB)

    # Create temporary valid CSV
    with open(TEST_CSV, "w", encoding="utf-8") as f:
        f.write("name,content,category\n")
        f.write("Site1,https://site1.com,General\n")
        f.write("Site2,https://site2.com,Business\n")
        f.write("BadRow,,General\n")  # Empty content row to test error catching

    yield

    for path in (TEST_DB, TEST_CSV):
        if os.path.exists(path):
            try:
                os.remove(path)
            except Exception:
                pass


def test_batch_processing_and_zip_creation():
    result = process_batch_csv(TEST_CSV, db_path=TEST_DB)
    assert result["success"] is True
    assert result["total_rows"] == 3
    assert result["success_count"] == 2
    assert result["error_count"] == 1
    assert len(result["errors"]) == 1
    assert "Missing or empty" in result["errors"][0]["error"]

    # Verify ZIP file exists
    assert os.path.exists(result["zip_abs_path"])

    # Clean up zip
    if os.path.exists(result["zip_abs_path"]):
        os.remove(result["zip_abs_path"])


def test_sample_csv_content():
    content = generate_sample_csv_content()
    assert "name,content,category" in content
    assert "College Website" in content
