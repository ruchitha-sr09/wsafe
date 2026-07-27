import os
from datetime import datetime
from typing import Optional

import mysql.connector
import requests
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from mysql.connector import Error
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key")

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "wsafe_db"),
    "autocommit": True,
}


def get_db_connection():
    """Create a fresh MySQL connection for each request."""
    return mysql.connector.connect(**DB_CONFIG)


def initialize_database():
    """Create the required tables if they do not exist."""
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                full_name VARCHAR(100) NOT NULL,
                email VARCHAR(100) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                phone VARCHAR(20),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS emergency_contacts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                name VARCHAR(100) NOT NULL,
                phone VARCHAR(20) NOT NULL,
                relationship VARCHAR(50),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS emergency_alerts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                message TEXT NOT NULL,
                latitude VARCHAR(30),
                longitude VARCHAR(30),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """
        )
        cursor.close()
        connection.close()
    except Error as exc:
        print(f"Database initialization skipped: {exc}")


initialize_database()


def get_current_user() -> Optional[dict]:
    user_id = session.get("user_id")
    if not user_id:
        return None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT id, full_name, email, phone, created_at FROM users WHERE id = %s", (user_id,))
        user = cursor.fetchone()
        cursor.close()
        connection.close()
        return user
    except Error:
        return None


def get_user_contacts(user_id: int):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    cursor.execute(
        "SELECT id, name, phone, relationship, created_at FROM emergency_contacts WHERE user_id = %s ORDER BY created_at DESC",
        (user_id,),
    )
    contacts = cursor.fetchall()
    cursor.close()
    connection.close()
    return contacts


def get_user_alerts(user_id: int):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    cursor.execute(
        "SELECT id, message, latitude, longitude, created_at FROM emergency_alerts WHERE user_id = %s ORDER BY created_at DESC LIMIT 8",
        (user_id,),
    )
    alerts = cursor.fetchall()
    cursor.close()
    connection.close()
    return alerts


def get_service_recommendations(lat: Optional[str], lng: Optional[str]):
    """Return nearby emergency services using an external API when available, else mock data."""
    if lat and lng:
        try:
            query = f"""
            [out:json];
            (
              node["amenity"="police"](around:3000,{lat},{lng});
              node["amenity"="hospital"](around:3000,{lat},{lng});
            );
            out body;
            """
            response = requests.get(
                "https://overpass-api.de/api/interpreter",
                params={"data": query},
                timeout=4,
            )
            if response.ok:
                elements = response.json().get("elements", [])
                services = []
                for entry in elements[:8]:
                    tags = entry.get("tags", {})
                    name = tags.get("name") or tags.get("amenity", "Service")
                    if name:
                        services.append({
                            "name": name,
                            "type": tags.get("amenity", "service"),
                            "address": tags.get("addr:street") or "Details shared by the public source",
                        })
                if services:
                    return services
        except Exception as exc:
            print(f"Service API call failed: {exc}")

    return [
        {"name": "Central SafePoint Station", "type": "police", "address": "Main Street, Sector 9"},
        {"name": "Harbor Medical Care", "type": "hospital", "address": "River Avenue, Block 4"},
        {"name": "Night Transit Shelter", "type": "safe-hub", "address": "North Gate Road"},
    ]


@app.route("/")
def home():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not full_name or not email or not password or password != confirm_password:
            return render_template("register.html", message="Please complete every field and use matching passwords.")

        try:
            connection = get_db_connection()
            cursor = connection.cursor()
            cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            if cursor.fetchone():
                cursor.close()
                connection.close()
                return render_template("register.html", message="An account with that email already exists.")

            password_hash = generate_password_hash(password)
            cursor.execute(
                "INSERT INTO users (full_name, email, phone, password_hash) VALUES (%s, %s, %s, %s)",
                (full_name, email, phone, password_hash),
            )
            connection.commit()
            cursor.close()
            connection.close()
            return redirect(url_for("login"))
        except Error as exc:
            return render_template("register.html", message=f"Registration failed: {exc}")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT id, full_name, password_hash FROM users WHERE email = %s", (email,))
            user = cursor.fetchone()
            cursor.close()
            connection.close()
            if user and check_password_hash(user["password_hash"], password):
                session["user_id"] = user["id"]
                session["user_name"] = user["full_name"]
                return redirect(url_for("dashboard"))
            return render_template("login.html", message="Invalid email or password.")
        except Error as exc:
            return render_template("login.html", message=f"Login failed: {exc}")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
def dashboard():
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))
    contacts = get_user_contacts(user["id"])
    alerts = get_user_alerts(user["id"])
    return render_template("dashboard.html", user=user, contacts=contacts, alerts=alerts)


@app.route("/contacts", methods=["GET", "POST"])
def contacts():
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))

    if request.method == "POST":
        action = request.form.get("action")
        if action == "delete":
            contact_id = request.form.get("contact_id")
            connection = get_db_connection()
            cursor = connection.cursor()
            cursor.execute("DELETE FROM emergency_contacts WHERE id = %s AND user_id = %s", (contact_id, user["id"]))
            connection.commit()
            cursor.close()
            connection.close()
            return redirect(url_for("contacts"))

        if action == "edit":
            contact_id = request.form.get("contact_id")
            name = request.form.get("name", "").strip()
            phone = request.form.get("phone", "").strip()
            relationship = request.form.get("relationship", "").strip()
            connection = get_db_connection()
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE emergency_contacts SET name = %s, phone = %s, relationship = %s WHERE id = %s AND user_id = %s",
                (name, phone, relationship, contact_id, user["id"]),
            )
            connection.commit()
            cursor.close()
            connection.close()
            return redirect(url_for("contacts"))

        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        relationship = request.form.get("relationship", "").strip()
        if not name or not phone:
            return render_template("contacts.html", user=user, contacts=get_user_contacts(user["id"]), message="A contact needs a name and phone number.")

        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO emergency_contacts (user_id, name, phone, relationship) VALUES (%s, %s, %s, %s)",
            (user["id"], name, phone, relationship),
        )
        connection.commit()
        cursor.close()
        connection.close()
        return redirect(url_for("contacts"))

    return render_template("contacts.html", user=user, contacts=get_user_contacts(user["id"]))


@app.route("/alerts")
def alerts():
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))
    return render_template("alerts.html", user=user, alerts=get_user_alerts(user["id"]))


@app.route("/api/services")
def api_services():
    lat = request.args.get("lat", "")
    lng = request.args.get("lng", "")
    return jsonify(get_service_recommendations(lat, lng))


@app.route("/api/sos", methods=["POST"])
def api_sos():
    user = get_current_user()
    if not user:
        return jsonify({"success": False, "message": "Please log in first."}), 401

    message = request.form.get("message", "Immediate help needed.")
    latitude = request.form.get("lat", "")
    longitude = request.form.get("lng", "")
    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute(
        "INSERT INTO emergency_alerts (user_id, message, latitude, longitude) VALUES (%s, %s, %s, %s)",
        (user["id"], message, latitude, longitude),
    )
    connection.commit()
    alert_id = cursor.lastrowid
    cursor.close()
    connection.close()
    return jsonify({"success": True, "message": "Emergency alert recorded. Help is on the way.", "alert_id": alert_id})


if __name__ == "__main__":
    app.run(debug=True)
