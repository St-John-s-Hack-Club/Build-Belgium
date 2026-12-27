
from supabase_client import supabase_admin

try:
    response = (
        supabase_admin
        .table("registrations")
        .select("user_id")
        .limit(1)
        .execute()
    )

    print("Successfully connected to Supabase!")
    print("Database query executed successfully.")

except Exception as error:
    print("Supabase connection failed:")
    print(error)
