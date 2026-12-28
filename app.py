from flask import Flask, render_template, send_from_directory, request, url_for, redirect, flash, abort, session, g
from dotenv import load_dotenv
import email_sender
import os
import secrets
from datetime import timedelta
import hmac
import requests
import logging
from supabase_client import (
    supabase_admin,
    SUPABASE_URL,
    SUPABASE_PUBLISHABLE_KEY
)
from werkzeug.exceptions import HTTPException
from translations import translate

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
SUPPORTED_LANGUAGES = ("en", "fr", "nl")

@app.url_value_preprocessor
def pull_language(endpoint, values):
    values = values or {}
    language = values.pop("lang", None)
    if language is not None and language not in SUPPORTED_LANGUAGES:
        abort(404)
    g.lang = language or "en"

@app.url_defaults
def add_language(endpoint, values):
    language = getattr(g, "lang", "en")
    if language != "en" and endpoint not in ("static", "static_from_root", "static_from_img"):
        values.setdefault("lang", language)

@app.context_processor
def inject_language_helpers():
    def language_url(language):
        path = request.path
        if path.startswith("/fr/") or path == "/fr":
            path = path[3:] or "/"
        elif path.startswith("/nl/") or path == "/nl":
            path = path[3:] or "/"
        if language != "en":
            path = "/" + language + (path if path.startswith("/") else "/" + path)
        query = request.query_string.decode("utf-8", errors="ignore")
        return path + (("?" + query) if query else "")

    path_without_language = request.path
    for prefix in ("/fr", "/nl"):
        if path_without_language == prefix:
            path_without_language = "/"
        elif path_without_language.startswith(prefix + "/"):
            path_without_language = path_without_language[len(prefix):]
    # Error handlers can render templates before a language was assigned
    # (for example, for an unknown URL). Always provide a safe default.
    language = getattr(g, "lang", "en")
    canonical_path = path_without_language if language == "en" else "/" + language + path_without_language
    root = request.url_root.rstrip("/")
    return {
        "lang": language,
        "_": lambda text: translate(text, language),
        "language_url": language_url,
        "canonical_url": root + canonical_path,
        "language_alternates": {
            code: root + (path_without_language if code == "en" else "/" + code + path_without_language)
            for code in SUPPORTED_LANGUAGES
        },
        "meta_description": translate(
            "Build Belgium — a hackathon by teens for teens.",
            language
        )
    }

@app.before_request
def detect_language_for_unmatched_routes():
    if not hasattr(g, "lang"):
        first_segment = request.path.strip("/").split("/", 1)[0]
        g.lang = first_segment if first_segment in SUPPORTED_LANGUAGES else "en"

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
@app.route("/admin", methods=["GET"])
def admin():
    if not session.get("admin"):
        flash("You are not authorized here. Please log in first.", "info")
        return redirect(url_for("access"))

    stats = {
        "total_registrations": "—",
        "pending": "—",
        "approved": "—",
        "waitlisted": "—"
    }

    try:
        response = (
            supabase_admin
            .table("registrations")
            .select("status")
            .execute()
        )

        registrations = response.data or []

        stats["total_registrations"] = len(registrations)
        stats["pending"] = sum(
            r.get("status") == "pending_review"
            for r in registrations
        )
        stats["approved"] = sum(
            r.get("status") == "approved"
            for r in registrations
        )
        stats["waitlisted"] = sum(
            r.get("status") == "waitlisted"
            for r in registrations
        )

    except Exception:
        logger.exception("Could not load admin dashboard statistics")
        flash("Could not load registration statistics.", "error")

    return render_template("admin.html", stats=stats)



@app.route("/mail-sending", methods=["POST", "GET"])
def sender():
    if not session.get("admin"):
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

@app.route("/admin/registrations", methods=["GET"])
def registrations():
    if not session.get("admin"):
        flash("You are not authorized here. Please log in first.", "info")
        return redirect(url_for("access"))

    search_query = request.args.get("q", "").strip()
    selected_status = request.args.get("status", "").strip()

    allowed_statuses = {
        "pending_review",
        "approved",
        "rejected",
        "waitlisted"
    }

    if selected_status not in allowed_statuses:
        selected_status = ""

    try:
        query = (
            supabase_admin
            .table("registrations")
            .select(
                "user_id, fullname, age, school, lang, experience, "
                "attending_friends, team_preferences, comments, "
                "status, created_at"
            )
            .order("created_at", desc=True)
        )

        if selected_status:
            query = query.eq("status", selected_status)

        response = query.execute()
        registration_list = response.data or []

        # Apply search across the fields currently stored in the table.
        if search_query:
            term = search_query.casefold()

            searchable_fields = [
                "fullname",
                "school",
                "experience",
                "attending_friends",
                "team_preferences",
                "comments"
            ]

            registration_list = [
                registration
                for registration in registration_list
                if any(
                    term in str(registration.get(field) or "").casefold()
                    for field in searchable_fields
                )
            ]

    except Exception:
        logger.exception("Could not load registrations")
        flash("Could not retrieve registrations from the database.", "error")
        registration_list = []

    return render_template(
        "registrations.html",
        registrations=registration_list,
        search_query=search_query,
        selected_status=selected_status
    )

@app.route("/admin/registrations/<user_id>", methods=["GET", "POST"])
def registration_detail(user_id):
    if not session.get("admin"):
        flash("You are not authorized here. Please log in first.", "info")
        return redirect(url_for("access"))

    allowed_statuses = {
        "pending_review",
        "approved",
        "rejected",
        "waitlisted"
    }

    # Retrieve the registration
    try:
        response = (
            supabase_admin
            .table("registrations")
            .select(
                "user_id, fullname, age, school, lang, experience, "
                "attending_friends, team_preferences, comments, "
                "status, created_at, updated_at"
            )
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )

        records = response.data or []

        if not records:
            abort(404)

        registration = records[0]

    except Exception as error:
        if getattr(error, "code", None) == "PGRST116":
            abort(404)

        logger.exception("Could not retrieve participant application")
        abort(500)

    # Update application status
    if request.method == "POST":

        submitted_token = request.form.get("_csrf_token", "")
        expected_token = session.get("registration_csrf", "")

        if (
            not expected_token
            or not hmac.compare_digest(submitted_token, expected_token)
        ):
            abort(403)

        new_status = request.form.get("status", "")

        if new_status not in allowed_statuses:
            flash("Invalid application status.", "error")
            return redirect(
                url_for("registration_detail", user_id=user_id)
            )

        try:
            (
                supabase_admin
                .table("registrations")
                .update({"status": new_status})
                .eq("user_id", user_id)
                .execute()
            )

            session.pop("registration_csrf", None)

            flash("Application status updated successfully.", "success")

        except Exception:
            logger.exception("Could not update application status")
            flash("Could not update the application status.", "error")

        return redirect(
            url_for("registration_detail", user_id=user_id)
        )

    # Create a CSRF token for the status form
    if "registration_csrf" not in session:
        session["registration_csrf"] = secrets.token_urlsafe(32)

    # Retrieve participant email from Supabase Auth
    participant_email = None

    try:
        auth_response = supabase_admin.auth.admin.get_user_by_id(user_id)

        if auth_response.user:
            participant_email = auth_response.user.email

    except Exception:
        logger.exception("Could not retrieve participant email")

    return render_template(
        "registration-detail.html",
        registration=registration,
        participant_email=participant_email,
        csrf_token=session["registration_csrf"]
    )

@app.route(
    "/admin/registrations/<user_id>/send-email",
    methods=["POST"]
)
def send_participant_decision_email(user_id):

    if not session.get("admin"):
        abort(401)

    submitted_token = request.form.get("_csrf_token", "")
    expected_token = session.get("registration_csrf", "")

    if (
        not expected_token
        or not hmac.compare_digest(submitted_token, expected_token)
    ):
        abort(403)

    try:
        # Get the participant's current registration
        response = (
            supabase_admin
            .table("registrations")
            .select("fullname, status")
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )

        records = response.data or []

        if not records:
            abort(404)

        registration = records[0]
        status = registration["status"]

        if status not in ("approved", "waitlisted", "rejected"):
            flash(
                "Set the application status before sending a decision email.",
                "error"
            )
            return redirect(
                url_for("registration_detail", user_id=user_id)
            )

        # Retrieve the email address from Supabase Auth
        auth_response = supabase_admin.auth.admin.get_user_by_id(user_id)

        if not auth_response.user or not auth_response.user.email:
            flash("Could not retrieve the participant's email address.", "error")
            return redirect(
                url_for("registration_detail", user_id=user_id)
            )

        email_sender.send_decision_email(
            registration["fullname"],
            auth_response.user.email,
            status
        )

        flash("Decision email sent successfully.", "success")
    except HTTPException:
        raise
    except Exception:
        logger.exception("Could not send participant decision email")
        flash("Could not send the decision email.", "error")

    return redirect(
        url_for("registration_detail", user_id=user_id)
    )

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/login")
def participant_login():
    return render_template(
        "login.html",
        supabase_url=SUPABASE_URL,
        supabase_publishable_key=SUPABASE_PUBLISHABLE_KEY
    )
@app.route("/programs")
def programs():
    return render_template("programs.html", page="programs")

@app.route("/participant")
def participant_dashboard():
    return render_template(
        "participant.html",
        supabase_url=SUPABASE_URL,
        supabase_publishable_key=SUPABASE_PUBLISHABLE_KEY
    )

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


# Mirror every application route under /fr and /nl. Static assets remain shared.
_existing_rules = list(app.url_map.iter_rules())
for _rule in _existing_rules:
    if _rule.endpoint in ("static", "static_from_root", "static_from_img"):
        continue
    _localized_rule = "/<lang>" + (_rule.rule if _rule.rule != "/" else "/")
    app.add_url_rule(
        _localized_rule,
        endpoint=_rule.endpoint,
        view_func=app.view_functions[_rule.endpoint],
        methods=sorted(_rule.methods - {"HEAD", "OPTIONS"}),
        strict_slashes=_rule.strict_slashes
    )

if __name__ == "__main__":
    debug = os.getenv("DEBUG", False)
    app.run(debug=debug)
