"""
Smart QR Pro - Advanced Batch QR Code Generator
===============================================
Processes bulk QR code requests from uploaded CSV files:
  - Validates CSV columns and data types
  - Detects empty rows and duplicate payloads/names
  - Fault-tolerant processing (continues even if individual rows fail)
  - Produces structured success/failure counts
  - Generates downloadable CSV error reports
  - Bundles successful QR codes and manifest into a downloadable ZIP archive
"""

import os
import csv
import zipfile
import uuid
from typing import Dict, Any, List, Tuple

from qr_generator import save_qr_code, GENERATED_DIR
from database import insert_qr_record
from validators import validate_hex_color, sanitize_filename
from qr_security import check_payload_security


def process_batch_csv(csv_file_path: str, db_path: str = None) -> Dict[str, Any]:
    """
    Parses and processes a CSV file for batch QR code generation.
    Expected CSV columns:
      - name (required)
      - content (required)
      - category (optional, default: 'General')
      - qr_type (optional, default: 'text')
      - fg_color (optional, default: '#000000')
      - bg_color (optional, default: '#FFFFFF')

    Returns execution summary with list of generated items, duplicates,
    downloadable error report path, and ZIP download path.
    """
    if not os.path.exists(csv_file_path):
        return {
            "success": False,
            "error": "CSV file not found.",
            "total_rows": 0,
            "success_count": 0,
            "error_count": 0,
            "duplicate_count": 0,
            "zip_path": None,
            "error_report_url": None,
            "errors": []
        }

    results = []
    errors = []
    generated_file_paths = []
    seen_contents = set()
    seen_names = set()
    duplicate_count = 0

    try:
        with open(csv_file_path, "r", encoding="utf-8-sig", errors="replace") as f:
            reader = csv.DictReader(f)

            # Validate header has required fields
            fieldnames = [field.strip().lower() for field in (reader.fieldnames or [])]
            if "name" not in fieldnames or "content" not in fieldnames:
                return {
                    "success": False,
                    "error": "Invalid CSV format. Header must contain 'name' and 'content' columns.",
                    "total_rows": 0,
                    "success_count": 0,
                    "error_count": 0,
                    "duplicate_count": 0,
                    "zip_path": None,
                    "error_report_url": None,
                    "errors": []
                }

            row_num = 1
            for raw_row in reader:
                row_num += 1
                if not raw_row or not any(raw_row.values()):
                    # Empty row detection
                    errors.append({
                        "row": row_num,
                        "name": f"Row {row_num}",
                        "error": "Completely empty row skipped.",
                        "suggestion": "Remove empty rows from CSV."
                    })
                    continue

                # Normalize keys to lowercase stripped
                row = {k.strip().lower(): (v.strip() if v else "") for k, v in raw_row.items() if k}

                name = row.get("name", "").strip()
                content = row.get("content", "").strip()
                category = row.get("category", "").strip() or "General"
                qr_type = row.get("qr_type", "").strip() or "text"
                fg_color = validate_hex_color(row.get("fg_color", "#000000"), "#000000")
                bg_color = validate_hex_color(row.get("bg_color", "#FFFFFF"), "#FFFFFF")

                # Validation: Missing content
                if not content:
                    errors.append({
                        "row": row_num,
                        "name": name or f"Row {row_num}",
                        "error": "Missing or empty QR content.",
                        "suggestion": "Provide a valid URL, text, or payload string."
                    })
                    continue

                # Security validation: Block dangerous schemes
                sec_check = check_payload_security(content)
                if not sec_check["is_allowed"]:
                    errors.append({
                        "row": row_num,
                        "name": name or f"Row {row_num}",
                        "error": f"Security violation: {sec_check['warnings'][0] if sec_check['warnings'] else 'Unsafe scheme'}",
                        "suggestion": "Remove javascript: or unsafe script payloads."
                    })
                    continue

                # Duplicate detection
                is_duplicate = content in seen_contents
                if is_duplicate:
                    duplicate_count += 1

                seen_contents.add(content)
                if name:
                    seen_names.add(name)
                else:
                    name = f"Batch_QR_{row_num}"

                try:
                    # Generate and save QR code
                    rel_path, abs_path, ec_used = save_qr_code(
                        content=content,
                        filename_prefix=name,
                        foreground_color=fg_color,
                        background_color=bg_color,
                        size=10,
                        border=4,
                        error_correction="M"
                    )

                    # Insert into SQLite database
                    record_dict = {
                        "name": name,
                        "category": category,
                        "qr_type": qr_type,
                        "raw_content": content,
                        "qr_image_path": rel_path,
                        "foreground_color": fg_color,
                        "background_color": bg_color,
                        "size": 10,
                        "error_correction": ec_used,
                        "has_logo": False,
                        "is_dynamic": False,
                        "dynamic_code": None,
                        "is_favorite": False
                    }
                    insert_qr_record(record_dict, db_path=db_path)

                    generated_file_paths.append((abs_path, os.path.basename(abs_path), name, content))
                    results.append({
                        "row": row_num,
                        "name": name,
                        "content": content,
                        "image_path": rel_path,
                        "is_duplicate": is_duplicate
                    })

                except Exception as ex:
                    errors.append({
                        "row": row_num,
                        "name": name,
                        "error": f"Generation failure: {str(ex)}",
                        "suggestion": "Verify characters and color hex format."
                    })

    except Exception as e:
        return {
            "success": False,
            "error": f"Error reading CSV file: {str(e)}",
            "total_rows": 0,
            "success_count": 0,
            "error_count": 0,
            "duplicate_count": 0,
            "zip_path": None,
            "error_report_url": None,
            "errors": []
        }

    total_rows = len(results) + len(errors)
    error_report_url = None

    # Generate downloadable CSV error report if any errors occurred
    if errors:
        error_filename = f"batch_errors_{uuid.uuid4().hex[:8]}.csv"
        error_abs_path = os.path.join(GENERATED_DIR, error_filename)
        with open(error_abs_path, "w", encoding="utf-8", newline="") as err_f:
            writer = csv.writer(err_f)
            writer.writerow(["Row Number", "Item Name", "Failure Reason", "Recommendation"])
            for err in errors:
                writer.writerow([
                    err.get("row", ""),
                    err.get("name", ""),
                    err.get("error", ""),
                    err.get("suggestion", "")
                ])
        error_report_url = f"/generated_qr/{error_filename}"

    if not generated_file_paths:
        return {
            "success": False,
            "error": "No valid QR codes could be generated from the CSV file.",
            "total_rows": total_rows,
            "success_count": 0,
            "error_count": len(errors),
            "duplicate_count": duplicate_count,
            "zip_path": None,
            "error_report_url": error_report_url,
            "errors": errors
        }

    # Package into a ZIP archive
    zip_filename = f"batch_qr_{uuid.uuid4().hex[:8]}.zip"
    zip_abs_path = os.path.join(GENERATED_DIR, zip_filename)

    with zipfile.ZipFile(zip_abs_path, "w", zipfile.ZIP_DEFLATED) as zipf:
        # Add generated QR images
        for abs_p, arc_name, _, _ in generated_file_paths:
            if os.path.exists(abs_p):
                zipf.write(abs_p, arcname=arc_name)

        # Add a summary manifest CSV inside the zip
        manifest_lines = ["Filename,Name,Content\n"]
        for _, arc_name, n, c in generated_file_paths:
            escaped_content = c.replace('"', '""')
            manifest_lines.append(f'"{arc_name}","{n}","{escaped_content}"\n')
        zipf.writestr("batch_summary.csv", "".join(manifest_lines))

    return {
        "success": True,
        "total_rows": total_rows,
        "success_count": len(results),
        "error_count": len(errors),
        "duplicate_count": duplicate_count,
        "zip_path": f"/generated_qr/{zip_filename}",
        "zip_abs_path": zip_abs_path,
        "error_report_url": error_report_url,
        "items": results,
        "errors": errors
    }


def generate_sample_csv_content() -> str:
    """Returns sample CSV template with standard fields."""
    return (
        "name,content,category,qr_type,fg_color,bg_color\n"
        "College Website,https://www.collegeproject.edu,Business,url,#5B4B8A,#FAF7FD\n"
        "Campus Wi-Fi,WIFI:T:WPA;S:CollegeGuest;P:Welcome2026;;,General,wifi,#111827,#FFFFFF\n"
        "Lead Coordinator,BEGIN:VCARD\\nVERSION:3.0\\nFN:Alex Mercer\\nTEL:9876543210\\nEND:VCARD,Personal,vcard,#4A154B,#FFFFFF\n"
        "Cafeteria Pay,upi://pay?pa=canteen@upi&pn=Cafeteria&am=50.00,Business,upi,#B83280,#FFF5F7\n"
    )
