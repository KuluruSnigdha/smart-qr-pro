# Smart QR Pro
### Complete Python-Based Smart QR Generator and Scanner Web Application
**College Engineering Project • Full-Stack Python, Pillow, OpenCV & SQLite**

---

## 1. Project Overview

**Smart QR Pro** is a complete, fully functional, production-ready web application designed for generating, scanning, customizing, managing, and storing QR (Quick Response) codes.

Built specifically as a college engineering project, the entire core logic is written in clean, modular, properly organized Python code that is easy to understand and explain to faculty. The application combines an asynchronous Flask backend with computer vision decoding powered by OpenCV, SQLite database persistence, advanced graphic styling and logo embedding with `qrcode` and `Pillow`, batch CSV processing, quality scoring, security heuristics, multi-format exports (PNG, SVG, PDF, ZIP), and an elegant, user-centric lavender and light-pink web interface.

### Key Highlights
- **100% Python Core:** QR code generation, OpenCV computer vision image decoding, customization algorithms, contrast calculations, and SQLite database operations are executed in pure Python.
- **Sophisticated Lavender & Light-Pink UI:** Designed with a curated palette of soft lavender, pastel pink, off-white, and dark purple typography for optimal readability and a polished SaaS aesthetic without unnecessary layout churn.
- **Clean 4-Section Navigation:** Streamlined into four intuitive sections: **Home**, **Generate QR**, **Scan QR**, and **QR History**.
- **11+ Supported Content Types:** Full payload support for Website URLs, Plain Text, Wi-Fi networks, digital vCard 3.0 contacts, UPI Indian payments, WhatsApp messages, SMS, Email, Phone calls, Google Maps, and Social links.
- **Smart QR Quality Score (0–100):** Real 4-pillar quality assessment engine evaluating color contrast, image resolution, module density, and logo obstruction, complete with actionable recommendations.
- **Integrated QR Security Checker:** Validates URLs and QR payloads for suspicious patterns, blocks dangerous execution schemes (e.g., `javascript:`, `data:`, `vbscript:`), flags URL shorteners, direct IP addresses, and executables, and escapes payloads to prevent XSS. Never auto-opens scanned links.
- **Smart QR Content Detector:** Automatically classifies payload format, verifies syntax, and recommends optimal error-correction and color parameters.
- **Multi-Stage Computer Vision Scanner:** 8-stage image preprocessing pipeline in OpenCV (Grayscale, CLAHE adaptive contrast, Otsu binarization, module inversion, unsharp masking, adaptive Gaussian thresholding, and 90°/180°/270° orientation passes) to decode low-contrast, noisy, rotated, or blurry QR images.
- **Multi-Format Exports (PNG, SVG, PDF, ZIP):** Export QR codes as high-resolution raster PNG, crisp vector SVG (via `SvgPathImage`), print-ready 300 DPI PDF, or packaged ZIP archives.
- **Advanced Batch Processing with Error Reporting:** Upload CSV files to generate hundreds of QR codes simultaneously, track empty rows and duplicates, download a dedicated CSV error report, and bundle successful codes into a ZIP file.
- **Enhanced History & Safe Regeneration:** Real-time duplicate payload detection, one-click safe regeneration ("Remix" back into the studio), direct SVG/PDF downloads, and full CSV export.
- **Factual SQLite Database Analytics:** Live summary metrics strip showing total generated codes, top content type percentage, 24-hour generation activity, and scan logs based strictly on real SQLite records.
- **Optional Dynamic QR Codes:** Trackable redirects via internal `/r/<short_code>` endpoints with unguessable identifiers, visit counting, and destination updating.
- **100% Automated Test Coverage:** **59 automated tests** passing via `pytest`.

---

## 2. Technologies Used

| Technology | Layer / Module | Purpose |
|---|---|---|
| **Python 3** | Core Application Logic | Modular, maintainable Python backend algorithms (3.10+ compatible, tested on 3.14) |
| **Flask** | Web Application Server | REST API endpoints, page routing, dynamic redirection, and template rendering |
| **Pillow (PIL)** | Image Processing & PDF | Raster rendering, color fills, safe logo badge overlays, posters, and 300 DPI PDF generation |
| **qrcode** | QR Specification Engine | Matrix version determination, Reed-Solomon error correction, and SVG path rendering |
| **OpenCV (`cv2`)** | Computer Vision Decoding | 8-pass image enhancement, CLAHE, Otsu thresholding, unsharp masking, and QR pattern recognition |
| **SQLite 3 (`sqlite3`)** | Persistent Relational Database | ACID transactional storage with foreign keys and parameterized queries |
| **HTML5 & CSS3** | Presentation Layer | Responsive lavender & light-pink design with CSS custom properties |
| **Vanilla JavaScript** | Frontend Interactivity | Asynchronous fetch calls, live preview, quality display, camera stream processing |
| **pytest** | Automated Quality Assurance | Full unit and integration test suite (**59 passing tests**) |

---

## 3. Project Directory Structure

```text
proSmartQR/
├── app.py                      # Main Flask application, routing controllers, and REST APIs
├── qr_generator.py             # QR generation, Pillow styling, SVG vector, and PDF exports
├── qr_customizer.py            # Color presets, WCAG contrast math, scannability & logo engine
├── qr_scanner.py               # 8-stage OpenCV image decoding and content classification
├── qr_quality.py               # Smart QR Quality Score engine (0-100 scoring & recommendations)
├── qr_security.py              # QR Security Checker (scheme blocking, shorteners, XSS prevention)
├── qr_intelligence.py          # Content type detection, payload validator & recommendations
├── database.py                 # SQLite schema creation, CRUD operations, duplicate check, metrics
├── dynamic_qr.py               # Dynamic short-link generation, redirect handling, and visit logs
├── validators.py               # Payload formatters (Wi-Fi, vCard, UPI) and input validation
├── batch_generator.py          # CSV processor, duplicate tracking, error reports, and ZIP packaging
├── python_demo.py              # Standalone terminal demonstration script for faculty review
├── requirements.txt            # Python dependency manifest
├── README.md                   # Complete technical documentation & project guide
├── smart_qr.db                 # Persistent SQLite database file
├── .gitignore                  # Git ignore rules for caches, uploads, and temporary artifacts
│
├── templates/                  # Jinja2 HTML Templates (Preserved Lavender/Pink Theme)
│   ├── base.html               # Master layout with top navigation bar & global toasts
│   ├── index.html              # Home landing page with metrics strip, action cards & live preview
│   ├── generator.html          # Studio with 11 types, presets, quality badge, SVG/PDF, dynamic & batch
│   ├── scanner.html            # OpenCV image upload decoder and real-time live camera scanner
│   ├── history.html            # SQLite inventory with analytics strip, search, SVG/PDF, and Remix
│   ├── dashboard.html          # Extended analytics and graphical overview
│   ├── dynamic_qr.html         # Dynamic link management and destination editor
│   ├── batch_generator.html    # Dedicated batch CSV workspace
│   ├── analytics.html          # Detailed scan logs and performance charts
│   ├── help.html               # Technical documentation and user guide
│   ├── settings.html           # System configuration and data management
│   └── redirect_notice.html    # Dynamic redirection landing and safety notice
│
├── static/
│   ├── css/
│   │   └── style.css           # Curated lavender & light-pink stylesheet
│   └── js/
│       └── script.js           # Toast notifications, modal handlers, and mobile navigation
│
├── generated_qr/               # Directory for generated QR images (PNG, SVG, PDF, posters, ZIPs)
├── uploads/                    # Temporary staging directory for uploaded scan images and logos
│
└── tests/                      # Automated Pytest Test Suite (59 Passing Tests)
    ├── test_advanced_features.py # Tests quality scoring, security, intelligence, SVG/PDF & metrics
    ├── test_generator.py       # Tests generation, presets, sizes, and poster generation
    ├── test_customizer.py      # Tests WCAG luminance, contrast ratio, and logo elevation
    ├── test_scanner.py         # Tests OpenCV image decoding, Wi-Fi payloads, and UPI
    ├── test_database.py        # Tests SQLite insert, query, delete, and persistence
    ├── test_batch_generator.py # Tests CSV parsing, validation, error report, and ZIP bundling
    ├── test_validators.py      # Tests payload formatters and security heuristics
    ├── test_dynamic_qr.py      # Tests dynamic redirect codes and visit counters
    └── test_app.py             # Integration tests for Flask routes, exports, and security blockers
```

---

## 4. Python Modules & Their Responsibilities

1. **`app.py`**: The central controller coordinating HTTP routes, REST API endpoints (`/api/generate`, `/api/scan_image`, `/api/log_scan`, `/api/export/<id>/<fmt>`, `/api/batch_upload`), error handling, and template context injection.
2. **`qr_quality.py`**: Calculates an objective quality score from 0 to 100 based on 4 essential pillars:
   - *Contrast Ratio:* WCAG luminance ratio between foreground and background.
   - *Resolution & Sizing:* Image pixel dimensions relative to data density.
   - *QR Matrix Complexity:* Payload length vs. QR version.
   - *Logo Obstruction:* Percentage of data matrix occluded by center badges.
   Provides categorical ratings (*Excellent*, *Good*, *Needs Improvement*, *Poor*) and specific tips for improvement.
3. **`qr_security.py`**: Inspects QR payloads prior to generation and after scanning:
   - Blocks dangerous schemes (`javascript:`, `vbscript:`, `data:`, `file:`, `blob:`).
   - Detects URL shorteners (e.g., bit.ly, tinyurl.com) where destinations are obscured.
   - Flags direct IP addresses (e.g., `http://192.168.1.1`) and executable extensions (`.exe`, `.apk`, `.bat`).
   - Sanitizes text using HTML entity escaping to prevent stored XSS attacks.
4. **`qr_intelligence.py`**: Identifies whether a payload is a URL, text, Wi-Fi network, vCard, UPI payment, WhatsApp, email, phone, SMS, Google Maps, or calendar event, validates formatting, and recommends optimal error-correction levels.
5. **`qr_generator.py`**: Generates high-resolution PNGs via Pillow, crisp vector SVGs via `qrcode.image.svg.SvgPathImage`, and print-ready PDFs at 300 DPI.
6. **`qr_scanner.py`**: Powers the computer vision scanner via OpenCV (`cv2.QRCodeDetector`) with multi-stage preprocessing fallbacks for rotated, blurry, or low-contrast images.
7. **`batch_generator.py`**: Processes bulk CSV files, validates rows, identifies empty entries and duplicates, builds a downloadable CSV error report (`batch_errors_*.csv`), and bundles successful codes into a ZIP file.
8. **`database.py`**: Manages the SQLite database (`smart_qr.db`) using safe parameterized queries. Handles duplicate detection and computes real-time summary metrics.
9. **`dynamic_qr.py`**: Generates random, unguessable identifiers for dynamic QR codes, routes redirects through `/r/<short_code>`, and logs visit analytics.

---

## 5. Installation Instructions for Windows

### Prerequisites
- Windows 10 or Windows 11
- Python 3.10 or newer (tested on Python 3.14) installed and added to your system `PATH`

### Step-by-Step Setup

1. **Open PowerShell:**
   Press `Win + R`, type `powershell`, and press Enter.

2. **Navigate to the Project Folder:**
   ```powershell
   cd E:\Project\proSmartQR
   ```

3. **(Optional) Create and Activate a Virtual Environment:**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

4. **Install Required Python Dependencies:**
   ```powershell
   python -m pip install -r requirements.txt
   ```

---

## 6. How to Run the Application & Tests

### A. Start the Flask Web Application
Run the following command in PowerShell:
```powershell
python app.py
```

The application server will start immediately:
- **Local Access:** [http://127.0.0.1:5000](http://127.0.0.1:5000)
- **Local Network / Mobile Wi-Fi Access:** `http://10.22.163.188:5000`

### B. Run the Standalone Python Demonstration (For Faculty / Viva)
To demonstrate the core Python functionality in the terminal without opening a browser:
```powershell
python python_demo.py
```
This script executes:
1. SQLite database initialization and schema setup.
2. QR code generation using `qrcode` and `Pillow`.
3. Color customization using the Lavender and Light-Pink presets with WCAG contrast math.
4. Saving the QR image to the `generated_qr/` directory.
5. Decoding the saved QR image using OpenCV (`cv2.QRCodeDetector`) and validating payload match.
6. Saving, querying, and retrieving QR metadata using SQLite.
7. Generating a printable high-resolution presentation poster.

### C. Execute Automated Pytest Test Suite
To run all **59 automated tests**:
```powershell
python -m pytest
```
For verbose per-test output:
```powershell
python -m pytest -v
```

---

## 7. How to Use the Website

### 1. Home Page (`/`)
- Review the overview and headline: *"Create. Customize. Scan."*
- View the **Factual SQLite Database Metrics Strip** (Total Generated, Top Format %, 24h Activity, Scans Logged).
- Click **"Launch QR Generator"** to open the creation studio.
- Click **"Launch QR Scanner"** to open the decoding interface.
- Use the **Interactive Live Preview** widget to type a sample URL, test color presets, and see immediate visual feedback.

### 2. Generate QR Page (`/generator`)
1. **Select Content Type:** Choose from the 11 pill tabs (Website URL, Plain Text, Wi-Fi, vCard, UPI Payment, WhatsApp, Email, Phone, SMS, Google Maps, or Social Media).
2. **Enter Details:** Fill in the input fields. If you choose **Website URL**, an optional checkbox allows you to **Create as Dynamic QR (Trackable Redirect)**.
3. **Set QR Label & Category:** Give your QR code a name and select a category.
4. **Customize Colors:**
   - Click one of the predefined presets: **Lavender & White**, **Light Pink & White**, **Purple & White**, or **Classic Black**.
   - Or pick custom foreground/background colors using the color pickers.
   - Observe the live **WCAG Contrast & Scannability Box**.
5. **Adjust Sizing & Error Correction:** Use the slider to set module size and select error-correction level (L, M, Q, H).
6. **(Optional) Embed Center Logo:** Select a PNG or JPG logo file. Error correction will automatically elevate to High (30%) to ensure reliability.
7. **Generate:** Click **"Generate QR Code"**.
8. **Review Quality & Duplicate Status:**
   - Inspect the **Smart Quality Score** (e.g. `96/100 • Excellent`) and improvement recommendations.
   - Observe if an identical payload already exists in history.
9. **Export in Desired Format:**
   - **Download High-Res PNG**
   - **Vector SVG** (scalable path representation)
   - **Print PDF** (standard document format at 300 DPI)
   - **Poster Card** (styled presentation card with scannable QR)
   - **Copy Content** to clipboard.

### 3. Batch Generation via CSV
1. In the Generator page, click **"Batch Generator (CSV)"**.
2. Click **"Download Sample CSV"** to inspect the required format (`name`, `content`, `category`, `qr_type`, `fg_color`, `bg_color`).
3. Upload your CSV and click **"Process & Generate Batch"**.
4. The system validates rows, generates valid QR codes, and detects empty fields or duplicate rows.
5. If errors occur, click **"Download CSV Error Report"** (`batch_errors_*.csv`) to view line-by-line failure reasons and recommendations.
6. Click **"Download All as ZIP"** to download all generated QR codes packaged with a `batch_summary.csv` manifest.

### 4. Scan QR Page (`/scanner`)
- **Upload Image Scanner:** Drag and drop or browse for a QR image (PNG, JPG, WEBP). Click **"Scan with Python"** to trigger OpenCV decoding on the backend. The decoded text, identified content type, and link safety status are displayed.
- **Live Camera Scanner:** Click **"Start Live Camera"**, allow browser camera access, and point your camera at any QR code. The scanner reads the code in real time and logs the scan to SQLite.
- **Security Analysis:** The scanner flags suspicious parameters, URL shorteners, direct IP addresses, and executables.
- **Copy & Safe Link:** Decoded text can be copied to clipboard in one click. Scanned URLs are **never automatically opened**; a dedicated "Open Destination URL" button is provided for user confirmation.

### 5. QR Code History Page (`/history`)
- Browse all previously generated QR codes stored in the SQLite database.
- View the **Analytics Summary Strip** at the top of the page.
- Use the **search bar** to find codes by name or encoded content.
- Use the **type filter** to view specific formats (e.g., only Wi-Fi or UPI).
- Click any thumbnail for a **full-size preview modal**.
- Download individual records in **PNG**, **SVG**, or **PDF**.
- Click the **"Remix"** button to safely reload any previous QR code into the generator studio for editing.
- Click **"Export History (CSV)"** to download the complete database inventory.
- Click the trash icon to **delete a record** with permanent file cleanup upon confirmation.

---

## 8. College Project Evaluation Guide (Viva Q&A)

### Q1: How does Python generate the QR code matrix and vector exports?
> **Answer:** The `qrcode` library encodes the input string into bytes, selects an optimal version (1 to 40) based on character count, applies Reed-Solomon error correction polynomials to add redundant parity bytes, and generates a binary matrix of dark and light modules according to ISO/IEC 18004. For PNG images, `Pillow` maps this matrix onto a pixel canvas using chosen RGB colors. For SVG export, `qrcode.image.svg.SvgPathImage` computes geometric path commands (`<path d="..." />`) to produce pure resolution-independent vector graphics without requiring external raster conversion tools.

### Q2: How does OpenCV decode the QR code from an image?
> **Answer:** OpenCV's `cv2.QRCodeDetector` uses computer vision algorithms to locate the three square finder patterns in the corners of the QR code. It calculates the perspective transformation to un-warp rotated or tilted images, samples the modules, extracts the bitstream, and performs Reed-Solomon error correction to reconstruct the original payload.

### Q3: What is the purpose of the 8-stage image preprocessing in `qr_scanner.py`?
> **Answer:** When direct decoding fails due to poor lighting, low resolution, or rotation, our Python engine attempts 8 sequential fallback enhancements:
> 1. Grayscale conversion (`cv2.COLOR_BGR2GRAY`)
> 2. CLAHE (Contrast Limited Adaptive Histogram Equalization)
> 3. Otsu automatic binarization
> 4. Inverted thresholding (for light-on-dark codes)
> 5. Unsharp masking / kernel sharpening
> 6. Adaptive Gaussian thresholding
> 7. 90° and 270° orthogonal rotations
> 8. 180° inversion rotation.

### Q4: How is the Smart QR Quality Score calculated?
> **Answer:** In `qr_quality.py`, the score (0 to 100) is calculated across 4 weighted pillars:
> 1. *Color Contrast (35 pts):* Evaluates WCAG relative luminance ratio between foreground and background. If contrast falls below 2.5:1, scannability is considered compromised and the score is capped at 45.
> 2. *Module Resolution (25 pts):* Measures pixel sizing per module to prevent pixelation blur under optical focus.
> 3. *Data Density & Complexity (20 pts):* Evaluates payload size relative to QR version and error-correction level.
> 4. *Logo Obstruction (20 pts):* Assesses the percentage of central matrix occluded by logos to ensure Reed-Solomon recovery margins remain intact.

### Q5: How does the QR Security Checker prevent malicious exploits?
> **Answer:** In `qr_security.py`, we implement multiple defensive layers:
> - *Blocked Schemes:* Rejects URI schemes that execute code directly on client devices, such as `javascript:`, `vbscript:`, `data:`, and `file:`.
> - *Shortener Detection:* Warns when domains conceal true destinations (e.g., bit.ly, tinyurl.com).
> - *Direct IP Detection:* Flags raw IPv4/IPv6 URLs commonly used in phishing campaigns.
> - *XSS Prevention:* Sanitizes all displayed content via `html.escape()` so injected HTML/script tags render as inert text.
> - *No Auto-Opening:* Decoded URLs are never opened automatically in the user's browser without explicit confirmation.

### Q6: How does Dynamic QR Code redirection work?
> **Answer:** In `dynamic_qr.py`, the QR code encodes an internal Flask endpoint (e.g., `http://domain.com/r/6lVyO8`). When scanned, the Flask server looks up the short code in the `dynamic_links` SQLite table, logs visit metadata (timestamp, user agent), and issues an HTTP 302 redirect to the destination URL. The destination can be edited at any time in SQLite without having to reprint or regenerate the physical QR code.

### Q7: How is database persistence handled?
> **Answer:** We use Python's built-in `sqlite3` module with an ACID-compliant SQLite database file (`smart_qr.db`). All queries use parameterized SQL placeholders (`?`) to prevent SQL injection vulnerabilities. Foreign key constraints ensure data consistency between QR records, categories, and scan logs.

---

## 9. License & Credits

- Developed for College Computer Science Capstone Project.
- Built with Python 3, Flask, Pillow, OpenCV, SQLite, and vanilla CSS.
- Open source for educational and demonstration purposes.
