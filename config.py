from pathlib import Path
from dotenv import load_dotenv
import os

BASE_DIR = Path(__file__).resolve().parent

class Config:
    load_dotenv(".env")
    SECRET_KEY = os.getenv("SECRET_KEY")
    # Database configuration can be added here when registration is implemented.
