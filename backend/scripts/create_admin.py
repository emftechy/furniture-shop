"""Create an admin user, or promote an existing user to admin.

Run from the project root:  python -m scripts.create_admin you@example.com
The password is typed at a hidden prompt, so it never appears in your shell history.
"""
import argparse
import getpass
import sys

from sqlalchemy import select

from app import models  # noqa: F401
from app.database import Base, SessionLocal, engine
from app.models import User
from app.security import hash_password


def main() -> None:
    parser = argparse.ArgumentParser(description="Create or promote an admin user")
    parser.add_argument("email")
    parser.add_argument("--name", default="Store Admin")
    args = parser.parse_args()
    email = args.email.lower()

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))
        if user:
            user.is_admin = True
            db.commit()
            print(f"{email} already existed and is now an admin.")
            return

        password = getpass.getpass("Password (8 to 64 characters): ")
        if len(password) < 8 or len(password.encode("utf-8")) > 72:
            sys.exit("Password must be at least 8 characters and no more than 72 bytes.")
        if password != getpass.getpass("Repeat password: "):
            sys.exit("Passwords did not match.")

        db.add(User(email=email, full_name=args.name, hashed_password=hash_password(password), is_admin=True))
        db.commit()
        print(f"Admin user {email} created.")


if __name__ == "__main__":
    main()
