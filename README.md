# 🔬 MicroCalc — Microscope Actual-Size Calculator

**CSC442 Biology/Microscopy Lab Tool**

A Flask web app that calculates the **actual (real-world) size** of microscopic specimens from an image measurement and the microscope magnification level.

---

## Formula

```
Actual Size = Image Size ÷ Magnification
```

Results are automatically presented in **µm** when the value is less than 1 mm, and in **scientific notation** for extremely small values.

---

## Features

- Input: image size (mm or cm), magnification, optional notes, optional microscope image upload
- Smart unit conversion (mm → µm, scientific notation fallback)
- SQLite history with per-record delete (also removes the uploaded file from disk)
- Feminine pink/purple frosted-glass UI with Google Fonts (Nunito + Pacifico)
- Flash messages for validation errors
- Deployment-ready with Gunicorn

---

## Project Structure

```
microcalc/
├── app.py               # Flask application + routes
├── requirements.txt     # Python dependencies
├── Procfile             # Gunicorn entry point
├── microscope.db        # SQLite database (auto-created)
├── uploads/             # Uploaded microscope images (auto-created)
└── templates/
    ├── base.html        # Shared layout, styles, nav
    ├── index.html       # Calculator page
    └── history.html     # History page
```

---

## Running Locally

```bash
# 1. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the development server
python app.py
# → Open http://127.0.0.1:5000
```

---

## Deploying to Render / Heroku

1. Push the project to a GitHub repo.
2. On Render: **New Web Service** → connect repo → runtime **Python** → build command `pip install -r requirements.txt` → start command `gunicorn app:app`.
3. Set the environment variable `SECRET_KEY` to a long random string.

> ⚠️ **Note on file uploads in production:** Heroku/Render ephemeral filesystems will lose uploaded images on restart. For persistent storage, mount a persistent disk (Render) or integrate an object-storage service (AWS S3, Cloudflare R2).

---

## Allowed Upload Types

`PNG`, `JPG/JPEG`, `GIF`, `BMP`, `TIFF` — max **16 MB**

---

## Database Schema

```sql
CREATE TABLE calculations (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    filename        TEXT,
    image_size      REAL    NOT NULL,
    image_size_unit TEXT    NOT NULL,   -- 'mm' or 'cm'
    magnification   REAL    NOT NULL,
    actual_size     REAL    NOT NULL,
    actual_size_unit TEXT   NOT NULL,   -- 'mm' or 'µm'
    notes           TEXT,
    timestamp       TEXT    NOT NULL    -- UTC, 'YYYY-MM-DD HH:MM:SS'
);
```
