# Campusly

**Your Campus. Your Community.**

Campusly brings student housing, a campus marketplace, events, internships and private messaging into one Django application.

## Origin and credits

Campusly is built on **CampusHub** by [Ritesh Vishwakarma](https://github.com/RiteshhVishwakarma). [docs/CHANGELOG.md](docs/CHANGELOG.md) records what was inherited and what is new.

The original repository has no license file; its README said "This project is for educational use." Get the author's permission before publishing, redistributing or using it commercially, unless you are the author.

## Features

- Accounts: register, log in with username or email, change and reset password
- Listings: roommate, flat/PG, event, internship, buy and sell, each with 1 to 5 photos
- Marketplace item types, room type, amenities, availability and event dates
- Search and filters (keyword, location, category, price), sorting, 15 per page
- Saved listings, listing status (active, sold, rented, closed), 30 day expiry
- One-to-one messages about a listing, in-app notifications
- Student profiles with privacy settings
- Reports, moderator overview at `/overview/`, Django admin actions
- Light and dark themes, responsive layout

## Install

Needs Python 3.12 or newer.

```bash
python -m venv env
source env/bin/activate        # Windows: env\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data     # optional sample data
python manage.py runserver
```

On Windows you can double-click `run_campusly.bat`.

Development needs no `.env`: it uses SQLite, stores uploads in `media/` and prints email to the console.

Sample logins after `seed_data`: `seed_user_1` to `seed_user_30`, password `seedpass123`. Never seed a public site.

Staff account: `python manage.py createsuperuser`.

## Database

SQLite in development, PostgreSQL in production through `DATABASE_URL`. To upgrade an existing CampusHub database, back it up and run `python manage.py migrate`. Existing users and posts are kept.

## Environment variables

See [.env.example](.env.example) and [DEPLOYMENT.md](DEPLOYMENT.md).

## Architecture

```
campusly/     settings (base, development, production), URLs
core/         landing page, dashboard, overview, rate limiter
accounts/     registration, login, profiles, passwords
posts/        listings, photos, saves, reports, expiry
inbox/        conversations, messages, notifications
templates/    pages; reusable pieces in templates/components/
static/       css/campusly.css (design tokens), js, fonts, brand artwork
```

Server-rendered Django templates, plain CSS and a little JavaScript. There is no public API.

## Commands

| Command | Purpose |
|---|---|
| `python manage.py test` | Run tests |
| `python manage.py seed_data [--clear]` | Add or remove sample data |
| `python manage.py expire_posts [--dry-run]` | Expire listings older than 30 days (run daily) |
| `python manage.py create_missing_profiles` | Repair users without a profile |

## Testing

`python manage.py test` covers accounts, listings, permissions, uploads, search, saves, notifications, messaging, moderation and seeding. Results and gaps are in [docs/AUDIT.md](docs/AUDIT.md).

## Assets

Logo and illustrations in `static/img/brand/` are original artwork made for Campusly. Fonts are Plus Jakarta Sans and Playfair Display (SIL OFL, licenses in `static/fonts/`). Sample photo sources are in `media/posts/CREDITS.md`, which does not list every file there.
