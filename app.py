from flask import Flask, render_template, send_from_directory, request, url_for, redirect, flash, abort, session
from dotenv import load_dotenv
import email_sender
import os
from datetime import timedelta
import hmac
import requests
import logging
from supabase_client import (
    supabase_admin,
    SUPABASE_URL,
    SUPABASE_PUBLISHABLE_KEY
)

logger = logging.getLogger(__name__)

app = Flask(__name__, static_folder="static")
load_dotenv(".env")
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=2),
    RECAPTCHA_SECRET_KEY = os.getenv("SECRET_KEY_CAP")
)
@app.route("/")
def index():
    return render_template("index.html", page="home")

@app.route('/robots.txt')
@app.route('/sitemap.xml')
def static_from_root():
    return send_from_directory(app.static_folder, request.path[1:])
@app.route('/favicon.png')
def static_from_img():
    return send_from_directory(f"{app.static_folder}/img", "favicon.png")

@app.route("/about")
def about():
    return render_template("about.html", page="about")

@app.route("/faq")
def faq():
    return render_template("faq.html", page="faq")

@app.route("/contact")
def contact():
    return render_template("contact.html", page="contact")

@app.route("/privacy")
def privacy():
    return render_template("RGPD.html", page="privacy")

@app.route("/note", methods=["GET", "POST"])
def note():
    if request.method == "GET":  
        return render_template("note.html", page="note")

    uname = request.form.get("name")
    email = request.form.get("email")
    subject = request.form.get("subject")
    message = request.form.get("message")
    captcha_response = request.form.get(
            "g-recaptcha-response"
        )

    if not captcha_response:
        return render_template(
            "note.html",
            error="CAPTCHA_REQUIRED"
        ), 400

    verification = requests.post(
        "https://www.google.com/recaptcha/api/siteverify",
        data={
           "secret": app.config["RECAPTCHA_SECRET_KEY"],
            "response": captcha_response
        },
        timeout=10
    )

    result = verification.json()

    if not result.get("success"):
       return render_template(
            "contact.html",
            error="CAPTCHA_INVALID"
        ), 400

        # CAPTCHA verified!
        # Continue with your email sending logic here.
    email_sender.send_new_message(uname, email, subject, message)
    flash("Message sent. We will try to get back to you in two business days.", "message")
    return redirect(url_for('note'))
    

@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "GET":
        return render_template("signup.html", page="signup")

    # 1. Collect form data
    name = request.form.get("fullname", "").strip()
    email = request.form.get("email", "").strip().lower()
    school = request.form.get("school", "").strip()
    lang = request.form.get("lang", "").strip()
    experience = request.form.get("experience", "").strip()
    friends = request.form.get("attending_friends", "").strip()
    team = request.form.get("team_preferences", "").strip()
    comments = request.form.get("comments", "").strip()

    # 2. Validate required fields
    try:
        age = int(request.form.get("age", ""))
    except (ValueError, TypeError):
        flash("Please enter a valid age.", "error")
        return redirect(url_for("signup"))

    if not name or not email or "@" not in email:
        flash("Please enter a valid name and email address.", "error")
        return redirect(url_for("signup"))

    if not 13 <= age <= 18:
        flash("Registration is only available for ages 13–18.", "error")
        return redirect(url_for("signup"))

    if lang not in ("en", "fr", "nl"):
        flash("Please select a valid language.", "error")
        return redirect(url_for("signup"))

    # 3. Verify reCAPTCHA
    captcha_response = request.form.get("g-recaptcha-response")

    if not captcha_response:
        flash("Please complete the CAPTCHA.", "error")
        return redirect(url_for("signup"))

    try:
        verification = requests.post(
            "https://www.google.com/recaptcha/api/siteverify",
            data={
                "secret": app.config["RECAPTCHA_SECRET_KEY"],
                "response": captcha_response
            },
            timeout=10
        )
        verification.raise_for_status()
        result = verification.json()

    except requests.RequestException:
        logger.exception("CAPTCHA verification service unavailable")
        flash("CAPTCHA verification is temporarily unavailable.", "error")
        return redirect(url_for("signup"))

    if not result.get("success"):
        flash("CAPTCHA verification failed. Please try again.", "error")
        return redirect(url_for("signup"))

    # 4. Create the Supabase account and send invitation
    user_id = None

    try:
        invitation = supabase_admin.auth.admin.invite_user_by_email(
            email,
            options={
                "data": {
                    "fullname": name
                },
                "redirect_to": url_for(
                    "activate_invite",
                    _external=True
                )
            }
        )

        if not invitation.user:
            raise RuntimeError("Supabase did not return a user.")

        user_id = str(invitation.user.id)

        # 5. Insert participant information
        supabase_admin.table("registrations").insert({
            "user_id": user_id,
            "fullname": name,
            "age": age,
            "school": school,
            "lang": lang,
            "experience": experience,
            "attending_friends": friends,
            "team_preferences": team,
            "comments": comments,
            "status": "pending_review"
        }).execute()

    except Exception:
        logger.exception("Participant registration failed")

        # If the database insert failed after the invitation,
        # remove the newly created account to avoid an orphan.
        if user_id:
            try:
                supabase_admin.auth.admin.delete_user(user_id)
            except Exception:
                logger.exception("Could not clean up incomplete account")

        flash(
            "We could not complete your registration. "
            "Please try again or contact us.",
            "error"
        )
        return redirect(url_for("signup"))

    # 6. Success
    flash(
        "Registration received! Please check your email "
        "to activate your account.",
        "success"
    )

    return redirect(url_for("signup"))

@app.route("/activate")
def activate_invite():
    return render_template(
        "activate.html",
        supabase_url=SUPABASE_URL,
        supabase_publishable_key=SUPABASE_PUBLISHABLE_KEY
    )

@app.route("/access", methods=["GET", "POST"])
def access():

    if request.method == "POST":

        code = request.form.get("access_code", "")

        correct_code = os.environ["MAIL_ACCESS_CODE"]

        if hmac.compare_digest(code, correct_code):

            session.clear()
            session["admin"] = True
            session.permanent = True

            return redirect(url_for("admin"))

        return render_template(
            "access.html",
            error="Invalid access code."
        )

    return render_template("access.html")
@app.route("/admin", methods=["POST", "GET"])
def admin():
    if not session.get("admin"):
        flash("You are not authorized here, login first.", "info")
        return redirect(url_for("access"))
    stats = {
        "total_registrations": 0,
        "pending": 0,
        "approved": 0,
        "waitlisted": 0
    }

    return render_template(
        "admin.html",
        stats=stats
    )



@app.route("/mail-sending", methods=["POST", "GET"])
def sender():
    if not session.get("mail_authorized"):
        abort(401)
    if request.method == "GET":
        return render_template("mail-sending.html", page="sender")

    email = request.form.get("recipient")
    subject = request.form.get("subject")
    html_message = request.form.get("html_content")
    captcha_response = request.form.get(
            "g-recaptcha-response"
        )

    if not captcha_response:
        return render_template(
            "mail-sending.html",
            error="CAPTCHA_REQUIRED"
        ), 400

    verification = requests.post(
        "https://www.google.com/recaptcha/api/siteverify",
        data={
           "secret": app.config["RECAPTCHA_SECRET_KEY"],
            "response": captcha_response
        },
        timeout=10
    )

    result = verification.json()

    if not result.get("success"):
       return render_template(
            "mail-sending.html",
            error="CAPTCHA_INVALID"
        ), 400
    email_sender.send_gen_email(email, subject, html_message)
    return redirect(url_for("sender"))
    abort(400)
@app.route("/admin/registrations")
def registrations():
    abort(501)
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/teapot")
def teapotnorm():
    return render_template("418.html", page="418"), 418
@app.errorhandler(400)
def bad_request(error):
    return render_template("error.html", error_code=400), 400

@app.errorhandler(401)
def unauthorized(error):
    return render_template("error.html", error_code=401), 401

@app.errorhandler(403)
def forbidden(error):
    return render_template("error.html", error_code=403), 403

@app.errorhandler(404)
def not_found(error):
    return render_template("error.html", error_code=404), 404

@app.errorhandler(405)
def method_not_allowed(error):
    return render_template("error.html", error_code=405), 405

@app.errorhandler(408)
def request_timeout(error):
    return render_template("error.html", error_code=408), 408

@app.errorhandler(413)
def too_large(error):
    return render_template("error.html", error_code=413), 413

@app.errorhandler(418)
def teapot(error):
    return render_template("418.html", page="418"), 418

@app.errorhandler(429)
def too_many_requests(error):
    return render_template("error.html", error_code=429), 429

@app.errorhandler(500)
def internal_error(error):
    return render_template("error.html", error_code=500), 500
@app.errorhandler(501)
def not_implemented(error):
    return render_template("error.html", error_code=501), 501
@app.errorhandler(502)
def bad_gateway(error):
    return render_template("error.html", error_code=502), 502

@app.errorhandler(503)
def unavailable(error):
    return render_template("error.html", error_code=503), 503

@app.errorhandler(504)
def gateway_timeout(error):
    return render_template("error.html", error_code=504), 504

"""@app.route("/test-error/<int:code>")
def test_error(code):
    allowed = [400, 401, 403, 404, 405, 408,
               413, 418, 429, 500, 502, 503, 504]

    if code not in allowed:
        abort(404)

    abort(code)"""

if __name__ == "__main__":
    debug = os.getenv("DEBUG", False)
    app.run(debug=debug)
