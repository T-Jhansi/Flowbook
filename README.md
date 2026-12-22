# FlowBook — Booking, Razorpay & WhatsApp Automation

A runnable Django + DRF + Celery + Redis booking portal with **HMAC-SHA256 Razorpay webhook verification** and automated **Email, SMS, and WhatsApp notification tasks** (Twilio). Runs out of the box locally with SQLite, Celery eager mode, and simulated payment/messaging logs—zero paid API keys required.

## Stack
- **Backend:** Python 3.12, Django 5, Django REST Framework
- **Async Tasks:** Celery + Redis (defaults to `CELERY_TASK_ALWAYS_EAGER=True` locally)
- **Database:** SQLite (local default) or PostgreSQL (Docker Compose)
- **Payments:** Razorpay HMAC-SHA256 webhook verification + mock test checkout
- **Messaging:** Twilio WhatsApp/SMS tasks + Django console email backend
- **Frontend:** Django Templates + Tailwind CSS

## Quick Start (Local, 2 minutes)

```bash
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver
```

Open `http://127.0.0.1:8000`, create a booking, click **Simulate Successful Payment**, and watch the Booking Status page record the verified payment and automated Email / SMS / WhatsApp dispatch log.

## Run Full Stack (PostgreSQL + Redis + Celery Worker)

```bash
docker compose up --build
```

## REST API Endpoints
- `GET /api/services/` — List bookable services
- `GET /api/bookings/` — List bookings
- `POST /api/bookings/` — Create a new booking
- `POST /api/webhooks/razorpay/` — Verify `X-Razorpay-Signature` HMAC-SHA256 webhook and trigger async Celery notifications

## Keep Your Work Separate
Use only your personal laptop, personal GitHub repo, and personal Razorpay/Twilio test credentials.
