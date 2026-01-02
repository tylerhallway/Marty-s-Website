from flask import Flask, render_template, request, redirect, url_for, flash, session
import os
import time
import json
from datetime import datetime
from dotenv import load_dotenv
from email.message import EmailMessage
import smtplib

# -----------------------------
# ENV LOADING
# -----------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(BASE_DIR, "mstuff.env")
load_dotenv(dotenv_path=ENV_PATH)

# -----------------------------
# CREATE APP
# -----------------------------
app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-me")

# -----------------------------
# REVIEWS STORAGE (simple JSON file)
# -----------------------------
REVIEWS_PATH = os.path.join(BASE_DIR, "reviews.json")

def load_reviews():
    if not os.path.exists(REVIEWS_PATH):
        return []
    try:
        with open(REVIEWS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []

def save_reviews(reviews):
    try:
        with open(REVIEWS_PATH, "w", encoding="utf-8") as f:
            json.dump(reviews, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

# -----------------------------
# HOMEPAGE
# -----------------------------
@app.route("/")
def home():
    # Section 1/2 placeholder arrays (you already have these)
    features_of_week = [{"title": "x"}]
    lures_of_week = [{"title": "x"}]

    # Reviews for Section 3
    reviews = load_reviews()
    # Show newest first
    reviews_sorted = sorted(reviews, key=lambda r: r.get("ts", ""), reverse=True)

    return render_template(
        "mhome.html",
        features_of_week=features_of_week,
        lures_of_week=lures_of_week,
        reviews=reviews_sorted
    )

# -----------------------------
# ABOUT PAGE
# -----------------------------
@app.route("/about")
def about():
    return render_template("mabout.html")

# -----------------------------
# CONTACT PAGE (unchanged)
# -----------------------------
@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "GET":
        session["contact_form_ts"] = time.time()
        return render_template("mcontact.html")

    # Honeypot
    if request.form.get("website", "").strip():
        flash("Thanks! Your message was sent.", "success")
        return redirect(url_for("contact"))

    # Too-fast submit protection
    started = session.get("contact_form_ts", 0)
    if started and (time.time() - started) < 2.0:
        flash("That submission was too fast. Please try again.", "error")
        return redirect(url_for("contact"))

    # Read fields
    name = (request.form.get("name") or "").strip()
    email = (request.form.get("email") or "").strip()
    subject = (request.form.get("subject") or "").strip()
    message = (request.form.get("message") or "").strip()

    if not name or not email or not subject or not message:
        flash("Please fill out all fields.", "error")
        return redirect(url_for("contact"))

    # Email config (from mstuff.env)
    smtp_user = os.environ.get("BMU_EMAIL_USER", "")
    smtp_pass = os.environ.get("BMU_EMAIL_PASS", "")
    to_email = os.environ.get("BMU_TO_EMAIL", "")

    if not smtp_user or not smtp_pass or not to_email:
        flash("Email is not configured (check BMU_EMAIL_USER / BMU_EMAIL_PASS / BMU_TO_EMAIL).", "error")
        return redirect(url_for("contact"))

    # Build email
    msg = EmailMessage()
    msg["Subject"] = f"Website Contact: {subject}"
    msg["From"] = smtp_user
    msg["To"] = to_email
    msg["Reply-To"] = email

    msg.set_content(
        f"""New message from website contact form

Name: {name}
Email: {email}
Subject: {subject}

Message:
{message}

---
IP: {request.remote_addr}
"""
    )

    # Send via Gmail SMTP
    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)

        flash("Thanks! Your message was sent. We’ll get back to you soon.", "success")
        return redirect(url_for("contact"))

    except Exception as e:
        # This prints the real reason in your terminal (super helpful)
        print("EMAIL SEND ERROR:", repr(e))
        flash("Sorry — something went wrong sending your message. Please try again later.", "error")
        return redirect(url_for("contact"))

# -----------------------------
# LEAVE A REVIEW PAGE
# -----------------------------
@app.route("/leave-review", methods=["GET", "POST"])
def leave_review():
    if request.method == "GET":
        session["review_form_ts"] = time.time()
        return render_template("mleave_review.html")

    # honeypot
    if request.form.get("website", "").strip():
        flash("Thanks for the review!", "success")
        return redirect(url_for("leave_review"))

    # too-fast submit
    started = session.get("review_form_ts", 0)
    if started and (time.time() - started) < 2.0:
        flash("That submission was too fast. Please try again.", "error")
        return redirect(url_for("leave_review"))

    name = (request.form.get("name", "") or "").strip()
    email = (request.form.get("email", "") or "").strip()
    rating = (request.form.get("rating", "") or "").strip()
    message = (request.form.get("message", "") or "").strip()
    customer_type = (request.form.get("customer_type", "") or "").strip()

    if not rating or not message:
        flash("Please select a rating and write a review.", "error")
        return redirect(url_for("leave_review"))

    try:
        rating_int = int(rating)
        if rating_int < 1 or rating_int > 5:
            raise ValueError
    except ValueError:
        flash("Please select a star rating (1–5).", "error")
        return redirect(url_for("leave_review"))

    display_name = name if name else "Anonymous"

    reviews = load_reviews()
    reviews.append({
        "name": display_name,
        "email": email if email else None,
        "customer_type": customer_type if customer_type else None,
        "rating": rating_int,
        "message": message,
        "ts": datetime.utcnow().isoformat() + "Z"
    })

    save_reviews(reviews)

    flash("Thanks! Your review was submitted.", "success")
    return redirect(url_for("leave_review"))

# -----------------------------
# START
# -----------------------------
if __name__ == "__main__":
    app.run(debug=True)
