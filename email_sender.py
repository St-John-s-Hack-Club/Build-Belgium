#------------IMPORTS------------
import smtplib
import os
from email.message import EmailMessage
from dotenv import load_dotenv
from html import escape
import ssl
from email.utils import parseaddr

#----------VARIABLES--------- (variables come from the .env file)
load_dotenv()
SMTP_EMAIL = os.getenv('SMTP_EMAIL')
PASSWORD = os.getenv('SMTP_PASSWORD')
SMTP_SERVER= os.getenv('SMTP_SERVER')
SMTP_PORT= os.getenv('SMTP_PORT')
EMAIL = os.getenv('EMAIL')

#--------------FUNCTIONs------------

def send_new_message(uname, email, subject, message):
    uname = escape(uname)
    email = escape(email)
    subject = escape(subject)
    message = escape(message)
    msg = EmailMessage()
    msg["Subject"] = f"New message from Build Belgium: {subject}"
    msg["From"] = EMAIL
    msg["To"] = EMAIL
    msg["Reply-To"] = email

    # Plain-text fallback
    msg.set_content(
        f"""A new message has been submitted through the Build Belgium website.

Name: {uname}
Email: {email}
Subject: {subject}

Message:
{message}
"""
    )

    # HTML version
    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>New message - Build Belgium</title>
</head>

<body style="
    margin: 0;
    padding: 0;
    background-color: #f7eddb;
    font-family: Arial, Helvetica, sans-serif;
    color: #252525;
">

    <table width="100%" cellpadding="0" cellspacing="0" border="0"
           style="background-color: #f7eddb; padding: 40px 15px;">
        <tr>
            <td align="center">

                <!-- Main container -->
                <table width="600" cellpadding="0" cellspacing="0" border="0"
                       style="
                           max-width: 600px;
                           width: 100%;
                           background-color: #ffffff;
                           border-radius: 10px;
                           overflow: hidden;
                       ">

                    <!-- Header -->
                    <tr>
                        <td style="
                            background-color: #252525;
                            padding: 30px 35px;
                        ">
                            <h1 style="
                                margin: 0;
                                color: #f7eddb;
                                font-size: 26px;
                                font-weight: 600;
                            ">
                                Build Belgium<span style="color: #e6a84b;">.</span>
                            </h1>

                            <p style="
                                margin: 8px 0 0;
                                color: #c9c1b3;
                                font-size: 14px;
                            ">
                                New contact form submission
                            </p>
                        </td>
                    </tr>

                    <!-- Content -->
                    <tr>
                        <td style="padding: 35px;">

                            <h2 style="
                                margin: 0 0 20px;
                                font-size: 22px;
                                color: #252525;
                            ">
                                You've received a new message!
                            </h2>

                            <p style="
                                font-size: 15px;
                                line-height: 1.6;
                                margin-bottom: 25px;
                                color: #555555;
                            ">
                                Someone has submitted a message through
                                the Build Belgium contact form.
                                Here are the details:
                            </p>

                            <!-- Sender information -->
                            <table width="100%" cellpadding="0" cellspacing="0"
                                   border="0"
                                   style="
                                       background-color: #f7eddb;
                                       border-radius: 6px;
                                       margin-bottom: 25px;
                                   ">
                                <tr>
                                    <td style="padding: 20px;">

                                        <p style="font-size: 14px; margin: 0 0 15px;">
                                            <strong>Name</strong><br>
                                            {uname}
                                        </p>

                                        <p style="font-size: 14px; margin: 0 0 15px;">
                                            <strong>Email address</strong><br>
                                            <a href="mailto:{email}"
                                               style="color: #9b6522;">
                                                {email}
                                            </a>
                                        </p>

                                        <p style="font-size: 14px; margin: 0;">
                                            <strong>Subject</strong><br>
                                            {subject}
                                        </p>

                                    </td>
                                </tr>
                            </table>

                            <!-- Message -->
                            <h3 style="
                                font-size: 17px;
                                margin: 0 0 12px;
                            ">
                                Message
                            </h3>

                            <table width="100%" cellpadding="0" cellspacing="0"
                                   border="0">
                                <tr>
                                    <td style="
                                        background-color: #f8f8f8;
                                        border-left: 4px solid #e6a84b;
                                        padding: 20px;
                                        font-size: 14px;
                                        line-height: 1.7;
                                        white-space: pre-wrap;
                                        word-break: break-word;
                                    ">
                                        {message}
                                    </td>
                                </tr>
                            </table>

                            <p style="
                                margin: 30px 0 0;
                                font-size: 13px;
                                line-height: 1.6;
                                color: #777777;
                            ">
                                You can reply directly to this email to
                                contact {uname}.
                            </p>

                        </td>
                    </tr>

                    <!-- Footer -->
                    <tr>
                        <td align="center" style="
                            background-color: #252525;
                            padding: 22px;
                        ">
                            <p style="
                                margin: 0;
                                color: #f7eddb;
                                font-size: 13px;
                            ">
                                Build Belgium — A hackathon by teens, for teens.
                            </p>

                            <p style="
                                margin: 8px 0 0;
                                color: #aaa59b;
                                font-size: 11px;
                            ">
                                Automatically generated contact form notification.
                            </p>
                        </td>
                    </tr>

                </table>

            </td>
        </tr>
    </table>

</body>
</html>
"""

    msg.add_alternative(html, subtype="html")
    
    with smtplib.SMTP(SMTP_SERVER, int(SMTP_PORT)) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()

        smtp.login(SMTP_EMAIL, PASSWORD)
        smtp.send_message(msg)

def send_gen_email(recipient, subject, html_msg):
    recipient = escape(recipient)
    subject = escape(subject)
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = EMAIL
    msg["To"] = recipient

    msg.add_alternative(html_msg, subtype="html")
    
    with smtplib.SMTP(SMTP_SERVER, int(SMTP_PORT)) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()

        smtp.login(SMTP_EMAIL, PASSWORD)
        smtp.send_message(msg)

def send_parent_authorization_confirmation(
    recipient,
    participant_name,
    guardian_name,
    relationship,
    authorization_version,
    submitted_at
):
    # Validate recipient before putting it in an email header.
    email_address = parseaddr(recipient)[1]

    if (
        not email_address
        or email_address != recipient
        or "\r" in recipient
        or "\n" in recipient
    ):
        raise ValueError("Invalid recipient email address")

    # Escape all user-provided values before inserting them into HTML.
    safe_participant = escape(participant_name)
    safe_guardian = escape(guardian_name)
    safe_relationship = escape(relationship)
    safe_version = escape(authorization_version)
    safe_date = escape(str(submitted_at))

    relationship_labels = {
        "parent": "Parent",
        "legal_guardian": "Legal guardian"
    }

    safe_relationship = escape(
        relationship_labels.get(relationship, relationship)
    )

    subject = "Build Belgium — Authorization successfully submitted"

    text_content = f"""Hello,

This email confirms that your participation authorization for
{participant_name} has been successfully submitted to Build Belgium.

SUBMISSION DETAILS

Participant: {participant_name}
Signed by: {guardian_name}
Relationship: {relationship_labels.get(relationship, relationship)}
Agreement version: {authorization_version}
Submission date: {submitted_at}

Your authorization has been recorded in our registration system.

Please keep this email for your records.

If you have any questions, contact us at contact.buildbelgium@gmail.com.

Kind regards,
The Build Belgium Team

https://buildbelgium.com
"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{escape(subject)}</title>
</head>

<body style="
    margin: 0;
    padding: 30px 12px;
    background-color: #fdfbf4;
    font-family: Arial, Helvetica, sans-serif;
    color: #15131f;
">

<table role="presentation" width="100%" cellspacing="0"
       cellpadding="0" border="0">
<tr>
<td align="center">

<table role="presentation" width="100%" cellspacing="0"
       cellpadding="0" border="0"
       style="max-width: 600px;">

    <!-- HEADER -->
    <tr>
        <td align="center" style="
            background-color: #15131f;
            padding: 28px 20px;
        ">
            <img
                src="https://buildbelgium.com/favicon.png"
                alt="Build Belgium logo"
                width="64"
                height="64"
                style="
                    display: block;
                    width: 64px;
                    height: 64px;
                    margin: 0 auto 12px;
                    border-radius: 10px;
                "
            >

            <div style="
                color: #fdfbf4;
                font-size: 22px;
                font-weight: bold;
                letter-spacing: 1px;
            ">
                BUILD BELGIUM
            </div>

            <div style="
                color: #ffcb1f;
                font-size: 10px;
                letter-spacing: 2px;
                margin-top: 8px;
            ">
                A HACKATHON BY TEENS, FOR TEENS
            </div>
        </td>
    </tr>

    <!-- CONTENT -->
    <tr>
        <td style="
            background-color: #ffffff;
            padding: 38px 32px;
            border-left: 2px solid #15131f;
            border-right: 2px solid #15131f;
        ">

            <div style="
                display: inline-block;
                background-color: #c8f4e4;
                border: 1px solid #15131f;
                border-radius: 20px;
                padding: 6px 12px;
                font-size: 10px;
                font-weight: bold;
                letter-spacing: 1px;
                margin-bottom: 22px;
            ">
                AUTHORIZATION RECEIVED
            </div>

            <h1 style="
                font-size: 34px;
                line-height: 1.1;
                letter-spacing: -1px;
                margin: 0 0 20px;
            ">
                Submission confirmed<span style="color:#e03a2b;">.</span>
            </h1>

            <p style="font-size: 15px; line-height: 1.7;">
                Hello,
            </p>

            <p style="
                font-size: 15px;
                line-height: 1.7;
                color: #4b4859;
            ">
                This email confirms that your participation
                authorization for <strong>{safe_participant}</strong>
                has been successfully submitted to Build Belgium.
            </p>

            <table role="presentation" width="100%"
                   cellspacing="0" cellpadding="0" border="0"
                   style="
                       background-color: #fff1b8;
                       border: 2px solid #15131f;
                       border-radius: 12px;
                       margin: 26px 0;
                   ">
                <tr>
                    <td style="padding: 20px 22px;">

                        <p style="
                            font-size: 11px;
                            font-weight: bold;
                            letter-spacing: 1px;
                            margin: 0 0 16px;
                        ">
                            SUBMISSION DETAILS
                        </p>

                        <p style="font-size: 14px; line-height: 1.8; margin: 0;">
                            <strong>Participant:</strong><br>
                            {safe_participant}
                        </p>

                        <p style="font-size: 14px; line-height: 1.8; margin: 12px 0 0;">
                            <strong>Signed by:</strong><br>
                            {safe_guardian}
                        </p>

                        <p style="font-size: 14px; line-height: 1.8; margin: 12px 0 0;">
                            <strong>Relationship:</strong><br>
                            {safe_relationship}
                        </p>

                        <p style="font-size: 14px; line-height: 1.8; margin: 12px 0 0;">
                            <strong>Agreement version:</strong><br>
                            {safe_version}
                        </p>

                        <p style="font-size: 14px; line-height: 1.8; margin: 12px 0 0;">
                            <strong>Submission date:</strong><br>
                            {safe_date}
                        </p>

                    </td>
                </tr>
            </table>

            <p style="
                font-size: 14px;
                line-height: 1.7;
                color: #4b4859;
            ">
                Your authorization has been recorded in our
                registration system. Please keep this email
                for your records.
            </p>

            <div style="
                height: 2px;
                background-color: #15131f;
                margin: 30px 0 24px;
            "></div>

            <p style="font-size: 13px; line-height: 1.7; margin: 0;">
                If you have any questions, contact us at
                <a href="mailto:contact.buildbelgium@gmail.com"
                   style="color: #3f5cff;">
                    contact.buildbelgium@gmail.com
                </a>.
            </p>

        </td>
    </tr>

    <!-- FOOTER -->
    <tr>
        <td align="center" style="
            background-color: #15131f;
            padding: 28px 20px;
        ">
            <div style="
                color: #ffcb1f;
                font-size: 23px;
                font-weight: bold;
            ">
                BUILD BELGIUM.
            </div>

            <p style="
                color: #fdfbf4;
                font-size: 12px;
                margin: 10px 0;
            ">
                A hackathon by teens, for teens.
            </p>

            <a href="https://buildbelgium.com"
               style="
                   color: #ffcb1f;
                   font-size: 11px;
                   text-decoration: none;
               ">
                buildbelgium.com
            </a>
        </td>
    </tr>

</table>

</td>
</tr>
</table>

</body>
</html>
"""

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = EMAIL
    msg["To"] = recipient

    msg.set_content(text_content)
    msg.add_alternative(html, subtype="html")

    context = ssl.create_default_context()

    with smtplib.SMTP(SMTP_SERVER, int(SMTP_PORT)) as server:
        server.ehlo()
        server.starttls(context=context)
        server.ehlo()
        server.login(SMTP_EMAIL, PASSWORD)
        server.send_message(msg)
def send_registration_email(name, email, age, school, lang, experience, friends, team, comments):
    recipient = EMAIL
    subject = "New registration"
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = EMAIL
    msg["To"] = recipient
    name = escape(name)
    email = escape(email)
    age = escape(age)
    school = escape(school)
    lang = escape(lang)
    experience = escape(experience)
    friends = escape(friends)
    team = escape(team)
    comments = escape(comments)
    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>New registration — Build Belgium</title>
    </head>

    <body style="
        margin: 0;
        padding: 30px 12px;
        background-color: #101010;
        font-family: Arial, Helvetica, sans-serif;
        color: #f5f5f5;
    ">

        <div style="
            max-width: 620px;
            margin: 0 auto;
            background-color: #181818;
            border: 1px solid #303030;
            border-radius: 12px;
            overflow: hidden;
        ">

            <!-- Header -->
            <div style="
                padding: 30px;
                border-bottom: 1px solid #303030;
            ">
                <div style="
                    font-size: 12px;
                    font-weight: bold;
                    letter-spacing: 3px;
                    color: #b8ff65;
                ">
                    BUILD BELGIUM
                </div>

                <h1 style="
                    font-size: 27px;
                    margin: 22px 0 8px;
                    color: #ffffff;
                ">
                    New registration.
                </h1>

                <p style="
                    margin: 0;
                    color: #999999;
                    font-size: 14px;
                    line-height: 1.6;
                ">
                    A new participant has submitted a registration
                    for Build Belgium.
                </p>
            </div>
            <!-- Confidentiality notice -->
<div style="
    margin: 0 30px;
    padding: 14px 16px;
    background-color: #292319;
    border: 1px solid #66502b;
    border-radius: 7px;
    color: #f0c879;
    font-size: 12px;
    line-height: 1.6;
">
    <strong style="letter-spacing: 1px;">
        CONFIDENTIAL — PERSONAL INFORMATION
    </strong>
    <br>
    This email contains personal information. Do not share it
    with anyone outside the Build Belgium organizing team.
</div>
            <!-- Applicant -->
            <div style="padding: 25px 30px;">

                <div style="
                    font-size: 11px;
                    letter-spacing: 2px;
                    color: #b8ff65;
                    font-weight: bold;
                    margin-bottom: 15px;
                ">
                    PARTICIPANT INFORMATION
                </div>

                <h2 style="
                    margin: 0 0 20px;
                    font-size: 23px;
                    color: #ffffff;
                ">
                    {name}
                </h2>

                <!-- Information rows -->
                <table style="
                    width: 100%;
                    border-collapse: collapse;
                    font-size: 14px;
                ">

                    <tr>
                        <td style="{ 'padding: 12px 0; color: #999999; border-bottom: 1px solid #303030; width: 35%;' }">
                            Email
                        </td>
                        <td style="padding: 12px 0; border-bottom: 1px solid #303030;">
                            <a href="mailto:{email}" style="color: #b8ff65; text-decoration: none;">
                                {email}
                            </a>
                        </td>
                    </tr>

                    <tr>
                        <td style="padding: 12px 0; color: #999999; border-bottom: 1px solid #303030;">
                            Age
                        </td>
                        <td style="padding: 12px 0; border-bottom: 1px solid #303030;">
                            {age}
                        </td>
                    </tr>

                    <tr>
                        <td style="padding: 12px 0; color: #999999; border-bottom: 1px solid #303030;">
                            School
                        </td>
                        <td style="padding: 12px 0; border-bottom: 1px solid #303030;">
                            {school}
                        </td>
                    </tr>
                    <tr>
                        <td style="padding: 12px 0; color: #999999; border-bottom: 1px solid #303030;">
                        Language
                        </td>
                        <td style="padding: 12px 0; border-bottom: 1px solid #303030;>
                            {lang}
                        </td>
                    <tr>
                        <td style="padding: 12px 0; color: #999999; border-bottom: 1px solid #303030;">
                            Experience
                        </td>
                        <td style="padding: 12px 0; border-bottom: 1px solid #303030;">
                            {experience}
                        </td>
                    </tr>

                    <tr>
                        <td style="padding: 12px 0; color: #999999; border-bottom: 1px solid #303030;">
                            Friends
                        </td>
                        <td style="padding: 12px 0; border-bottom: 1px solid #303030;">
                            {friends or "None specified"}
                        </td>
                    </tr>

                    <tr>
                        <td style="padding: 12px 0; color: #999999;">
                            Team
                        </td>
                        <td style="padding: 12px 0;">
                            {team or "Not specified"}
                        </td>
                    </tr>

                </table>

                <!-- Comments -->
                <div style="
                    margin-top: 30px;
                    padding: 18px;
                    background-color: #222222;
                    border-radius: 8px;
                ">
                    <div style="
                        font-size: 11px;
                        letter-spacing: 2px;
                        color: #b8ff65;
                        font-weight: bold;
                        margin-bottom: 12px;
                    ">
                        ADDITIONAL COMMENTS
                    </div>

                    <p style="
                        margin: 0;
                        color: #cccccc;
                        font-size: 14px;
                        line-height: 1.7;
                        white-space: pre-wrap;
                    ">
                        {comments or "No additional comments."}
                    </p>
                </div>

                <!-- Action -->
                <div style="margin-top: 30px; text-align: center;">
                    <a href="mailto:{email}" style="
                        display: inline-block;
                        padding: 13px 25px;
                        background-color: #b8ff65;
                        color: #101010;
                        text-decoration: none;
                        font-size: 13px;
                        font-weight: bold;
                        border-radius: 6px;
                    ">
                        CONTACT PARTICIPANT →
                    </a>
                </div>

            </div>

            <!-- Footer -->
            <div style="
                padding: 22px 30px;
                border-top: 1px solid #303030;
                background-color: #141414;
            ">
                <p style="
                    margin: 0;
                    font-size: 12px;
                    color: #777777;
                    line-height: 1.7;
                ">
                    This is an automated notification from the
                    Build Belgium registration system.
                    <br><br>
                    <a href="https://buildbelgium.com"
                       style="color: #b8ff65; text-decoration: none;">
                        buildbelgium.com
                    </a>
                </p>
            </div>

        </div>

    </body>
    </html>
    """
    msg.add_alternative(html, subtype="html")
    
    with smtplib.SMTP(SMTP_SERVER, int(SMTP_PORT)) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()

        smtp.login(SMTP_EMAIL, PASSWORD)
        smtp.send_message(msg)

def send_decision_email(name, recipient, status):
    templates = {
        "approved": {
            "subject": "You're in! — Build Belgium",
            "badge": "APPLICATION APPROVED",
            "headline": "YOU'RE IN",
            "subtitle": "WELCOME TO BUILD BELGIUM",
            "title": "Your application has been approved!",
            "message": (
                "Great news! Your application to "
                "<strong>Build Belgium</strong> has been approved. "
                "We're looking forward to welcoming you and seeing "
                "what you'll build."
            ),
            "card_title": "WHAT HAPPENS NEXT?",
            "card_message": (
                "Your place has been confirmed. Keep an eye on your "
                "inbox for further information about finishing your registration "
                "and usefull information about the event, "
                "including practical details and what to prepare."
            ),
            "color": "#c8f4e4",
            "footer": "SEE YOU AT BUILD BELGIUM."
        },

        "waitlisted": {
            "subject": "An update on your application — Build Belgium",
            "badge": "REGISTRATION UPDATE",
            "headline": "ALMOST THERE",
            "subtitle": "AN UPDATE ON YOUR APPLICATION",
            "title": "You've been placed on our waiting list.",
            "message": (
                "Thank you for applying to <strong>Build Belgium</strong>! "
                "We've received your application and placed you on our "
                "waiting list. This means we may still be able to offer "
                "you a place if one becomes available."
            ),
            "card_title": "WHAT HAPPENS NEXT?",
            "card_message": (
                "We'll contact you by email if a place becomes available. "
                "Please keep an eye on your inbox for updates."
            ),
            "color": "#fff1b8",
            "footer": "WE'LL BE IN TOUCH."
        },

        "rejected": {
            "subject": "An update on your application — Build Belgium",
            "badge": "APPLICATION UPDATE",
            "headline": "THANK YOU.",
            "subtitle": "AN UPDATE ON YOUR APPLICATION",
            "title": "An update about your registration.",
            "message": (
                "Thank you for your interest in <strong>Build Belgium</strong> "
                "and for taking the time to apply. Unfortunately, we are full and "
                "unable to offer you a place at this edition of the event."
            ),
            "card_title": "KEEP BUILDING.",
            "card_message": (
                "We appreciate your interest in technology, creativity "
                "and building things. We hope you'll keep creating, "
                "experimenting and taking on new projects."
            ),
            "color": "#f8d4d0",
            "footer": "KEEP CREATING."
        }
    }

    if status not in templates:
        raise ValueError("Invalid application status")

    email_address = parseaddr(recipient)[1]

    if (
        not email_address
        or email_address != recipient
        or "\r" in recipient
        or "\n" in recipient
    ):
        raise ValueError("Invalid recipient email address")

    template = templates[status]

    safe_name = escape(name)
    safe_headline = escape(template["headline"])
    safe_title = escape(template["title"])
    safe_message = template["message"]
    safe_card_title = escape(template["card_title"])
    safe_card_message = escape(template["card_message"])
    safe_badge = escape(template["badge"])
    safe_subtitle = escape(template["subtitle"])
    safe_footer = escape(template["footer"])

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{escape(template["subject"])}</title>
</head>

<body style="
    margin: 0;
    padding: 30px 12px;
    background-color: #fdfbf4;
    font-family: Arial, Helvetica, sans-serif;
    color: #15131f;
">

<table role="presentation" width="100%" cellspacing="0"
       cellpadding="0" border="0">
<tr>
<td align="center">

<table role="presentation" width="100%" cellspacing="0"
       cellpadding="0" border="0"
       style="max-width: 600px;">

    <!-- HEADER -->
    <tr>
        <td align="center"
            style="
                background-color: #15131f;
                padding: 28px 20px;
                border-radius: 16px 16px 0 0;
            ">

            <img
                src="https://buildbelgium.com/favicon.png"
                alt="Build Belgium logo"
                width="64"
                height="64"
                style="
                    display: block;
                    width: 64px;
                    height: 64px;
                    object-fit: contain;
                    margin: 0 auto 12px;
                    border-radius: 10px;
                "
            >

            <div style="
                color: #fdfbf4;
                font-size: 22px;
                font-weight: bold;
                letter-spacing: 1px;
            ">
                BUILD BELGIUM
            </div>

            <div style="
                color: #ffcb1f;
                font-size: 10px;
                letter-spacing: 2px;
                margin-top: 8px;
            ">
                A HACKATHON BY TEENS, FOR TEENS
            </div>

        </td>
    </tr>

    <!-- MAIN CONTENT -->
    <tr>
        <td style="
            background-color: #ffffff;
            padding: 38px 32px;
            border-left: 2px solid #15131f;
            border-right: 2px solid #15131f;
        ">

            <div style="
                display: inline-block;
                background-color: {template["color"]};
                border: 1px solid #15131f;
                border-radius: 20px;
                padding: 6px 12px;
                font-size: 10px;
                font-weight: bold;
                letter-spacing: 1px;
                margin-bottom: 22px;
            ">
                {safe_badge}
            </div>

            <h1 style="
                font-size: 42px;
                line-height: 1;
                letter-spacing: -2px;
                margin: 0 0 12px;
                color: #15131f;
            ">
                {safe_headline}<span style="color:#e03a2b;">.</span>
            </h1>

            <p style="
                font-size: 11px;
                letter-spacing: 2px;
                color: #4b4859;
                margin: 0 0 30px;
            ">
                {safe_subtitle}
            </p>

            <div style="
                height: 2px;
                background-color: #15131f;
                margin-bottom: 28px;
            "></div>

            <h2 style="
                font-size: 25px;
                letter-spacing: -1px;
                margin: 0 0 18px;
            ">
                {safe_title}
            </h2>

            <p style="
                font-size: 15px;
                line-height: 1.7;
                margin: 0 0 18px;
            ">
                Hi {safe_name},
            </p>

            <p style="
                font-size: 15px;
                line-height: 1.7;
                color: #4b4859;
                margin: 0 0 26px;
            ">
                {safe_message}
            </p>

            <!-- INFORMATION CARD -->
            <table role="presentation" width="100%"
                   cellspacing="0" cellpadding="0" border="0"
                   style="
                       background-color: {template["color"]};
                       border: 2px solid #15131f;
                       border-radius: 12px;
                       margin-bottom: 28px;
                   ">
                <tr>
                    <td style="padding: 20px 22px;">

                        <p style="
                            font-size: 11px;
                            font-weight: bold;
                            letter-spacing: 1px;
                            margin: 0 0 10px;
                        ">
                            {safe_card_title}
                        </p>

                        <p style="
                            font-size: 15px;
                            line-height: 1.6;
                            margin: 0;
                        ">
                            {safe_card_message}
                        </p>

                    </td>
                </tr>
            </table>

            <div style="
                height: 2px;
                background-color: #15131f;
                margin: 30px 0 24px;
            "></div>

            <p style="
                font-size: 13px;
                line-height: 1.7;
                margin: 0;
            ">
                If you have any questions, feel free to contact us at
                <a href="mailto:contact@buildbelgium.com"
                   style="color:#3f5cff;">
                    contact@buildbelgium.com
                </a>.
            </p>

        </td>
    </tr>

    <!-- FOOTER -->
    <tr>
        <td align="center" style="
            background-color: #15131f;
            padding: 28px 20px;
            border-radius: 0 0 16px 16px;
        ">

            <div style="
                color: #ffcb1f;
                font-size: 23px;
                font-weight: bold;
                letter-spacing: -1px;
            ">
                BUILD BELGIUM.
            </div>

            <p style="
                color: #fdfbf4;
                font-size: 12px;
                margin: 10px 0;
            ">
                A hackathon by teens, for teens.
            </p>

            <a href="https://buildbelgium.com"
               style="
                   color: #ffcb1f;
                   font-size: 11px;
                   text-decoration: none;
               ">
                buildbelgium.com
            </a>

            <p style="
                color: #aaa5b7;
                font-size: 10px;
                margin: 20px 0 0;
            ">
                © 2026 Build Belgium. All rights reserved.
            </p>

        </td>
    </tr>

</table>

</td>
</tr>
</table>

</body>
</html>"""

    text_messages = {
        "approved": (
            f"Hi {name},\n\n"
            "Great news! Your Build Belgium application has been approved.\n\n"
            "Keep an eye on your inbox for further event information.\n\n"
            "See you at Build Belgium!"
        ),
        "waitlisted": (
            f"Hi {name},\n\n"
            "Your Build Belgium application has been placed on our waiting list.\n\n"
            "We'll contact you if a place becomes available."
        ),
        "rejected": (
            f"Hi {name},\n\n"
            "Thank you for applying to Build Belgium. Unfortunately, "
            "we are unable to offer you a place at this edition.\n\n"
            "We hope you'll keep creating and building!"
        )
    }

    msg = EmailMessage()
    msg["Subject"] = template["subject"]
    msg["From"] = EMAIL
    msg["To"] = recipient

    msg.set_content(text_messages[status])
    msg.add_alternative(html, subtype="html")

    context = ssl.create_default_context()

    with smtplib.SMTP(SMTP_SERVER, int(SMTP_PORT)) as server:
        server.ehlo()
        server.starttls(context=context)
        server.ehlo()
        server.login(SMTP_EMAIL, PASSWORD)
        server.send_message(msg)