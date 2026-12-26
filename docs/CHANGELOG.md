# Changelog

## Campusly (from CampusHub)

### Inherited from CampusHub by Ritesh Vishwakarma
Registration and login, profiles, five post categories, photo galleries, search by keyword, category and location, pagination, phone masking, reports, 30 day expiry, seed data, Render deployment setup.

### New
- Autumn design system, dark theme, new templates for every page, original logo and artwork
- Dashboard, public profiles, privacy settings, interests and location
- Item types, room details, amenities, event dates, price filters, sorting, student search
- Saved listings, listing status, messaging, notifications
- Moderator overview and admin actions
- Password change and reset, welcome email

### Changed behaviour
- Logout requires POST
- The development static storage no longer requires `collectstatic`
- Listings that are sold, rented or closed are hidden from browsing unless requested
- Demo seeding is off by default on Render
- Settings package renamed from `campushub` to `campusly`

### Security fixes
- Open redirect through `?next=` on login and registration
- Rate limits on login, registration, password reset, messages and reports
- Image uploads limited to JPG, PNG, WEBP and GIF
- Removed a hardcoded Cloudinary cloud name
