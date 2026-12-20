# Deploying

Two pieces: a FastAPI service on Render and a static frontend on Vercel. Both
free tier.

## Before you start

The old `cat-prep-platform-mu.vercel.app` returned 404 because the repository
root was deployed instead of `frontend/`. Setting the root directory is the
whole fix for that half.

## 1. Database

Create a Postgres database on Neon and copy the **pooled** connection string.

## 2. Backend on Render

New Blueprint, pointed at this repository. `backend/render.yaml` carries the
build and start commands, the health check, and the full variable list.

Set these in the dashboard:

| Variable | Value |
| --- | --- |
| `DATABASE_URL` | Neon pooled connection string |
| `GEMINI_API_KEYS` | One or more keys from Google AI Studio, comma-separated |
| `SECRET_KEY` | Generate one. Any long random string |
| `FRONTEND_ORIGIN` | The Vercel URL from step 4, no trailing slash |
| `BACKEND_URL` | This service's own Render URL |

Migrations run during the build (`alembic upgrade head`), so a broken
migration fails the deploy rather than a request.

**Leave unset unless you want the feature:** `BREVO_API_KEY`,
`BREVO_SENDER_EMAIL` (OTP and reminder mail), `GOOGLE_CLIENT_ID` (Google
sign-in), `LANGFUSE_*` (tracing). The service boots without them and those
three features report themselves unconfigured.

**Never set `ENABLE_DEV_LOGIN` on a public deployment.** `/auth/dev-login`
issues a valid token to anyone who calls it, with no credentials. It is
disabled by default and returns 404; it exists for local work only.

## 3. Seed the database

Render's free tier has no shell, so run these locally against the Neon URL.

```bash
cd backend
source venv/bin/activate

export DATABASE_URL="<neon connection string>"

# Past-paper question banks — without these a mock test has nothing to draw on.
python -m app.scripts.seed_cat_questions
python -m app.scripts.seed_cat_pyq_2020_varc
python -m app.scripts.seed_cat_pyq_2021_varc
python -m app.scripts.seed_cat_pyq_2021_dilr
python -m app.scripts.seed_cat_pyq_2022_varc
python -m app.scripts.seed_cat_pyq_2022_dilr
python -m app.scripts.seed_cat_pyq_2023_varc
python -m app.scripts.seed_cat_pyq_2023_dilr

# The public demo account.
DEMO_PASSWORD="<something publishable>" python -m app.scripts.seed_demo_user
```

The demo account has to be seeded rather than signed up for: signup sends an
email OTP and login rejects unverified accounts, so with mail disabled there
is no route to a working account. The script writes one already verified.

## 4. Frontend on Vercel

New project from this repository.

| Setting | Value |
| --- | --- |
| Root directory | `frontend` |
| Build command | `npm run build` |
| Output directory | `dist` |

Point its API base at the Render URL, then come back and set `FRONTEND_ORIGIN`
on the backend to the Vercel URL. CORS needs both sides to agree.

## 5. Check it

```bash
curl -s https://<render-url>/health                      # expect 200
curl -s -o /dev/null -w '%{http_code}\n' -X POST \
     https://<render-url>/auth/dev-login                 # expect 404
```

Then, in a private window on a phone: log in with the demo account, start a
mock test, and confirm real seeded questions appear rather than an empty set.

## The sleep

Free Render services sleep after 15 minutes idle and take roughly 50 seconds
to wake. The case-study page on the portfolio site says so, so a visitor does
not mistake the wait for a broken site. Keeping one service permanently awake
costs about 730 instance-hours a month against a 750-hour allowance — enough
for one service, not two.
