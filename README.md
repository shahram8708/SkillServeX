# SkillServeX

SkillServeX is a Flask-based web platform that combines social networking, real-time communication, and service engagement features. It provides user registration and authentication, profiles, following and social interactions, real-time chat, groups, notifications, subscriptions, service expert requests, and an administrative dashboard.

---

## Overview

SkillServeX is built as a full-featured web application with:

* User accounts with email verification and OTP support
* Profile management with uploads
* Posts and social engagement features
* Followers / Following system
* Private chat and group chat with real-time updates
* Notifications system
* Requests and workflow for service experts
* Subscription plans and billing flows
* Admin management panel
* SEO pages such as Terms, Privacy, FAQ, Sitemap, Robots
* Email support for verification, password reset, and notifications

The application is implemented using Flask, SQLAlchemy, Flask-Login, Flask-Mail, Flask-SocketIO, and supporting extensions.

---

## Key Features

* User authentication, login, registration, and password reset
* Email verification and OTP validation
* User profiles and settings management
* Follow / Unfollow users
* Create and manage posts
* Real-time chat using WebSockets
* Group creation and group chat
* Notifications with unread tracking
* Service expert profile and request system
* Admin dashboard for user and subscription management
* Subscription flow with multiple plans
* Image and file upload handling
* SEO friendly routes including sitemap and robots
* Error handling pages

---

## Tech Stack

* **Backend:** Flask
* **Database:** SQLAlchemy (supports PostgreSQL and SQLite as configured)
* **Authentication:** Flask-Login, Bcrypt
* **Real-Time:** Flask-SocketIO, Eventlet
* **Email:** Flask-Mail
* **Migrations:** Flask-Migrate
* **Utilities / Other:** geopy, twilio (as included in dependencies)
* **Frontend:** Jinja2 templates, Bootstrap-based UI, static assets

All dependencies are listed in `requirements.txt`.

---

## Project Structure

```
SkillServeX/
│
├── app.py                  # Main application
├── requirements.txt
├── templates/              # Jinja2 HTML templates
├── static/                 # Static assets (images, CSS, JS, media, robots, etc.)
├── uploads/                # User upload handling (configured in app)
└── app.txt                 # Database reference information
```

The templates folder includes authentication pages, dashboard views, chat pages, notifications, groups, subscriptions, admin pages, legal pages, and more.

---

## Installation

1. Clone or extract the project.
2. Ensure Python is installed.
3. Install dependencies:

```
pip install -r requirements.txt
```

4. Configure a database.

   * The project includes configuration for PostgreSQL and SQLite.
   * Default database connection setup is present inside `app.py` and `app.txt`.

5. (Optional) Apply migrations if required:

```
flask db upgrade
```

---

## Configuration

SkillServeX includes configuration for:

* Database (SQLAlchemy)
* Secret key
* Sessions
* Email (SMTP Gmail configuration is present in code)
* Upload folders and size limits
* SocketIO event handling

Mail and database configuration values are defined directly in the application file.

Uploads are stored in:

```
static/uploads
```

---

## Running the Application

Run the application using Python:

```
python app.py
```

The application runs with `Flask-SocketIO` using Eventlet and listens on port `5000` by default.

---

## Usage

Once running, you can:

* Register a new account
* Verify your account
* Login and manage your profile
* Follow users, create posts, and interact socially
* Chat with users in real-time
* Join and manage groups
* Manage requests and subscriptions
* Access admin dashboard (admin routes available in code)
* View notifications
* Use password reset and OTP features

---

## Environment Notes

* Supports PostgreSQL and SQLite connections.
* SMTP is configured for Gmail.
* Upload limit is set to 16 MB.
* Multiple subscription images and assets are included in `/static`.

---

## Admin and Management

Administrative routes exist for:

* Login
* Subscription oversight
* Approvals and moderation
* Dashboard access

---

## Static and SEO

Includes:

* `robots.txt`
* `sitemap.xml`
* Terms & Conditions
* Privacy Policy
* About and FAQ pages

---

## Troubleshooting

* Ensure dependencies are fully installed.
* Confirm database connection exists and is accessible.
* Email configuration must be valid to enable OTP and password reset.
* Real-time chat requires SocketIO and Eventlet which are included.
* File uploads require the configured upload directory to exist.

---

## Credits

Developed as a complete web platform under the name **SkillServeX** with all templates, logic, and assets included in this project.

---

This repository is ready to run after dependencies and database setup are completed.
