import os
import sqlite3
import uuid
from datetime import datetime
from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, send_from_directory
)
from werkzeug.utils import secure_filename

# ─── Configuration ────────────────────────────────────────────────────────────
BASE_DIR       = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER  = os.path.join(BASE_DIR, "uploads")
DB_PATH        = os.path.join(BASE_DIR, "microscope.db")
ALLOWED_EXT    = {"png", "jpg", "jpeg", "gif", "bmp", "tiff", "tif"}
MAX_CONTENT_MB = 16

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "microcalc-csc442-secret-key")
app.config["UPLOAD_FOLDER"]      = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_MB * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ─── Database ─────────────────────────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS calculations (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                filename      TEXT,
                image_size    REAL    NOT NULL,
                image_size_unit TEXT  NOT NULL,
                magnification REAL    NOT NULL,
                actual_size   REAL    NOT NULL,
                actual_size_unit TEXT NOT NULL,
                notes         TEXT,
                timestamp     TEXT    NOT NULL
            )
        """)
        conn.commit()


init_db()


# ─── Helpers ──────────────────────────────────────────────────────────────────
def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT


def compute_actual_size(image_size: float, unit: str, magnification: float):
    """
    Returns (actual_size, unit_string).
    Input unit is 'mm' or 'cm'.  Result auto-selects mm or µm.
    """
    # Convert everything to mm first
    size_mm = image_size if unit == "mm" else image_size * 10.0
    actual_mm = size_mm / magnification

    if actual_mm >= 1.0:
        return actual_mm, "mm"
    else:
        actual_um = actual_mm * 1000.0
        return actual_um, "µm"


def format_value(value: float) -> str:
    """Format number: scientific notation for very small values."""
    if value == 0:
        return "0"
    if abs(value) < 0.001:
        return f"{value:.3e}"
    if abs(value) < 1:
        return f"{value:.4f}"
    return f"{value:.4f}".rstrip("0").rstrip(".")


# ─── Routes ───────────────────────────────────────────────────────────────────
@app.route("/", methods=["GET", "POST"])
def index():
    result      = None
    saved_id    = None
    upload_name = None

    if request.method == "POST":
        # ── Validate inputs ────────────────────────────────────────────────
        raw_size  = request.form.get("image_size", "").strip()
        unit      = request.form.get("image_size_unit", "mm")
        raw_mag   = request.form.get("magnification", "").strip()
        notes     = request.form.get("notes", "").strip()
        img_file  = request.files.get("microscope_image")

        errors = []

        try:
            image_size = float(raw_size)
            if image_size <= 0:
                raise ValueError
        except (ValueError, TypeError):
            errors.append("Image size must be a positive number.")

        try:
            magnification = float(raw_mag)
            if magnification <= 0:
                raise ValueError
        except (ValueError, TypeError):
            errors.append("Magnification must be a positive number.")

        if unit not in ("mm", "cm"):
            errors.append("Unit must be mm or cm.")

        # ── File upload ────────────────────────────────────────────────────
        filename = None
        if img_file and img_file.filename:
            if not allowed_file(img_file.filename):
                errors.append("Invalid file type. Allowed: PNG, JPG, GIF, BMP, TIFF.")
            else:
                ext      = img_file.filename.rsplit(".", 1)[1].lower()
                safe     = secure_filename(img_file.filename)
                filename = f"{uuid.uuid4().hex}_{safe}"
                # Save tentatively; will remove if validation fails
                save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
                img_file.save(save_path)

        if errors:
            # Remove uploaded file if validation failed elsewhere
            if filename:
                try:
                    os.remove(os.path.join(app.config["UPLOAD_FOLDER"], filename))
                except OSError:
                    pass
                filename = None
            for err in errors:
                flash(err, "error")
        else:
            # ── Calculate ──────────────────────────────────────────────────
            actual_size, actual_unit = compute_actual_size(image_size, unit, magnification)
            timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

            with get_db() as conn:
                cur = conn.execute(
                    """INSERT INTO calculations
                       (filename, image_size, image_size_unit, magnification,
                        actual_size, actual_size_unit, notes, timestamp)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (filename, image_size, unit, magnification,
                     actual_size, actual_unit, notes or None, timestamp)
                )
                conn.commit()
                saved_id = cur.lastrowid

            result = {
                "image_size":    image_size,
                "unit":          unit,
                "magnification": magnification,
                "actual_size":   actual_size,
                "actual_unit":   actual_unit,
                "formatted":     format_value(actual_size),
                "notes":         notes,
                "filename":      filename,
            }

    return render_template("index.html", result=result)


@app.route("/history")
def history():
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM calculations ORDER BY id DESC"
        ).fetchall()
    return render_template("history.html", rows=rows, format_value=format_value)


@app.route("/delete/<int:record_id>", methods=["POST"])
def delete_record(record_id):
    with get_db() as conn:
        row = conn.execute(
            "SELECT filename FROM calculations WHERE id = ?", (record_id,)
        ).fetchone()
        if row and row["filename"]:
            try:
                os.remove(os.path.join(app.config["UPLOAD_FOLDER"], row["filename"]))
            except OSError:
                pass
        conn.execute("DELETE FROM calculations WHERE id = ?", (record_id,))
        conn.commit()
    flash("Record deleted.", "info")
    return redirect(url_for("history"))


@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


# ─── Entry point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(debug=True)
