"""Create the pre-verified demo account used by the public deployment.

Signup cannot be used for this. Signup issues an email OTP and login rejects
any account that is not verified, so on a deployment without Brevo configured
there is no path to a usable account at all — including this one. Writing the
user directly, already verified, is the honest way round that.

Run it locally against the deployed database rather than on the host, because
Render's free tier has no shell:

    DATABASE_URL="<neon connection string>" \
    DEMO_PASSWORD="<something you are happy to publish>" \
    python -m app.scripts.seed_demo_user

Idempotent: running it again resets the password and re-verifies the account
rather than failing or creating a duplicate.

The credentials this prints are meant to be published on the case-study page.
Treat this account as fully public — do not reuse the password anywhere, and
do not grant it anything an anonymous visitor should not have.
"""

import os
import sys

from app.database.database import SessionLocal
from app.models.user import User
from app.utils.security import hash_password

DEMO_EMAIL = os.environ.get("DEMO_EMAIL", "demo@catprep.example")
DEMO_USERNAME = os.environ.get("DEMO_USERNAME", "Demo Student")
DEMO_PASSWORD = os.environ.get("DEMO_PASSWORD")

# A background makes onboarding calibration do something visible on first
# login, instead of the dashboard opening in an uncalibrated state.
DEMO_BACKGROUND = os.environ.get("DEMO_BACKGROUND", "engineering")


def main() -> None:
    if not DEMO_PASSWORD:
        sys.exit(
            "DEMO_PASSWORD is not set. Choose one deliberately — it goes on a "
            "public page, so it must not be a password you use anywhere else."
        )

    if len(DEMO_PASSWORD) < 8:
        sys.exit("DEMO_PASSWORD must be at least 8 characters.")

    session = SessionLocal()
    try:
        user = session.query(User).filter(User.email == DEMO_EMAIL).first()
        created = user is None

        if user is None:
            user = User(email=DEMO_EMAIL, username=DEMO_USERNAME)
            session.add(user)

        user.hashed_password = hash_password(DEMO_PASSWORD)
        user.username = DEMO_USERNAME
        user.auth_provider = "local"
        user.is_verified = True

        # Clear any pending OTP state so a re-run cannot leave the account in
        # a half-verified condition.
        user.email_verification_otp_hash = None
        user.email_verification_otp_expires_at = None
        user.password_reset_otp_hash = None
        user.password_reset_otp_expires_at = None

        # Demo traffic should never generate mail, even if Brevo is added later.
        user.email_opt_out = True

        if created and not user.cat_academic_background:
            user.cat_academic_background = DEMO_BACKGROUND

        session.commit()
        session.refresh(user)
    finally:
        session.close()

    print(f"{'Created' if created else 'Updated'} demo account")
    print(f"  email:    {DEMO_EMAIL}")
    print(f"  password: {DEMO_PASSWORD}")
    print(f"  verified: {user.is_verified}")
    print("\nPut these on the case-study page. They are public by design.")


if __name__ == "__main__":
    main()
