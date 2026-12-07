# Build Belgium
 
> A hackathon by teens, for teens.
 
Source code for the **Build Belgium** website: the public site for a student-organised hackathon taking place in Belgium on **6–7 March 2027** (first edition). The site is a small [Flask](https://flask.palletsprojects.com/) application that serves the public pages, a contact form that forwards messages by email, and a password-protected portal for sending official emails.
 
- Website: https://buildbelgium.com
- Repository: https://github.com/St-John-s-Hack-Club/Build-Belgium
 
---
 
## Table of contents
 
- [Build Belgium](#build-belgium)
  - [Table of contents](#table-of-contents)
  - [About the project](#about-the-project)
  - [Features](#features)
  - [Tech stack](#tech-stack)
  - [Project structure](#project-structure)
  - [Getting started](#getting-started)
    - [Prerequisites](#prerequisites)
    - [Installation](#installation)
  - [Configuration](#configuration)
  - [Routes](#routes)
  - [How it works](#how-it-works)
    - [Page rendering](#page-rendering)
    - [Contact form](#contact-form)
    - [Access portal and session handling](#access-portal-and-session-handling)
    - [Email composer](#email-composer)
  - [Security notes](#security-notes)
  - [Contributing](#contributing)
  - [License and author](#license-and-author)
  - [Contact](#contact)
  - [If you want to donate](#if-you-want-to-donate)
 
---
 
## About the project
 
Build Belgium is a hackathon organised by teenagers, for teenagers (ages 13–18). Participation is free and the event is non-profit. No programming experience is required: the goal is to give young people the space, time and community to build something together, whether that is software, hardware, design or a game.
 
The website's identity is deliberately student-built, colourful and energetic, rather than a corporate startup look. The current pages are placeholders that will be refined as the event takes shape.
 
## Features
 
- **Public pages:** landing page, "The idea" (about), FAQ, contact, sign-up preview and privacy policy.
- **Contact form (`/note`):** visitors send a message, which is emailed to the organisers as a styled HTML email (with a plain-text fallback) and a `Reply-To` set to the visitor.
- **Sign-up preview (`/signup`):** the registration form is displayed but disabled (`<fieldset disabled>`) until registration opens.
- **Restricted email portal (`/access` → `/mail-sending`):** organisers authenticate with a shared access code, then compose and send HTML emails from the official address.
- **Custom error pages:** one shared template covers 400, 401, 403, 404, 405, 408, 413, 429, 500, 502, 503 and 504, plus a dedicated `418 I'm a Teapot` page (`/teapot`).
- **SEO basics:** `robots.txt` and `sitemap.xml` are served from the site root.
- **Responsive navigation:** a small vanilla-JS menu toggle for mobile.
 
## Tech stack
 
| Layer | Technology |
|---|---|
| Backend | Python, Flask (`>=3.0,<4.0`) |
| Templating | Jinja2 (template inheritance from `base.html`) |
| Email | `smtplib` with STARTTLS, `email.message.EmailMessage` |
| Configuration | `.env` file loaded with `python-dotenv` |
| Frontend | Hand-written CSS, vanilla JavaScript, Google Fonts (Space Grotesk, DM Mono) |
| Analytics | Vercel Analytics and Speed Insights scripts (referenced in `base.html`) |
 
## Project structure
 
Flask expects templates in `templates/` and static files in `static/`. Based on the paths used in the code, the layout is:
 
```
.
├── app.py                 # Flask app: routes, session config, error handlers
├── email_sender.py        # SMTP helpers: contact-form email and generic email
├── requirements.txt       # Python dependencies
├── .env                   # Secrets and SMTP settings (never commit this)
├── static/
│   ├── css/
│   │   └── style.css      # Site-wide styles
│   ├── js/
│   │   └── main.js        # Mobile menu toggle
│   ├── robots.txt
│   └── sitemap.xml
└── templates/
    ├── base.html          # Layout: header, nav, footer, announcement bar
    ├── index.html         # Landing page
    ├── about.html         # "The idea"
    ├── faq.html           # FAQ
    ├── contact.html       # Contact information
    ├── note.html          # Contact form (with its own inline styles)
    ├── signup.html        # Disabled registration preview
    ├── RGPD.html          # Privacy policy (served at /privacy)
    ├── access.html        # Access-code login (standalone page)
    ├── mail-sending.html  # Email composer for authorised organisers
    ├── admin.html         # Admin dashboard (not yet wired up, see roadmap)
    ├── error.html         # Generic error page
    └── 418.html           # Teapot page
```
 
## Getting started
 
### Prerequisites
 
- Python 3.10 or newer
- An SMTP account (for example a Gmail account with an app password) if you want the contact form and email portal to work
 
### Installation
 
```bash
# 1. Clone the repository
git clone https://github.com/St-John-s-Hack-Club/Build-Belgium.git
cd Build-Belgium
 
# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
 
# 3. Install dependencies
pip install -r requirements.txt
pip install python-dotenv       # see the note below
 
# 4. Create your .env file (see Configuration)
 
# 5. Run the development server
python app.py
```
 
The site is then available at http://127.0.0.1:5000.
 
> **Note on dependencies:** `requirements.txt` currently lists `dotenv`, but the code imports `from dotenv import load_dotenv`, which is provided by the **`python-dotenv`** package. If installation or the import fails, replace `dotenv>=0.9` with `python-dotenv` in `requirements.txt`.
 
> **Note on local HTTPS:** `SESSION_COOKIE_SECURE` is set to `True`, so browsers will not store the session cookie over plain `http://`. On `localhost` most modern browsers make an exception, but if the access portal logs you out immediately during local testing, this is the reason. Serve over HTTPS or temporarily disable the flag in development.
 
## Configuration
 
All secrets and environment-specific values come from a `.env` file in the project root. Do not commit it.
 
```env
# Flask
SECRET_KEY=replace-with-a-long-random-string
DEBUG=                      # leave empty in production
 
# Access portal
MAIL_ACCESS_CODE=replace-with-the-shared-organiser-code
 
# SMTP (used by email_sender.py)
SMTP_SERVER=smtp.example.com
SMTP_PORT=587
SMTP_EMAIL=login-for-the-smtp-account
SMTP_PASSWORD=password-or-app-password
EMAIL=address-emails-are-sent-from-and-contact-messages-are-sent-to
```
 
| Variable | Used by | Purpose |
|---|---|---|
| `SECRET_KEY` | `app.py` | Signs session cookies. Use a long random value, e.g. `python -c "import secrets; print(secrets.token_hex(32))"`. |
| `DEBUG` | `app.py` | Enables Flask debug mode. See the note below. |
| `MAIL_ACCESS_CODE` | `app.py` | Shared code that unlocks `/mail-sending`. |
| `SMTP_SERVER` / `SMTP_PORT` | `email_sender.py` | SMTP host and port (STARTTLS, typically 587). |
| `SMTP_EMAIL` / `SMTP_PASSWORD` | `email_sender.py` | SMTP login credentials. |
| `EMAIL` | `email_sender.py` | Sender address, and the inbox that receives contact-form messages. |
 
> **Important about `DEBUG`:** `os.getenv("DEBUG", False)` returns a *string* when the variable is set, so any non-empty value (even `DEBUG=false`) is truthy and turns debug mode **on**. Leave the variable unset or empty in production.
 
## Routes
 
| Route | Methods | Description |
|---|---|---|
| `/` | GET | Landing page |
| `/about` | GET | The idea |
| `/faq` | GET | Frequently asked questions |
| `/contact` | GET | Contact information |
| `/note` | GET, POST | Contact form; POST sends the email and redirects back with a flash message |
| `/signup` | GET | Registration preview (currently closed) |
| `/privacy` | GET | Privacy policy (renders `RGPD.html`) |
| `/access` | GET, POST | Access-code login for organisers |
| `/mail-sending` | GET, POST | Email composer; requires an authorised session, otherwise returns 401 |
| `/logout` | GET | Clears the session |
| `/teapot` | GET | Returns HTTP 418 |
| `/robots.txt`, `/sitemap.xml` | GET | Served from the `static/` folder |
 
## How it works
 
### Page rendering
 
Every page extends `base.html`, which provides the announcement bar (first edition, 06/03/2027 – 07/03/2027), header and navigation, footer and the shared CSS/JS. Each route passes a `page` variable so the navigation can highlight the active link. `access.html` is the one exception: it is a standalone page with its own inline styles, because it belongs to the internal portal rather than the public site.
 
### Contact form
 
1. The visitor submits `/note`.
2. `email_sender.send_new_message()` HTML-escapes every field with `html.escape` (to prevent HTML injection into the email), builds a multipart message (plain text plus styled HTML) and sets `Reply-To` to the visitor's address.
3. The message is sent through the configured SMTP server using STARTTLS, and the visitor sees a confirmation message promising a reply within two business days.
 
### Access portal and session handling
 
1. The organiser submits the access code at `/access`.
2. The code is compared with `MAIL_ACCESS_CODE` using `hmac.compare_digest`, which runs in constant time and avoids timing attacks.
3. On success the session is cleared (to prevent session fixation), `mail_authorized` is set, and the session is made permanent with a 2-hour lifetime.
4. Session cookies are `HttpOnly`, `Secure` and `SameSite=Lax`.
 
### Email composer
 
`/mail-sending` accepts a recipient, a subject and an HTML body, then calls `email_sender.send_gen_email()`. The HTML body is intentionally **not** escaped, since the organiser is expected to write HTML. This is why the route is gated behind the access code.
 
## Security notes
 
- Keep `.env` out of version control (add it to `.gitignore`).
- Choose a strong, unique `MAIL_ACCESS_CODE` and rotate it when team members change, since it is shared by all organisers.
- Use an SMTP app password rather than a personal account password.
- Always run with `DEBUG` unset in production, because Flask's debugger allows code execution.
- The privacy policy (`/privacy`) is linked from the contact form. If the event involves minors and parental authorisation, keep it accurate and up to date with what the site actually collects.
 
## Contributing
 
Contributions, bug reports and ideas are welcome, in the spirit of the project: *curiosity beats experience*.
 
1. Fork the repository and create a branch (`git checkout -b feature/my-idea`).
2. Make your changes and test them locally.
3. Open a pull request describing what you changed and why.
 
 
## License and author
 
The code is released under an **open source license**. See the `LICENSE` file in the repository for the full terms.
 
**Author:** Merlin Van Cranem
**GitHub:** [@Lenchanteu](https://github.com/Lenchanteu)
 
Built by teens, with a bit of help from AI.
 
## Contact
 
- Email: contact.buildbelgium@gmail.com
- Contact form: https://buildbelgium.com/note
- Hack Club members: the `#build-belgium` channel on Slack
 
Please avoid contacting us through social media, as those messages are rarely checked.
 
## If you want to donate
 
Build Belgium is **free for every participant** and entirely **non-profit**. The organisers do not get paid, so any support goes towards making the event possible for more teenagers.
 
If you would like to contribute, you can:
 
- **Donate:** `https://hcb.hackclub.com/donations/start/build-belgium`
- **Sponsor or offer a venue, equipment or mentoring:** get in touch at contact.buildbelgium@gmail.com. We would love to hear from you.
- **Spread the word:** share Build Belgium with a teenager who likes to make things.
 
Thank you for helping young makers build something real. ✳
 