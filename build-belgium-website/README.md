# Build Belgium

A Flask starter website for **Build Belgium — a hackathon by teens for teens**.

## Requirements
- Python 3.10+
- pip

## Run locally

```bash
# Windows
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
py app.py
```

```bash
# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000.

## Current pages
- `/` — landing page
- `/about` — mission and event idea
- `/faq` — initial FAQ
- `/contact` — contact placeholder

## Before deployment
- Replace the placeholder contact details.
- Confirm the exact event date, venue, age range, registration process and participation cost before publishing those details.
- Set a strong `SECRET_KEY` using an environment variable.
- Turn off Flask debug mode.
- Add a privacy notice and an appropriate data-handling process before collecting participant information.

## Next development step
Add registration only after the event's age requirements, consent process, privacy approach and organiser workflow are agreed.
