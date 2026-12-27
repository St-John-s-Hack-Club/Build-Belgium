#------------IMPORTS------------
import smtplib
import os
from email.message import EmailMessage
from dotenv import load_dotenv
from html import escape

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
    