from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from .models import Booking, NotificationLog


@shared_task(bind=True, max_retries=3)
def send_email_confirmation(self, booking_id: int):
    booking = Booking.objects.select_related("service").get(id=booking_id)
    subject = f"Booking Confirmed — {booking.service.name}"
    body = (
        f"Hi {booking.client_name},\n\n"
        f"Your booking for {booking.service.name} on {booking.booking_date} at {booking.time_slot} IST is confirmed.\n"
        f"Amount paid: INR {booking.amount_inr} (Payment ID: {booking.razorpay_payment_id}).\n\n"
        f"Thank you!"
    )
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [booking.client_email], fail_silently=False)
        status = "sent" if "console" not in settings.EMAIL_BACKEND else "simulated"
        NotificationLog.objects.create(
            booking=booking,
            channel="email",
            status=status,
            recipient=booking.client_email,
            message=f"Subject: {subject} — dispatched to {booking.client_email}.",
        )
    except Exception as exc:
        NotificationLog.objects.create(
            booking=booking,
            channel="email",
            status="failed",
            recipient=booking.client_email,
            message=str(exc),
        )
        raise self.retry(exc=exc, countdown=30)


@shared_task(bind=True, max_retries=3)
def send_whatsapp_confirmation(self, booking_id: int):
    booking = Booking.objects.select_related("service").get(id=booking_id)
    message = (
        f"Hi {booking.client_name}, your {booking.service.name} slot on "
        f"{booking.booking_date} at {booking.time_slot} IST is confirmed! "
        f"Payment ID: {booking.razorpay_payment_id}"
    )

    if not (settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN):
        NotificationLog.objects.create(
            booking=booking,
            channel="whatsapp",
            status="simulated",
            recipient=booking.client_phone,
            message=message,
        )
        return "simulated"

    try:
        from twilio.rest import Client
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        to_number = booking.client_phone if booking.client_phone.startswith("whatsapp:") else f"whatsapp:{booking.client_phone}"
        client.messages.create(body=message, from_=settings.TWILIO_WHATSAPP_FROM, to=to_number)
        NotificationLog.objects.create(
            booking=booking,
            channel="whatsapp",
            status="sent",
            recipient=booking.client_phone,
            message=message,
        )
        return "sent"
    except Exception as exc:
        NotificationLog.objects.create(
            booking=booking,
            channel="whatsapp",
            status="failed",
            recipient=booking.client_phone,
            message=str(exc),
        )
        raise self.retry(exc=exc, countdown=30)


@shared_task
def dispatch_post_payment_notifications(booking_id: int):
    send_email_confirmation.delay(booking_id)
    send_whatsapp_confirmation.delay(booking_id)
