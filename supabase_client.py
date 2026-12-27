
import os

from dotenv import load_dotenv
from supabase import create_client

load_dotenv(".env")

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_PUBLISHABLE_KEY = os.getenv("SUPABASE_PUBLISHABLE_KEY")
SUPABASE_SECRET_KEY = os.getenv("SUPABASE_SECRET_KEY")

if not all([
    SUPABASE_URL,
    SUPABASE_PUBLISHABLE_KEY,
    SUPABASE_SECRET_KEY
]):
    raise RuntimeError("Missing Supabase environment variables")


# Participant-facing operations.
# Create a fresh client when needed for an individual request.
def create_user_client():
    return create_client(
        SUPABASE_URL,
        SUPABASE_PUBLISHABLE_KEY
    )


# Trusted backend operations.
# NEVER expose this client or its key to the browser.
supabase_admin = create_client(
    SUPABASE_URL,
    SUPABASE_SECRET_KEY
)
