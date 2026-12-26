# Audit and verification

## Preserved
All original URLs and workflows: register, login, profile and edit, browse and search, create, edit, soft delete, my posts, report, admin, `seed_data`, `expire_posts`, `create_missing_profiles`. The original database upgrades in place.

## Found in the original

| Finding | Status |
|---|---|
| Open redirect after login and registration | Fixed |
| Logout by GET | Fixed |
| No rate limiting | Basic per-process limits added |
| Phone shown to every signed-in user | Owner can now hide it (default: shown) |
| Demo accounts with a public password seeded in production | Off by default |
| Hardcoded Cloudinary cloud name | Removed |
| Development `SECRET_KEY` in source | Left: used only in development |
| Seed titles and descriptions mismatched | Fixed |
| Tailwind and script CDNs at runtime | Removed |
| About page GitHub link spelled differently from the README | README spelling used |
| No license file | Open: ask the author |
| `media/` holds duplicate and uncredited images | Left in place; review before publishing |

## Not implemented
- AI natural language search (keyword and filter search only)
- Community posts, comments and likes
- Email verification, and email for listings, messages or moderation (in-app only)
- Embedded map (listings link to OpenStreetMap)
- Real-time messaging (refresh to see replies)
- Deleting photo files from storage when a photo or listing is removed

## Verification
- `check`: no issues. `check --deploy` with production variables: no issues
- `makemigrations --check`: no changes pending
- Upgrade of a seeded CampusHub database: migrations applied, 100 posts and 30 users kept
- `collectstatic` with manifest storage: succeeded
- Automated tests: 41 passed, 0 failed, 0 skipped
- Headless Chromium at 1366, 1024, 768 and 360 px, light and dark: no horizontal overflow or broken images

## Not tested
Cloudinary uploads, a real SMTP provider, PostgreSQL, an actual Render deploy, Safari and Firefox, physical devices, screen readers, the Windows batch file, load.
