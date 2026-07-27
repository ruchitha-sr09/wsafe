# WSafe

WSafe is an original women safety web platform built with Flask, HTML, CSS, JavaScript, and MySQL. It focuses on emergency response readiness with secure authentication, emergency contacts, an SOS workflow, and nearby safety service discovery.

## Features

- User registration and login
- Secure password hashing with Werkzeug
- Responsive dashboard
- SOS emergency alert workflow with browser geolocation
- Emergency contacts management
- Emergency alert history
- Nearby police station and hospital suggestions
- MySQL-backed storage

## Project Structure

- app.py: Flask application and routes
- templates/: HTML pages for authentication, dashboard, contacts, and alerts
- static/css/: responsive styling
- static/js/: browser geolocation and SOS logic
- schema.sql: MySQL database schema
- requirements.txt: Python dependencies

## Installation

1. Create and activate a Python virtual environment.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create a MySQL database and import the schema:
   ```bash
   mysql -u root -p < schema.sql
   ```
4. Set environment variables if you are not using the defaults:
   ```bash
   set DB_HOST=127.0.0.1
   set DB_USER=root
   set DB_PASSWORD=your_password
   set DB_NAME=wsafe_db
   ```
5. Run the app:
   ```bash
   python app.py
   ```
6. Open http://127.0.0.1:5000 in your browser.

## Usage

- Register a new account.
- Log in to view the dashboard.
- Add one or more emergency contacts.
- Press the SOS button to log an emergency alert with your current location.
- Review recent alerts and nearby safety services from the dashboard.

## Notes

The nearby service view uses the public Overpass API when available and falls back to mock emergency service suggestions if the request fails.
