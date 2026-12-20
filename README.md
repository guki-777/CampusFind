# CampusFind — College Lost & Found Platform

CampusFind is a full-stack college Lost & Found web application built with **Django**, **PostgreSQL**, **Bootstrap 5**, **Lucide Icons**, and **Django REST Framework**.

It helps students report lost or found belongings, discover potential matches automatically, verify ownership through privacy-safe claims, and manage campus-wide moderation through a custom admin dashboard.

---

## Key Features

- **Student Authentication & Privacy Protection**: Registration with College ID, department, semester, configurable college email domain validation (`ALLOWED_COLLEGE_EMAIL_DOMAINS`), PBKDF2 password hashing, email/username login, password reset, and public privacy masking (emails, phone numbers, and College IDs are never exposed on public listings).
- **Lost & Found Reporting**: Dedicated forms with date validation, campus location autocomplete, image uploads validated via Pillow, owner edit/delete permissions, and automatic smart-match notifications.
- **Search, Filtering & Browse Views**: Search by item name/description/location, filter by category, campus location, date range, and status, sort results, paginate, and toggle between Grid and List views.
- **Claim & Ownership Verification Workflow**: Students submit private ownership proof; only the report owner or an authorized administrator can approve or reject claims. Submitting a claim never automatically marks an item as returned. Handover contact details unlock strictly for the reporter and approved claimant.
- **In-App Notifications**: Real-time unread count badge, filterable notification inbox, and AJAX mark-as-read support.
- **User & Custom Admin Dashboards**: Student dashboard with statistics and recovery visualizations; Admin console for moderating reports, managing categories, reviewing flagged listings, managing users, and resolving support inquiries.
- **Read-Only REST API**: `/api/lost/`, `/api/found/`, `/api/categories/`, and `/api/stats/` powered by Django REST Framework.

---

## Project Structure

```text
campusfind/
├── config/             # Project settings, root URLs, rate limiter
├── accounts/           # Student registration, login, password reset, profile
├── items/              # Item categories, LostItem/FoundItem, validators, DRF API
├── claims/             # Claim verification & approval workflow
├── notifications/      # In-app alerts & automatic lost/found matching
├── dashboard/          # Landing page, user/admin dashboards, contact, seeding
├── templates/          # Responsive Bootstrap 5 SaaS templates
├── static/             # CSS, JS, and SVG brand assets
├── media/              # Uploaded item & proof images (local fallback)
├── manage.py
├── requirements.txt
└── .env.example
```

---

## PostgreSQL Database Setup

1. Install PostgreSQL and start the service.
2. Open `psql` as a superuser and create the database and user:

```sql
CREATE DATABASE campusfind_db;
CREATE USER campusfind_user WITH PASSWORD 'your_secure_password';
ALTER ROLE campusfind_user SET client_encoding TO 'utf8';
ALTER ROLE campusfind_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE campusfind_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE campusfind_db TO campusfind_user;
\c campusfind_db
GRANT ALL ON SCHEMA public TO campusfind_user;
```

---

## Installation & Running Locally

1. **Create and activate a virtual environment**:

```bash
cd campusfind
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate
```

2. **Install dependencies**:

```bash
pip install -r requirements.txt
```

3. **Configure environment variables**:

Copy `.env.example` to `.env` and fill in your `SECRET_KEY` and PostgreSQL credentials (`DB_ENGINE=postgresql`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, etc.).  
*(For quick local evaluation without a PostgreSQL server installed, you may set `DB_ENGINE=sqlite` in `.env`.)*

4. **Apply Django migrations**:

```bash
python manage.py migrate
```

*(Default item categories are automatically seeded via migration `items/0002_seed_categories.py`.)*

5. **Seed demonstration data (optional)**:

```bash
python manage.py seed_campusfind
```

Demo accounts created by `seed_campusfind`:
- **Student**: `aarav.sharma@campusfind.edu` / `StudentPass@2026`
- **Student**: `diya.nair@campusfind.edu` / `StudentPass@2026`
- **Admin**: `admin@campusfind.edu` / `CampusAdmin@2026`

6. **Run the development server**:

```bash
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser.

---

## Optional Cloudinary Setup

To store uploaded images in Cloudinary instead of local `media/`:
1. Set `USE_CLOUDINARY=True` in `.env`.
2. Provide `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET`.

---

## Running Tests

```bash
python manage.py test
```
