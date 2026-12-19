"""Give an account the admin role: python make_admin.py someone@example.com
Creates the account if needed and asks for its password."""
import getpass
import os
import sys

from firebase_admin import auth

from app.firebase import init_firebase

if len(sys.argv) != 2:
    sys.exit(__doc__)
init_firebase()
email = sys.argv[1]
try:
    user = auth.get_user_by_email(email)
except auth.UserNotFoundError:
    user = auth.create_user(email=email, password=os.getenv("ADMIN_PASSWORD") or getpass.getpass("New password: "))
auth.set_custom_user_claims(user.uid, {"admin": True})
print(f"{email} is now an admin. Sign out and in again if already signed in.")
