Campusly

Your Campus. Your Community.

Campusly is a student-focused housing and campus community platform designed to bring essential student activities together in one place. From finding roommates and accommodation to discovering internships, campus events, and second-hand items, Campusly makes it easier for students to connect, share, and explore opportunities within their community.

Overview

Finding accommodation, connecting with fellow students, discovering opportunities, and staying updated with campus activities often requires using multiple platforms.

Campusly brings these experiences together in a single platform.

Students can create listings, explore opportunities, interact with other users, manage their profiles, and communicate through private messaging.

Features

1. Student Accounts & Profiles

User registration and secure login.

Login using username or email.

Password change and password reset functionality.

Customizable student profiles with profile photos, bio, college, interests, and location.

Profile visibility and messaging privacy controls.

2. Student Housing & Roommate Discovery

Create roommate-finding listings.

Explore flats and PG accommodation.

Add listing descriptions, location, pricing, availability, and photos.

Specify room details and amenities.

Search and filter listings to find suitable accommodation.

3. Campus Marketplace

Buy and sell items within the student community.

Supports categories such as electronics, books, furniture, clothing, stationery, sports, and accessories.

Add product descriptions, prices, and images.

Update listing status when an item is sold or no longer available.

4. Events & Campus Activities

Discover campus events, workshops, cultural activities, and sports events.

Publish event listings with relevant details and images.

Explore opportunities to participate in campus activities.

5. Internship & Opportunity Discovery

Share and explore internship listings.

Browse opportunities across different fields.

View descriptions, locations, and other listing details.

6. Private Messaging & Notifications

One-to-one conversations between students.

Start conversations in the context of a listing.

View inbox conversations and message history.

Receive in-app notifications.

Track unread messages.

7. Listing Management & Moderation

Create, edit, delete, and manage personal listings.

Save interesting listings for later.

Report inappropriate listings.

Listing statuses include Active, Sold, Rented, and Closed.

Automatic listing expiry can be managed through a scheduled management command.

Moderator overview and Django administration tools.

8. User Experience

Responsive interface for different screen sizes.

Light and dark themes.

Reusable interface components.

Custom branding, typography, and illustrations.

Technology Stack

Layer

Technologies

Backend

Python, Django

Frontend

HTML, CSS, JavaScript, Django Templates

Database

SQLite (development), PostgreSQL (production)

Image & Media Storage

Cloudinary

Static File Serving

WhiteNoise

Production Server

Gunicorn

Deployment

Render

Project Structure

campusly/
│
├── accounts/                 # Registration, login and student profiles
│   ├── models.py
│   ├── views.py
│   ├── forms.py
│   └── urls.py
│
├── core/                     # Landing page, dashboard and overview
│   ├── models.py
│   ├── views.py
│   └── urls.py
│
├── posts/                    # Housing, marketplace, events and internships
│   ├── models.py
│   ├── views.py
│   ├── forms.py
│   ├── queries.py
│   └── urls.py
│
├── inbox/                    # Private messaging and notifications
│   ├── models.py
│   ├── views.py
│   └── urls.py
│
├── campusly/                 # Django project configuration
│   ├── settings/
│   │   ├── base.py
│   │   ├── development.py
│   │   └── production.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
│
├── templates/                # Django HTML templates
├── static/                   # CSS, JavaScript, fonts and brand assets
├── media/                    # Development media uploads
│
├── docs/                     # Project documentation
├── manage.py
├── requirements.txt
├── build.sh
├── render.yaml
├── .env.example
└── README.md

Getting Started

Follow these instructions to run Campusly locally.

Prerequisites

Python 3.12 or newer

pip

Git (optional, for cloning the repository)

1. Download the project

Download the repository as a ZIP file and extract it, or clone it:

git clone https://github.com/Aradhana2803/Campusly.git
cd Campusly

Make sure your terminal is inside the directory containing manage.py and requirements.txt.

2. Create a virtual environment

python3 -m venv venv

3. Activate the environment

macOS / Linux

source venv/bin/activate

Windows

venv\Scripts\activate

4. Install dependencies

pip install -r requirements.txt

5. Apply database migrations

python manage.py migrate

6. (Optional) Load sample data

python manage.py seed_data

This creates sample users and listings for development and testing.

Sample login credentials:

Username: seed_user_1 (or another seeded user)

Password: seedpass123

Use these credentials only in a local development environment. Never load demo accounts into a public production deployment.

7. Start the development server

python manage.py runserver

Open the application:

http://127.0.0.1:8000/

To access the Django administration panel, first create an administrator:

python manage.py createsuperuser

Then visit:

http://127.0.0.1:8000/admin/

Environment Configuration

Campusly uses environment variables for production configuration.

The project includes an .env.example file. For local configuration, copy it to .env if needed and update the values.

Important variables include:

Variable

Purpose

DJANGO_ENV

Selects the Django environment

SECRET_KEY

Django secret key

DEBUG

Enables or disables debug mode

DATABASE_URL

Database connection URL

ALLOWED_HOSTS

Allowed application domains

CSRF_TRUSTED_ORIGINS

Trusted origins for CSRF protection

CLOUDINARY_CLOUD_NAME

Cloudinary account name

CLOUDINARY_API_KEY

Cloudinary API key

CLOUDINARY_API_SECRET

Cloudinary API secret

EMAIL_HOST

SMTP email server configuration

Do not commit your actual .env file or expose secret credentials in a public repository.

Development uses SQLite and console-based email by default. Production uses PostgreSQL and Cloudinary for uploaded media.

Useful Management Commands

Command

Description

python manage.py runserver

Start the local development server

python manage.py migrate

Apply database migrations

python manage.py makemigrations

Generate migration files

python manage.py createsuperuser

Create an administrator

python manage.py test

Run the test suite

python manage.py seed_data

Load sample data

python manage.py seed_data --clear

Clear sample data

python manage.py expire_posts

Expire listings older than 30 days

python manage.py expire_posts --dry-run

Preview listing expiry

python manage.py create_missing_profiles

Create missing user profiles

The listing expiry command should be scheduled to run daily in production.

Deployment

Campusly includes a Render Blueprint configuration through render.yaml.

Deployment steps

Push the project to a GitHub repository.

Create a Render account.

Select New → Blueprint.

Connect your GitHub repository.

Configure the required Cloudinary credentials when prompted.

Apply the Blueprint to create the application resources.

Once deployment completes, open the generated application URL.

The deployment configuration uses:

Gunicorn as the application server.

PostgreSQL for production database storage.

Cloudinary for uploaded profile and listing images.

WhiteNoise for static file serving.

For detailed deployment instructions and environment configuration, see DEPLOYMENT.md.

Testing

Run the Django test suite using:

python manage.py test

The tests cover application areas including accounts, listings, permissions, uploads, search, saved listings, notifications, messaging, moderation, and sample-data functionality.

Additional project notes are available in the docs/ directory.

Future Scope

Potential improvements for future versions include:

Advanced roommate matching and personalized recommendations.

Real-time messaging and notifications.

More granular search and filtering.

Location-based accommodation discovery.

Email and push notification integration.

Shared caching and improved rate limiting for larger deployments.
