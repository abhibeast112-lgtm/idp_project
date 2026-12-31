"""Give an existing account admin rights:  python -m scripts.make_admin someone@example.com"""

import sys

from sqlalchemy import select

from app.db import SessionLocal
from app.models import User


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m scripts.make_admin <email>")
    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.email == sys.argv[1].lower()))
        if user is None:
            raise SystemExit("No account with that email. Sign up on the site first.")
        user.role = "admin"
        session.commit()
    print(f"{sys.argv[1]} is now an admin.")


if __name__ == "__main__":
    main()
