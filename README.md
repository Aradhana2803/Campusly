# Campusly 🎓

### Your Campus. Your Community.

🚀 **Live Demo:** [Visit Campusly](https://campusly-ku6a.onrender.com)

Campusly is a student-focused platform designed to simplify campus life by bringing student housing, roommate discovery, marketplace listings, events, internships, and community interactions together in one place.

Whether students are looking for accommodation, selling pre-owned items, discovering opportunities, or connecting with other students, Campusly provides a centralized space to make campus life easier and more connected.

---

## ✨ Features

### 👤 Student Accounts & Profiles
- Secure user registration and login.
- Login using username or email.
- Password change and reset functionality.
- Customizable student profiles with profile pictures, bio, college, interests, and location.
- Profile visibility and messaging privacy controls.

### 🏠 Housing & Roommate Discovery
- Create and explore roommate-finding listings.
- Discover flats and PG accommodations.
- Add property descriptions, location, pricing, availability, and images.
- View room details and available amenities.
- Search and filter housing listings.

### 🛍️ Student Marketplace
- Buy and sell items within the student community.
- Categories include electronics, books, furniture, clothing, stationery, sports, and accessories.
- Create listings with descriptions, prices, and images.
- Update listing status when an item is sold or unavailable.

### 🎉 Events & Campus Activities
- Discover campus events, workshops, cultural activities, and sports events.
- Publish events with descriptions, dates, locations, and images.
- Explore activities happening within the student community.

### 💼 Internships & Opportunities
- Share and discover internship opportunities.
- Explore listings across different fields.
- View opportunity descriptions, locations, and relevant details.

### 💬 Messaging & Notifications
- Private one-to-one student conversations.
- Start conversations directly from listings.
- Inbox with conversation history.
- In-app notifications.
- Unread message tracking.

### 🔖 Listing Management & Moderation
- Create, edit, delete, and manage personal listings.
- Save interesting listings for later.
- Report inappropriate listings.
- Listing statuses such as Active, Sold, Rented, and Closed.
- Automatic listing expiry through management commands.
- Moderator tools and Django administration panel.

### 🎨 User Experience
- Responsive interface for different screen sizes.
- Light and dark themes.
- Reusable UI components.
- Custom branding, typography, and illustrations.

---

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, Django |
| Frontend | HTML, CSS, JavaScript |
| Templating | Django Templates |
| Development Database | SQLite |
| Production Database | PostgreSQL |
| Media Storage | Cloudinary |
| Static Files | WhiteNoise |
| Production Server | Gunicorn |
| Deployment | Render |

---

## 📁 Project Structure

```text
campusly/
│
├── accounts/                 # Authentication and student profiles
│
├── core/                     # Landing page and dashboard
│
├── posts/                    # Housing, marketplace, events and internships
│
├── inbox/                    # Messaging and notifications
│
├── campusly/                 # Main Django project configuration
│   ├── settings/
│   │   ├── base.py
│   │   ├── development.py
│   │   └── production.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
│
├── templates/                # HTML templates
├── static/                   # CSS, JavaScript, fonts and assets
├── media/                    # Development media uploads
│
├── docs/                     # Project documentation
├── manage.py
├── requirements.txt
├── build.sh
├── render.yaml
├── .env.example
└── README.md
```

---

## 🚀 Getting Started

Follow these steps to run Campusly on your local machine.

### Prerequisites

Make sure you have the following installed:

- Python 3.12 or newer
- pip
- Git (optional)

### 1. Download the Repository

```bash
git clone https://github.com/Aradhana2803/Campusly.git
cd Campusly
```

Alternatively, download the repository as a ZIP file and extract it.

Make sure you are inside the project directory containing `manage.py` and `requirements.txt`.

### 2. Create a Virtual Environment

```bash
python3 -m venv venv
```

### 3. Activate the Virtual Environment

**macOS / Linux**

```bash
source venv/bin/activate
```

**Windows**

```bash
venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Apply Database Migrations

```bash
python manage.py migrate
```

### 6. Load Sample Data (Optional)

```bash
python manage.py seed_data
```

Sample login credentials:

```text
Username: seed_user_1
Password: seedpass123
```

These credentials are intended for local development and testing only.

### 7. Start the Development Server

```bash
python manage.py runserver
```

Open your browser and visit:

**http://127.0.0.1:8000/**

---

## ⚙️ Environment Configuration

Campusly uses environment variables to manage application settings and external services.

An `.env.example` file is provided as a reference.

For local development, create a `.env` file and configure the required values.

| Variable | Description |
|---|---|
| `DJANGO_ENV` | Django environment |
| `SECRET_KEY` | Django secret key |
| `DEBUG` | Debug mode configuration |
| `DATABASE_URL` | Database connection URL |
| `ALLOWED_HOSTS` | Allowed application hosts |
| `CSRF_TRUSTED_ORIGINS` | Trusted CSRF origins |
| `CLOUDINARY_CLOUD_NAME` | Cloudinary cloud name |
| `CLOUDINARY_API_KEY` | Cloudinary API key |
| `CLOUDINARY_API_SECRET` | Cloudinary API secret |
| `EMAIL_HOST` | SMTP email server |

**Important:** Never commit your actual `.env` file, secret keys, passwords, or API credentials to GitHub.

---

## 🧑‍💻 Useful Django Commands

| Command | Description |
|---|---|
| `python manage.py runserver` | Start the development server |
| `python manage.py migrate` | Apply database migrations |
| `python manage.py makemigrations` | Create migration files |
| `python manage.py createsuperuser` | Create an admin account |
| `python manage.py test` | Run application tests |
| `python manage.py seed_data` | Load sample data |
| `python manage.py seed_data --clear` | Clear sample data |
| `python manage.py expire_posts` | Expire old listings |
| `python manage.py expire_posts --dry-run` | Preview listing expiry |
| `python manage.py create_missing_profiles` | Create missing user profiles |

---

## 🌐 Deployment

Campusly is configured for deployment using **Render**.

The repository includes a `render.yaml` Blueprint configuration.

### Deployment Steps

1. Push the project to a GitHub repository.
2. Create an account on [Render](https://render.com/).
3. Select **New → Blueprint**.
4. Connect your GitHub repository.
5. Configure the required environment variables.
6. Provide Cloudinary credentials for media storage.
7. Apply the Blueprint and wait for deployment to complete.
8. Open the generated application URL.

### Production Configuration

- **Application Server:** Gunicorn
- **Database:** PostgreSQL
- **Media Storage:** Cloudinary
- **Static Files:** WhiteNoise
- **Hosting:** Render

For additional deployment instructions, refer to `DEPLOYMENT.md`.

---

## 🧪 Testing

Run the Django test suite:

```bash
python manage.py test
```

Tests cover different application components, including accounts, listings, permissions, uploads, search, saved listings, notifications, messaging, and moderation.

---

## 🔮 Future Enhancements

- Intelligent roommate matching.
- Real-time messaging and notifications.
- Advanced search and personalized recommendations.
- Location-based accommodation discovery.
- Email and push notification integration.
- Improved scalability and performance.

---

<p align="center">
  <strong>Campusly 🎓</strong>
  <br>
  Your Campus. Your Community.
  <br><br>
  Made to make student life simpler and more connected.
</p>
