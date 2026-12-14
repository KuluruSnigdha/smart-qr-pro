"""
Smart QR Pro - Flask Application Server
======================================
Main web server orchestrating the presentation layer, REST API endpoints,
and core Python modules (qrcode, OpenCV, SQLite, dynamic redirects).
"""

import os
import io
import uuid
import base64
from datetime import datetime
from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    redirect,
    url_for,
    send_file,
    send_from_directory,
    flash,
    Response
)
from werkzeug.middleware.proxy_fix import ProxyFix

from database import (
    init_db,
    insert_qr_record,
    get_qr_records,
    get_qr_record_by_id,
    update_qr_record,
    toggle_favorite,
    delete_qr_record,
    create_dynamic_link,
    get_dynamic_link,
    get_all_dynamic_links,
    update_dynamic_link,
    insert_scan_history,
    get_scan_history,
    clear_scan_history,
    get_categories,
    add_category,
    export_qr_records_to_csv,
    export_dynamic_analytics_to_csv,
    find_duplicate_qr,
    get_qr_summary_metrics
)
from qr_generator import (
    generate_qr_image,
    save_qr_code,
    save_qr_code_svg,
    save_qr_code_pdf,
    generate_qr_poster,
    GENERATED_DIR,
    UPLOADS_DIR
)
from dynamic_qr import (
    create_dynamic_qr_entry,
    handle_redirect,
    check_dynamic_link_status
)
from analytics import (
    get_dashboard_metrics,
    get_full_analytics_payload
)
from batch_generator import process_batch_csv, generate_sample_csv_content
from qr_customizer import (
    validate_scannability,
    COLOR_PRESETS,
    calculate_contrast_ratio
)
from qr_intelligence import detect_content_type, recommend_qr_settings
from qr_quality import calculate_qr_quality_score
from qr_security import check_payload_security, sanitize_for_display
from validators import (
    validate_url,
    validate_hex_color,
    sanitize_filename,
    check_url_safety,
    format_wifi_payload,
    format_vcard_payload,
    format_upi_payload,
    format_whatsapp_payload,
    format_sms_payload,
    format_email_payload,
    format_maps_payload,
    format_calendar_event
)

# Initialize Flask application
app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
app.secret_key = os.environ.get("SECRET_KEY", "smart-qr-pro-deepmind-student-key-2026")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB max payload

# Ensure directories exist and initialize database on startup
os.makedirs(GENERATED_DIR, exist_ok=True)
os.makedirs(UPLOADS_DIR, exist_ok=True)
init_db()

# Ensure default demo preview QR exists locally without relying on external services
_default_demo_path = os.path.join(GENERATED_DIR, "demo_lavender_qr_32a166fb.png")
if not os.path.exists(_default_demo_path):
    try:
        _demo_img, _ = generate_qr_image(
            content="https://www.python.org",
            foreground_color="#5B4B8A",
            background_color="#FAF7FD",
            size=8,
            border=4,
            error_correction="M",
            module_style="rounded"
        )
        _demo_img.save(_default_demo_path, format="PNG")
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Context Processors & Template Helpers
# ---------------------------------------------------------------------------

@app.context_processor
def inject_global_data():
    """Provides lightweight global template metadata without per-request DB queries."""
    return {
        "current_year": datetime.now().year,
    }


# ---------------------------------------------------------------------------
# Main Page Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """Home / Landing page showcasing project features and quick links."""
    summary_metrics = get_qr_summary_metrics()
    return render_template("index.html", summary_metrics=summary_metrics)


@app.route("/dashboard")
def dashboard():
    """Main management dashboard with metrics, quick actions, and recent activities."""
    metrics = get_dashboard_metrics()
    recent_qrs = get_qr_records(sort_by="created_at", sort_order="DESC")[:6]
    recent_scans = get_scan_history(limit=5)
    dynamic_links = get_all_dynamic_links()[:5]
    return render_template(
        "dashboard.html",
        metrics=metrics,
        recent_qrs=recent_qrs,
        recent_scans=recent_scans,
        dynamic_links=dynamic_links
    )


@app.route("/generator")
def generator():
    """Interactive QR Code Generator studio."""
    prefill_type = request.args.get("type", "url")
    duplicate_id = request.args.get("duplicate")
    prefill_record = None
    if duplicate_id and duplicate_id.isdigit():
        prefill_record = get_qr_record_by_id(int(duplicate_id))

    return render_template(
        "generator.html",
        prefill_type=prefill_type,
        prefill_record=prefill_record
    )


@app.route("/scanner")
def scanner():
    """Image upload scanner and live camera scanner interface."""
    recent_scans = get_scan_history(limit=10)
    return render_template("scanner.html", recent_scans=recent_scans)


@app.route("/history")
def history():
    """Saved QR codes inventory with search, filtering, and export."""
    search = request.args.get("search")
    category = request.args.get("category")
    qr_type = request.args.get("type")
    favorites_only = request.args.get("favorites") == "1"

    records = get_qr_records(
        search=search,
        category=category,
        qr_type=qr_type,
        is_favorite=True if favorites_only else None
    )
    summary_metrics = get_qr_summary_metrics()
    return render_template(
        "history.html",
        records=records,
        current_search=search or "",
        current_category=category or "All",
        current_type=qr_type or "All",
        favorites_only=favorites_only,
        summary_metrics=summary_metrics
    )


@app.route("/dynamic")
def dynamic_management():
    """Dynamic QR codes management, destination editing, and status toggles."""
    links = get_all_dynamic_links()
    host_base = request.host_url.rstrip("/")
    return render_template("dynamic_qr.html", links=links, host_base=host_base)


@app.route("/analytics")
def analytics_view():
    """Visual analytics dashboard with Chart.js graphs and breakdown tables."""
    quick_metrics = get_dashboard_metrics()
    return render_template("analytics.html", quick_metrics=quick_metrics)


@app.route("/batch")
def batch_generator_view():
    """Batch QR code generator via CSV upload."""
    return render_template("batch_generator.html")


@app.route("/settings")
def settings_view():
    """Application preferences and system database management."""
    categories = get_categories()
    metrics = get_dashboard_metrics()
    return render_template("settings.html", categories=categories, metrics=metrics)


@app.route("/help")
def help_view():
    """Interactive user guide, technical explanation of QR codes, and viva FAQ."""
    return render_template("help.html")


# ---------------------------------------------------------------------------
# Dynamic QR Redirection Route (/r/<short_code>)
# ---------------------------------------------------------------------------

@app.route("/r/<short_code>")
def dynamic_redirect(short_code):
    """
    Handles dynamic QR code redirections.
    Logs visit analytics and redirects safely or displays status notice.
    """
    client_ip = request.headers.get("X-Forwarded-For", request.remote_addr or "127.0.0.1").split(",")[0].strip()
    user_agent = request.headers.get("User-Agent", "Unknown")
    referrer = request.headers.get("Referer", "Direct Scan")

    result = handle_redirect(
        short_code=short_code,
        ip_address=client_ip,
        user_agent=user_agent,
        referrer=referrer
    )

    if result["status"] == "valid":
        target = result["target_url"]
        # Double check safety before 302 redirect
        if not target.startswith(("http://", "https://")):
            target = "https://" + target
        return redirect(target, code=302)

    # If disabled, expired, or not found, render notice template
    return render_template(
        "redirect_notice.html",
        status=result["status"],
        message=result["message"],
        link=result.get("link")
    ), 404 if result["status"] == "not_found" else 410


# ---------------------------------------------------------------------------
# REST API Endpoints for Frontend AJAX
# ---------------------------------------------------------------------------

@app.route("/api/generate", methods=["POST"])
def api_generate_qr():
    """
    API endpoint for generating, saving, and previewing QR codes.
    Supports all 12 content types, color styling, and center logo embedding.
    """
    try:
        # Form-data or JSON
        data = request.form.to_dict() if request.form else (request.get_json() or {})

        name = data.get("name", "").strip() or "Untitled QR"
        category = data.get("category", "General").strip()
        qr_type = data.get("qr_type", "url").strip()
        fg_color = validate_hex_color(data.get("fg_color", "#000000"), "#000000")
        bg_color = validate_hex_color(data.get("bg_color", "#FFFFFF"), "#FFFFFF")
        size = int(data.get("size", 10))
        error_correction = data.get("error_correction", "M").upper()
        is_dynamic = data.get("is_dynamic") in ("1", "true", True, "on")
        module_style = data.get("module_style", "square").strip().lower()
        gradient_mode = data.get("gradient_mode", "solid").strip().lower()
        fg_color_end = data.get("fg_color_end", "").strip() or None
        if fg_color_end:
            fg_color_end = validate_hex_color(fg_color_end, "#D46A88")
        frame_style = data.get("frame_style", "none").strip().lower()
        frame_text = data.get("frame_text", "SCAN ME").strip() or "SCAN ME"

        # Handle center logo file upload if present
        logo_path = None
        if "logo_file" in request.files:
            file = request.files["logo_file"]
            if file and file.filename:
                logo_ext = os.path.splitext(file.filename)[1].lower()
                if logo_ext in (".png", ".jpg", ".jpeg", ".webp"):
                    logo_name = f"logo_{uuid.uuid4().hex[:8]}{logo_ext}"
                    logo_path = os.path.join(UPLOADS_DIR, logo_name)
                    file.save(logo_path)

        # Build raw content payload based on QR content type
        dynamic_short_code = None
        if is_dynamic:
            target_destination = data.get("url", "").strip() or data.get("raw_content", "").strip()
            if not target_destination:
                return jsonify({"success": False, "error": "Destination URL is required for dynamic QR codes."}), 400

            valid, validated_url = validate_url(target_destination)
            if not valid:
                return jsonify({"success": False, "error": validated_url}), 400

            expiry = data.get("expires_at", "").strip() or None
            dyn_ok, dyn_msg, dynamic_short_code = create_dynamic_qr_entry(
                title=name,
                target_url=validated_url,
                expires_at=expiry
            )
            if not dyn_ok:
                return jsonify({"success": False, "error": dyn_msg}), 400

            # The QR code will encode the application redirect link
            host_base = request.host_url.rstrip("/")
            raw_content = f"{host_base}/r/{dynamic_short_code}"

        else:
            # Static QR Code content resolution
            if qr_type == "url":
                raw_url = data.get("url", "").strip()
                sec_url = check_payload_security(raw_url)
                if not sec_url["is_allowed"]:
                    return jsonify({"success": False, "error": sec_url["warnings"][0]}), 400
                valid, validated = validate_url(raw_url)
                if not valid:
                    return jsonify({"success": False, "error": validated}), 400
                raw_content = validated

            elif qr_type == "text":
                raw_content = data.get("text", "").strip()

            elif qr_type == "wifi":
                ssid = data.get("wifi_ssid", "").strip()
                password = data.get("wifi_password", "").strip()
                encryption = data.get("wifi_encryption", "WPA").strip()
                hidden = data.get("wifi_hidden") in ("1", "true", True, "on")
                if not ssid:
                    return jsonify({"success": False, "error": "Wi-Fi Network Name (SSID) is required."}), 400
                raw_content = format_wifi_payload(ssid, password, encryption, hidden)

            elif qr_type == "vcard":
                vcard_dict = {
                    "first_name": data.get("vcard_first_name", ""),
                    "last_name": data.get("vcard_last_name", ""),
                    "phone": data.get("vcard_phone", ""),
                    "email": data.get("vcard_email", ""),
                    "org": data.get("vcard_org", ""),
                    "title": data.get("vcard_title", ""),
                    "url": data.get("vcard_url", ""),
                    "note": data.get("vcard_note", ""),
                    "address": data.get("vcard_address", "")
                }
                if not (vcard_dict["first_name"] or vcard_dict["last_name"] or vcard_dict["org"]):
                    return jsonify({"success": False, "error": "Contact name or organization is required."}), 400
                raw_content = format_vcard_payload(vcard_dict)

            elif qr_type == "upi":
                vpa = data.get("upi_vpa", "").strip()
                payee = data.get("upi_payee", "").strip()
                amount_str = data.get("upi_amount", "").strip()
                note = data.get("upi_note", "").strip()
                if not vpa or not payee:
                    return jsonify({"success": False, "error": "UPI VPA (e.g. user@bank) and Payee Name are required."}), 400
                amount = float(amount_str) if amount_str else None
                raw_content = format_upi_payload(vpa, payee, amount, note)

            elif qr_type == "whatsapp":
                phone = data.get("wa_phone", "").strip()
                msg = data.get("wa_msg", "").strip()
                if not phone:
                    return jsonify({"success": False, "error": "WhatsApp phone number is required."}), 400
                raw_content = format_whatsapp_payload(phone, msg)

            elif qr_type == "email":
                email = data.get("email_address", "").strip()
                subject = data.get("email_subject", "").strip()
                body = data.get("email_body", "").strip()
                if not email:
                    return jsonify({"success": False, "error": "Recipient email address is required."}), 400
                raw_content = format_email_payload(email, subject, body)

            elif qr_type == "phone":
                phone = data.get("phone_number", "").strip()
                if not phone:
                    return jsonify({"success": False, "error": "Phone number is required."}), 400
                raw_content = f"tel:{phone}"

            elif qr_type == "sms":
                phone = data.get("sms_phone", "").strip()
                msg = data.get("sms_message", "").strip()
                if not phone:
                    return jsonify({"success": False, "error": "Phone number is required."}), 400
                raw_content = format_sms_payload(phone, msg)

            elif qr_type == "maps":
                query = data.get("maps_query", "").strip()
                if not query:
                    return jsonify({"success": False, "error": "Maps search address or coordinates are required."}), 400
                raw_content = format_maps_payload(query)

            elif qr_type == "calendar":
                title = data.get("cal_title", "").strip()
                start_dt = data.get("cal_start", "").strip()
                end_dt = data.get("cal_end", "").strip()
                loc = data.get("cal_location", "").strip()
                desc = data.get("cal_description", "").strip()
                if not title or not start_dt:
                    return jsonify({"success": False, "error": "Event title and start date/time are required."}), 400
                raw_content = format_calendar_event(title, start_dt, end_dt, loc, desc)

            elif qr_type == "social":
                platform = data.get("social_platform", "github")
                username = data.get("social_username", "").strip()
                if not username:
                    return jsonify({"success": False, "error": "Username or profile handle is required."}), 400
                social_map = {
                    "github": f"https://github.com/{username}",
                    "twitter": f"https://twitter.com/{username}",
                    "instagram": f"https://instagram.com/{username}",
                    "linkedin": f"https://linkedin.com/in/{username}",
                    "youtube": f"https://youtube.com/@{username}"
                }
                raw_content = social_map.get(platform, f"https://github.com/{username}")

            else:
                raw_content = data.get("raw_content", "").strip()

        if not raw_content:
            return jsonify({"success": False, "error": "Content cannot be empty."}), 400

        # Security check: Reject unsafe schemes (e.g. javascript:)
        sec_check = check_payload_security(raw_content)
        if not sec_check["is_allowed"]:
            return jsonify({
                "success": False,
                "error": sec_check["warnings"][0] if sec_check["warnings"] else "Dangerous protocol scheme rejected."
            }), 400

        # Duplicate detection check
        dup = find_duplicate_qr(raw_content)
        is_duplicate = bool(dup)

        # Generate and save primary PNG QR code image
        rel_path, abs_path, ec_used = save_qr_code(
            content=raw_content,
            filename_prefix=name,
            foreground_color=fg_color,
            background_color=bg_color,
            size=size,
            border=4,
            error_correction=error_correction,
            logo_path=logo_path,
            module_style=module_style,
            gradient_mode=gradient_mode,
            fg_color_end=fg_color_end,
            frame_style=frame_style,
            frame_text=frame_text
        )

        # Save to SQLite database
        record_id = insert_qr_record({
            "name": name,
            "category": category,
            "qr_type": qr_type,
            "raw_content": raw_content,
            "qr_image_path": rel_path,
            "foreground_color": fg_color,
            "background_color": bg_color,
            "size": size,
            "error_correction": ec_used,
            "has_logo": bool(logo_path),
            "is_dynamic": is_dynamic,
            "dynamic_code": dynamic_short_code,
            "is_favorite": False
        })

        # Evaluate contrast & camera scannability
        scannability = validate_scannability(
            fg_color=fg_color,
            bg_color=bg_color,
            error_correction=ec_used,
            has_logo=bool(logo_path),
            border=4
        )

        # Evaluate 0-100 Quality Score
        quality = calculate_qr_quality_score(
            content=raw_content,
            fg_color=fg_color,
            bg_color=bg_color,
            size=size,
            border=4,
            error_correction=ec_used,
            has_logo=bool(logo_path)
        )

        # Intelligent content type detection
        intelligence = detect_content_type(raw_content)

        # Encode inline data URI so stateless serverless hosts (e.g. Vercel) render reliably
        qr_data_uri = None
        try:
            with open(abs_path, "rb") as _img_f:
                qr_data_uri = "data:image/png;base64," + base64.b64encode(_img_f.read()).decode("ascii")
        except Exception:
            pass

        return jsonify({
            "success": True,
            "record_id": record_id,
            "name": name,
            "qr_image_url": f"/{rel_path}",
            "qr_data_uri": qr_data_uri,
            "svg_url": f"/api/export/{record_id}/svg",
            "pdf_url": f"/api/export/{record_id}/pdf",
            "poster_url": f"/api/export/{record_id}/poster",
            "raw_content": raw_content,
            "is_dynamic": is_dynamic,
            "dynamic_code": dynamic_short_code,
            "error_correction": ec_used,
            "scannability": scannability,
            "quality": quality,
            "security": sec_check,
            "intelligence": intelligence,
            "is_duplicate": is_duplicate,
            "duplicate_info": dup
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/preview", methods=["POST"])
def api_preview_qr():
    """Renders an instant in-memory PNG preview without mutating SQLite history."""
    try:
        data = request.get_json() or {}
        content = (data.get("content") or "https://www.python.org").strip()
        sec = check_payload_security(content)
        if not sec["is_allowed"]:
            return jsonify({"success": False, "error": "Unsafe payload blocked."}), 400

        fg = validate_hex_color(data.get("fg_color", "#5B4B8A"), "#5B4B8A")
        bg = validate_hex_color(data.get("bg_color", "#FAF7FD"), "#FAF7FD")
        fg_end = data.get("fg_color_end")
        fg_end = validate_hex_color(fg_end, "#D46A88") if fg_end else None
        size = max(4, min(int(data.get("size", 8)), 16))
        ec = data.get("error_correction", "M").upper()
        module_style = data.get("module_style", "square")
        gradient_mode = data.get("gradient_mode", "solid")
        frame_style = data.get("frame_style", "none")
        frame_text = data.get("frame_text", "SCAN ME")

        img, _ = generate_qr_image(
            content=content,
            foreground_color=fg,
            background_color=bg,
            size=size,
            border=4,
            error_correction=ec,
            module_style=module_style,
            gradient_mode=gradient_mode,
            fg_color_end=fg_end,
            frame_style=frame_style,
            frame_text=frame_text
        )
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        return send_file(buf, mimetype="image/png")
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@app.route("/health")
def health_check():
    """Lightweight health check endpoint for cloud hosting platforms."""
    return jsonify({"status": "ok", "service": "Smart QR Pro"})


@app.route("/api/evaluate_scannability", methods=["POST"])
def api_evaluate_scannability():
    """Validates contrast ratio, quality score, and intelligence recommendations."""
    data = request.get_json() or {}
    fg = data.get("fg_color", "#5B4B8A")
    bg = data.get("bg_color", "#FAF7FD")
    ec = data.get("error_correction", "M")
    has_logo = bool(data.get("has_logo", False))
    border = int(data.get("border", 4))
    content = data.get("content", "https://example.com")

    scannability = validate_scannability(fg, bg, ec, has_logo, border)
    quality = calculate_qr_quality_score(content, fg, bg, 10, border, ec, has_logo)
    intelligence = detect_content_type(content)
    recommendations = recommend_qr_settings(content, has_logo, ec)

    return jsonify({
        **scannability,
        "quality": quality,
        "intelligence": intelligence,
        "recommendations": recommendations
    })


@app.route("/api/export/<int:record_id>/<file_format>")
def api_export_record(record_id, file_format):
    """Exports a saved QR record on-demand in requested format: PNG, SVG, PDF, or Poster."""
    fmt = file_format.lower()
    if fmt not in ("png", "svg", "pdf", "poster"):
        return jsonify({"success": False, "error": "Supported export formats: png, svg, pdf, poster"}), 400

    record = get_qr_record_by_id(record_id)
    if not record:
        return jsonify({"success": False, "error": "QR record not found."}), 404

    content = record["raw_content"]
    name = record["name"]
    fg = record["foreground_color"]
    bg = record["background_color"]
    size = record["size"]
    ec = record["error_correction"]

    if fmt == "png":
        abs_path = os.path.join(GENERATED_DIR, os.path.basename(record["qr_image_path"]))
        if not os.path.exists(abs_path):
            _, abs_path, _ = save_qr_code(content, name, fg, bg, size, 4, ec)
        return send_file(abs_path, as_attachment=True, download_name=f"{sanitize_filename(name)}.png", mimetype="image/png")

    elif fmt == "svg":
        _, abs_path = save_qr_code_svg(content, name, fg, bg, size, 4, ec)
        return send_file(abs_path, as_attachment=True, download_name=f"{sanitize_filename(name)}.svg", mimetype="image/svg+xml")

    elif fmt == "pdf":
        _, abs_path = save_qr_code_pdf(content, name, fg, bg, size, 4, ec)
        return send_file(abs_path, as_attachment=True, download_name=f"{sanitize_filename(name)}.pdf", mimetype="application/pdf")

    elif fmt == "poster":
        abs_path = os.path.join(GENERATED_DIR, os.path.basename(record["qr_image_path"]))
        if not os.path.exists(abs_path):
            _, abs_path, _ = save_qr_code(content, name, fg, bg, size, 4, ec)
        poster_abs = generate_qr_poster(abs_path, title=name.upper(), subtitle="Scan with your phone")
        return send_file(poster_abs, as_attachment=True, download_name=f"{sanitize_filename(name)}_poster.png", mimetype="image/png")


@app.route("/api/scan_image", methods=["POST"])
def api_scan_image():
    """
    Decodes an uploaded QR code image using OpenCV QRCodeDetector.
    Saves the scan event into SQLite scan history.
    """
    if "image" not in request.files:
        return jsonify({"success": False, "error": "No image file uploaded."}), 400

    file = request.files["image"]
    if not file or not file.filename:
        return jsonify({"success": False, "error": "Empty filename."}), 400

    # Save to uploads folder
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
        return jsonify({"success": False, "error": "Unsupported image format. Please upload PNG, JPG, or WEBP."}), 400

    temp_path = os.path.join(UPLOADS_DIR, f"scan_{uuid.uuid4().hex[:8]}{ext}")
    file.save(temp_path)

    try:
        # Lazy import keeps cold-start fast for non-scan pages
        from qr_scanner import detect_and_decode_qr
        # Run OpenCV QR decoder
        result = detect_and_decode_qr(temp_path)

        if result["success"]:
            # Insert into scan history database
            is_safe = 0 if result["safety"]["is_suspicious"] else 1
            insert_scan_history(
                qr_content=result["content"],
                content_type=result["content_type"],
                source="image_upload",
                is_safe=is_safe,
                notes=f"Uploaded image: {file.filename}"
            )
            result["history_saved"] = True
        return jsonify(result)

    finally:
        # Cleanup uploaded temporary image
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception:
                pass


@app.route("/api/log_scan", methods=["POST"])
def api_log_scan():
    """Logs live webcam camera scans into the database with security analysis."""
    data = request.get_json() or {}
    content = data.get("content", "").strip()
    if not content:
        return jsonify({"success": False, "error": "Missing QR content."}), 400

    from qr_scanner import identify_content_type
    content_type, details = identify_content_type(content)
    sec_analysis = check_payload_security(content)

    is_safe = 0 if (sec_analysis["is_dangerous"] or sec_analysis["is_suspicious"]) else 1
    safety = {
        "is_suspicious": bool(sec_analysis["is_dangerous"] or sec_analysis["is_suspicious"]),
        "risk_level": "Danger" if sec_analysis["is_dangerous"] else ("Warning" if sec_analysis["is_suspicious"] else "Safe"),
        "warnings": sec_analysis.get("warnings", []),
        "recommendations": sec_analysis.get("recommendations", [])
    }

    scan_id = insert_scan_history(
        qr_content=content,
        content_type=content_type,
        source="webcam",
        is_safe=is_safe,
        notes="Live Camera Scan"
    )

    return jsonify({
        "success": True,
        "scan_id": scan_id,
        "content_type": content_type,
        "details": details,
        "safety": safety
    })


@app.route("/api/toggle_favorite/<int:record_id>", methods=["POST"])
def api_toggle_favorite(record_id):
    """Toggles favorite status for a saved QR record."""
    success = toggle_favorite(record_id)
    return jsonify({"success": success})


@app.route("/api/delete_qr/<int:record_id>", methods=["POST", "DELETE"])
def api_delete_qr(record_id):
    """Deletes a QR code record and cleans up its file on disk."""
    image_rel_path = delete_qr_record(record_id)
    if image_rel_path:
        # Attempt to delete file if within generated_qr directory
        abs_p = os.path.join(GENERATED_DIR, os.path.basename(image_rel_path))
        if os.path.exists(abs_p):
            try:
                os.remove(abs_p)
            except Exception:
                pass
        return jsonify({"success": True})
    return jsonify({"success": False, "error": "Record not found."}), 404


@app.route("/api/update_dynamic", methods=["POST"])
def api_update_dynamic():
    """Updates target destination URL, active state, or title of dynamic QR."""
    data = request.get_json() or {}
    short_code = data.get("short_code")
    target_url = data.get("target_url")
    is_active = data.get("is_active")
    expires_at = data.get("expires_at")
    title = data.get("title")

    if not short_code:
        return jsonify({"success": False, "error": "Missing short code."}), 400

    if target_url:
        valid, val_url = validate_url(target_url)
        if not valid:
            return jsonify({"success": False, "error": val_url}), 400
        target_url = val_url

    updated = update_dynamic_link(
        short_code=short_code,
        target_url=target_url,
        is_active=is_active,
        expires_at=expires_at,
        title=title
    )
    return jsonify({"success": updated})


@app.route("/api/batch_upload", methods=["POST"])
def api_batch_upload():
    """Accepts CSV file upload and triggers batch processing."""
    if "csv_file" not in request.files:
        return jsonify({"success": False, "error": "No CSV file uploaded."}), 400

    file = request.files["csv_file"]
    if not file or not file.filename:
        return jsonify({"success": False, "error": "Empty filename."}), 400

    temp_csv = os.path.join(UPLOADS_DIR, f"batch_{uuid.uuid4().hex[:8]}.csv")
    file.save(temp_csv)

    try:
        summary = process_batch_csv(temp_csv)
        return jsonify(summary)
    finally:
        if os.path.exists(temp_csv):
            try:
                os.remove(temp_csv)
            except Exception:
                pass


@app.route("/api/categories", methods=["GET", "POST"])
def api_categories():
    """Retrieves or adds categories."""
    if request.method == "POST":
        data = request.get_json() or {}
        name = data.get("name", "").strip()
        color = data.get("color", "#4F46E5").strip()
        if not name:
            return jsonify({"success": False, "error": "Category name cannot be empty."}), 400
        ok = add_category(name, color)
        return jsonify({"success": ok, "name": name, "color": color})
    return jsonify(get_categories())


@app.route("/api/analytics_data")
def api_analytics_data():
    """Returns analytics datasets formatted for Chart.js graphs."""
    payload = get_full_analytics_payload()
    return jsonify(payload)


@app.route("/api/clear_scans", methods=["POST"])
def api_clear_scans():
    """Clears scan history."""
    clear_scan_history()
    return jsonify({"success": True})


# ---------------------------------------------------------------------------
# File Downloads & Exports
# ---------------------------------------------------------------------------

@app.route("/download/sample_csv")
def download_sample_csv():
    """Returns sample CSV template for batch QR generator."""
    content = generate_sample_csv_content()
    return Response(
        content,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=smart_qr_batch_template.csv"}
    )


@app.route("/export/qr_records_csv")
def export_qr_csv():
    """Exports all QR code records as CSV."""
    csv_data = export_qr_records_to_csv()
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=smart_qr_inventory.csv"}
    )


@app.route("/export/dynamic_analytics_csv")
def export_analytics_csv():
    """Exports dynamic link click logs as CSV."""
    csv_data = export_dynamic_analytics_to_csv()
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=dynamic_qr_analytics.csv"}
    )


@app.route("/generated_qr/<filename>")
def serve_generated_qr(filename):
    """Safely serves generated QR images, posters, and ZIP files with browser caching."""
    clean_name = os.path.basename(filename)
    return send_from_directory(GENERATED_DIR, clean_name, max_age=3600)


# ---------------------------------------------------------------------------
# Error Handlers
# ---------------------------------------------------------------------------

@app.errorhandler(404)
def not_found_error(e):
    return render_template("redirect_notice.html", status="not_found", message="The requested page or QR link was not found."), 404


@app.errorhandler(500)
def internal_error(e):
    return render_template("redirect_notice.html", status="error", message="An internal server error occurred."), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    print("\n=======================================================")
    print(f"  Smart QR Pro - Web Server Starting on http://localhost:{port}")
    print("  Dynamic Redirection Engine & Real-Time Scanner Active")
    print("=======================================================\n")
    app.run(host="0.0.0.0", port=port, debug=debug_mode, threaded=True)
