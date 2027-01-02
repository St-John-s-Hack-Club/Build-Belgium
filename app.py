from flask import Flask, render_template, send_from_directory, request, url_for, redirect, flash, abort, session, g
from dotenv import load_dotenv
import email_sender
import os
import secrets
from datetime import timedelta
import hmac
import requests
import logging
from email_validator import validate_email, EmailNotValidError
from pathlib import Path
from supabase_client import (
    supabase_admin,
    SUPABASE_URL,
    SUPABASE_PUBLISHABLE_KEY
)
from werkzeug.exceptions import HTTPException
from translation import translate
from datetime import datetime, timedelta, timezone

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
PARENT_AUTHORIZATION_VERSION = os.getenv(
    "PARENT_AUTHORIZATION_VERSION", ""
).strip()

PARENT_AUTHORIZATION_TEXTS = {
    "en": os.getenv("PARENT_AUTHORIZATION_TEXT_EN", "").strip(),
    "fr": os.getenv("PARENT_AUTHORIZATION_TEXT_FR", "").strip(),
    "nl": os.getenv("PARENT_AUTHORIZATION_TEXT_NL", "").strip()
}
def get_authenticated_parent(require_activated=True):

    authorization = request.headers.get("Authorization", "")

    if not authorization.startswith("Bearer "):
        abort(401)

    token = authorization.split(" ", 1)[1]

    try:
        response = supabase_admin.auth.get_user(token)
        user = response.user

        if not user or not user.email:
            abort(401)

        account = (
            supabase_admin
            .table("parent_accounts")
            .select("user_id, email, activated_at")
            .eq("user_id", str(user.id))
            .eq("email", user.email.lower())
            .limit(1)
            .execute()
        )

        if not account.data:
            abort(403)

        parent = account.data[0]

        if require_activated and not parent.get("activated_at"):
            abort(403)

        return user, parent

    except HTTPException:
        raise

    except Exception:
        logger.exception("Parent authentication failed")
        abort(401)
def validate_parent_email(parent_email, participant_email):
    """Validate the parent/guardian email address."""

    if not parent_email:
        return False, "Please enter a parent or guardian email address."

    try:
        validated = validate_email(
            parent_email,
            check_deliverability=True
        )
        normalized_email = validated.normalized.lower()

    except EmailNotValidError:
        return False, "Please enter a valid parent email address."

    if normalized_email == participant_email.lower():
        return False, (
            "The parent email must be different from "
            "the participant email."
        )

    blocklist_path = Path(__file__).parent / "disposable_domains.txt"

    try:
        with blocklist_path.open(encoding="utf-8") as file:
            disposable_domains = {
                line.strip().lower()
                for line in file
                if line.strip() and not line.lstrip().startswith("#")
            }
    except OSError:
        logger.exception("Could not load disposable email blocklist")
        return False, "Email validation is temporarily unavailable."

    domain = normalized_email.rsplit("@", 1)[1]

    if domain in disposable_domains:
        return False, (
            "Temporary email addresses cannot be used "
            "for parent or guardian registration."
        )

    # Check whether this address belongs to an existing participant.
    try:
        registrations = (
            supabase_admin
            .table("registrations")
            .select("user_id")
            .execute()
        )

        participant_ids = {
            str(row["user_id"])
            for row in (registrations.data or [])
        }

        page = 1
        per_page = 100

        while True:
            users = supabase_admin.auth.admin.list_users(
                page=page,
                per_page=per_page
            )

            users = users if isinstance(users, list) else users.users

            if not users:
                break

            for user in users:
                if (
                    str(user.id) in participant_ids
                    and (user.email or "").lower() == normalized_email
                ):
                    return False, (
                        "This email address is already registered "
                        "as a participant. Please use another address."
                    )

            if len(users) < per_page:
                break

            page += 1

    except Exception:
        logger.exception("Could not check whether parent email belongs to a participant")
        return False, "Email validation is temporarily unavailable."

    return True, normalized_email

def create_or_link_parent(parent_email, registration_user_id):
    """
    Link a participant to an existing parent account,
    or create and invite a new parent account.
    """

    parent_email = parent_email.strip().lower()

    # Check for an existing parent account.
    existing = (
        supabase_admin
        .table("parent_accounts")
        .select("user_id")
        .eq("email", parent_email)
        .limit(1)
        .execute()
    )

    if existing.data:
        parent_user_id = existing.data[0]["user_id"]

        supabase_admin.table(
            "parent_registration_links"
        ).upsert(
            {
                "parent_user_id": parent_user_id,
                "registration_user_id": registration_user_id
            },
            on_conflict="parent_user_id,registration_user_id"
        ).execute()

        return "existing"

    # No parent account exists: send an invitation.
    invitation = supabase_admin.auth.admin.invite_user_by_email(
        parent_email,
        options={
            "data": {
                "role": "parent"
            },
            "redirect_to": url_for(
                "parent_activate",
                _external=True
            )
        }
    )

    if not invitation.user:
        raise RuntimeError("Supabase did not return a parent user.")

    parent_user_id = str(invitation.user.id)

    try:
        # Store the parent account.
        supabase_admin.table("parent_accounts").insert({
            "user_id": parent_user_id,
            "email": parent_email
        }).execute()

        # Link the parent to the participant.
        supabase_admin.table(
            "parent_registration_links"
        ).insert({
            "parent_user_id": parent_user_id,
            "registration_user_id": registration_user_id
        }).execute()

    except Exception:
        logger.exception(
            "Parent account was invited but database linking failed: %s",
            parent_user_id
        )

        # Do not automatically delete the invited Auth user.
        # The invitation may already have reached the parent.
        raise

    return "invited"

def email_belongs_to_existing_auth_user(email):
    """
    Check whether an email already belongs to a Supabase Auth user.
    Used to prevent participant accounts from being reused as parent accounts.
    """

    page = 1
    per_page = 100

    while True:
        response = supabase_admin.auth.admin.list_users(
            page=page,
            per_page=per_page
        )

        users = response if isinstance(response, list) else response.users

        for user in users:
            if (user.email or "").strip().lower() == email:
                return True

        if len(users) < per_page:
            break

        page += 1

    return False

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
    parent_email = request.form.get(
    "parent_email", ""
).strip().lower()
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
    valid, parent_result = validate_parent_email(
        parent_email,
        email
    )

    if not valid:
        flash(parent_result, "error")
        return redirect(url_for("signup"))

    parent_email = parent_result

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
    "parent_email": parent_email,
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

            # 6. Create or link the parent account.
    try:
        parent_invitation_status = create_or_link_parent(
            parent_email,
            user_id
        )

    except Exception:
        logger.exception(
            "Could not create or link parent account for registration %s",
            user_id
        )

        parent_invitation_status = "failed"

    # 7. Report the registration result.
    flash(
        "Registration received! Please check your email "
        "to activate your participant account.",
        "success"
    )

    if parent_invitation_status == "invited":
        flash(
            "A parent/guardian account invitation has been sent "
            "to the email address provided.",
            "info"
        )

    elif parent_invitation_status == "existing":
        flash(
            "Your registration has been linked to an existing "
            "parent/guardian account.",
            "info"
        )

    else:
        flash(
            "Your registration was received, but we could not "
            "complete the parent account setup. The organizers "
            "will need to resolve this.",
            "error"
        )

    return redirect(url_for("signup"))

@app.route("/activate")
def activate_invite():
    return render_template(
        "activate.html",
        supabase_url=SUPABASE_URL,
        supabase_publishable_key=SUPABASE_PUBLISHABLE_KEY
    )

@app.route("/parent/activate")
def parent_activate():
    return render_template(
        "parent-activate.html",
        supabase_url=SUPABASE_URL,
        supabase_publishable_key=SUPABASE_PUBLISHABLE_KEY
    )


@app.route("/parent/activation-complete", methods=["POST"])
def parent_activation_complete():

    authorization = request.headers.get("Authorization", "")

    if not authorization.startswith("Bearer "):
        abort(401)

    access_token = authorization.split(" ", 1)[1]

    try:
        # Verify the access token with Supabase.
        response = supabase_admin.auth.get_user(access_token)
        user = response.user

        if not user or not user.email:
            abort(401)

        if not getattr(user, "email_confirmed_at", None):
            abort(403)  
        # Confirm that this user really belongs to parent_accounts.
        account = (
            supabase_admin
            .table("parent_accounts")
            .select("user_id, email")
            .eq("user_id", str(user.id))
            .eq("email", user.email.lower())
            .limit(1)
            .execute()
        )

        if not account.data:
            abort(403)

        # Record activation using an actual UTC timestamp.
        supabase_admin.table("parent_accounts").update({
            "activated_at": datetime.now(timezone.utc).isoformat()
        }).eq("user_id", str(user.id)).execute()

        return {"success": True}, 200

    except HTTPException:
        raise

    except Exception:
        logger.exception("Parent account activation failed")
        return {"error": "Activation failed"}, 500

@app.route("/parent/login", methods=["POST", "GET"])
def parent_login():
    if request.method == "POST":
        user, account = get_authenticated_parent(
        require_activated=True
    )
    return render_template(
        "parent-login.html",
        supabase_url=SUPABASE_URL,
        supabase_publishable_key=SUPABASE_PUBLISHABLE_KEY
    )


@app.route("/parent/dashboard")
def parent_dashboard():
    return render_template(
        "parent.html",
        supabase_url=SUPABASE_URL,
        supabase_publishable_key=SUPABASE_PUBLISHABLE_KEY
    )
@app.route("/parent/authorization/<uuid:registration_user_id>")
def parent_authorization_page(registration_user_id):
    return render_template(
        "parent_authorization.html",
        registration_user_id=str(registration_user_id),
        supabase_url=SUPABASE_URL,
        supabase_publishable_key=SUPABASE_PUBLISHABLE_KEY
    )

@app.route("/api/parent/authorization", methods=["GET"])
def parent_authorization_get():

    user, account = get_authenticated_parent(require_activated=False)

    try:
        links = (
            supabase_admin
            .table("parent_registration_links")
            .select("registration_user_id")
            .eq("parent_user_id", str(user.id))
            .execute()
        )

        registration_ids = [
            item["registration_user_id"]
            for item in (links.data or [])
        ]

        authorizations = []

        if registration_ids:
            result = (
                supabase_admin
                .table("parent_authorizations")
                .select(
                    "registration_user_id, parent_user_id, "
                    "guardian_fullname, relationship, "
                    "authorization_version, submitted_at, status"
                )
                .eq("parent_user_id", str(user.id))
                .in_("registration_user_id", registration_ids)
                .execute()
            )

            authorizations = result.data or []

        language = request.args.get("lang", "en").lower()

        if language not in ("en", "fr", "nl"):
            language = "en"

        agreement_text = PARENT_AUTHORIZATION_TEXTS.get(language, "")

        enabled = bool(
            PARENT_AUTHORIZATION_VERSION and agreement_text
        )
        return {
    "enabled": enabled,
    "agreement_version": PARENT_AUTHORIZATION_VERSION,
    "agreement_language": language,
    "agreement_text": agreement_text,
    "authorizations": authorizations
}, 200

    except Exception:
        logger.exception(
            "Could not retrieve parent authorizations for %s",
            user.id
        )

        return {
            "error": "Could not retrieve authorizations."
        }, 500
@app.route("/api/parent/authorization", methods=["POST"])
def parent_authorization_submit():

    user, account = get_authenticated_parent(require_activated=False)

    data = request.get_json(silent=True) or {}
    language = str(
        data.get("agreement_language", "")
    ).strip().lower()

    if language not in SUPPORTED_LANGUAGES:
        return {
            "error": "Invalid agreement language."
        }, 400

    agreement_text = PARENT_AUTHORIZATION_TEXTS.get(language, "")

    if not agreement_text:
        return {
            "error": "Agreement is unavailable in this language."
        }, 503

    registration_id = str(
        data.get("registration_user_id", "")
    ).strip()

    guardian_name = str(
        data.get("guardian_fullname", "")
    ).strip()

    relationship = str(
        data.get("relationship", "")
    ).strip()

    signature = str(
        data.get("signature_text", "")
    ).strip()

    accepted = data.get("accepted")

    if not registration_id or not guardian_name or not signature:
        return {
            "error": "All required fields must be completed."
        }, 400

    if relationship not in ("parent", "legal_guardian"):
        return {
            "error": "Invalid guardian relationship."
        }, 400

    if accepted is not True:
        return {
            "error": "Authorization must be accepted."
        }, 400

    if len(guardian_name) > 150 or len(signature) > 150:
        return {
            "error": "Name is too long."
        }, 400

    normalize = lambda value: " ".join(value.split()).casefold()

    if normalize(guardian_name) != normalize(signature):
        return {
            "error": "The signature must match the guardian's full name."
        }, 400

    try:
        # 1. Verify that this parent is linked to the participant.
        link = (
            supabase_admin
            .table("parent_registration_links")
            .select("registration_user_id")
            .eq("parent_user_id", str(user.id))
            .eq("registration_user_id", registration_id)
            .limit(1)
            .execute()
        )

        if not link.data:
            abort(403)

        # 2. Retrieve participant information.
        participant_result = (
    supabase_admin
    .table("registrations")
    .select("fullname, lang")
    .eq("user_id", registration_id)
    .limit(1)
    .execute()
)

        if not participant_result.data:
            abort(404)

        participant = participant_result.data[0]
        participant_name = participant["fullname"]

        language = participant.get("lang") or "en"

        if language not in SUPPORTED_LANGUAGES:
            language = "en"

        agreement_text = PARENT_AUTHORIZATION_TEXTS.get(language, "")

        if not PARENT_AUTHORIZATION_VERSION or not agreement_text:
            return {
                "error": "The agreement is not available in the participant's language."
            }, 503

        if not participant_result.data:
            abort(404)

        participant_name = participant_result.data[0]["fullname"]

        # 3. Prevent duplicate authorizations.
        existing = (
            supabase_admin
            .table("parent_authorizations")
            .select("registration_user_id")
            .eq("registration_user_id", registration_id)
            .limit(1)
            .execute()
        )

        if existing.data:
            return {
                "error": "An authorization record already exists."
            }, 409

        # 4. Save the authorization.
        result = (
            supabase_admin
            .table("parent_authorizations")
            .insert({
                "registration_user_id": registration_id,
                "parent_user_id": str(user.id),
                "guardian_fullname": guardian_name,
                "relationship": relationship,
                "signature_text": signature,
                "accepted": True,
                "authorization_version": PARENT_AUTHORIZATION_VERSION,
                "authorization_version": PARENT_AUTHORIZATION_VERSION,
                "agreement_language": language,
                "agreement_text": agreement_text
            })
            .execute()
        )

        if not result.data:
            raise RuntimeError(
                "Authorization insert returned no record."
            )

        saved = result.data[0]

        # 5. Send the parent a confirmation email.
        email_sent = False

        try:
            email_sender.send_parent_authorization_confirmation(
                recipient=account["email"],
                participant_name=participant_name,
                guardian_name=guardian_name,
                relationship=relationship,
                authorization_version=PARENT_AUTHORIZATION_VERSION,
                submitted_at=saved["submitted_at"]
            )

            email_sent = True

        except Exception:
            logger.exception(
                "Authorization was saved, but confirmation email "
                "could not be sent for registration %s",
                registration_id
            )

        # 6. Return successful submission.
        return {
            "success": True,
            "email_sent": email_sent,
            "authorization": saved
        }, 201

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "Could not submit parent authorization for %s",
            user.id
        )

        return {
            "error": "Could not submit authorization."
        }, 500
@app.route("/api/parent/session", methods=["GET"])
def parent_session_check():

    user, account = get_authenticated_parent(require_activated=False)

    return {
        "success": True,
        "user_id": str(user.id),
        "activated": account.get("activated_at") is not None
    }, 200


@app.route("/api/parent/registrations", methods=["GET"])
def parent_registrations_api():

    user, account = get_authenticated_parent(require_activated=False)

    try:
        # Find registrations linked to this parent.
        links_response = (
            supabase_admin
            .table("parent_registration_links")
            .select("registration_user_id")
            .eq("parent_user_id", str(user.id))
            .execute()
        )

        links = links_response.data or []

        registration_ids = [
            link["registration_user_id"]
            for link in links
        ]

        if not registration_ids:
            return {"registrations": []}, 200

        # Retrieve only the fields needed by the parent dashboard.
        registrations_response = (
            supabase_admin
            .table("registrations")
            .select(
    "user_id, fullname, age, school, status, lang"
)
            .in_("user_id", registration_ids)
            .execute()
        )

        return {
            "registrations": registrations_response.data or []
        }, 200

    except Exception:
        logger.exception(
            "Could not retrieve registrations for parent %s",
            user.id
        )

        return {
            "error": "Could not retrieve registrations."
        }, 500
    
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
    return render_template("work-in-progress.html")
    """if not session.get("admin"):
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
    return redirect(url_for("sender"))"""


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
                "parent_email, status, created_at, updated_at"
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
    authorization_result = (
    supabase_admin
    .table("parent_authorizations")
    .select(
        "guardian_fullname, relationship, accepted, "
        "authorization_version, submitted_at, status"
    )
    .eq("registration_user_id", registration["user_id"])
    .limit(1)
    .execute()
)

    authorization = (
        authorization_result.data[0]
        if authorization_result.data
        else None
    )
    return render_template(
        "registration-detail.html",
        registration=registration,
        participant_email=participant_email,
        csrf_token=session["registration_csrf"],
        authorization = authorization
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
