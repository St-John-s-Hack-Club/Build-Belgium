from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

class Config:
    SECRET_KEY = "replace-this-with-a-random-secret-before-deployment"
    # Database configuration can be added here when registration is implemented.
