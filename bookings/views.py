import hashlib
import hmac
import json
import uuid

from django.conf import settings
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Booking, NotificationLog, Service
from .serializers import BookingSerializer, ServiceSerializer
from .tasks import dispatch_post_payment_notifications


def ensure_default_services():
    if not Service.objects.exists():
        Service.objects.bulk_create([
            Service(name="Skin Consultation", duration_minutes=30, price_inr=500, description="Initial clinic checkup and personalized plan."),
            Service(name="Tax & GST Filing Review", duration_minutes=45, price_inr=1200, description="Review invoices, deductions, and compliance."),
            Service(name="1:1 Backend Architecture Audit", duration_minutes=60, price_inr=2500, description="Django, PostgreSQL, and API scaling review."),
        ])


def home(request):
    ensure_default_services()
    services = Service.objects.all()
    recent_bookings = Booking.objects.select_related("service")[:6]
    return render(request, "home.html", {"services": services, "recent_bookings": recent_bookings})


@require_POST
def create_booking_web(request):
    ensure_default_services()
    service = get_object_or_404(Service, id=request.POST.get("service_id"))
    order_id = f"order_demo_{uuid.uuid4().hex[:10].upper()}"
    booking = Booking.objects.create(
        service=service,
        client_name=request.POST.get("client_name", "").strip(),
        client_email=request.POST.get("client_email", "").strip(),
        client_phone=request.POST.get("client_phone", "").strip(),
        booking_date=request.POST.get("booking_date"),
        time_slot=request.POST.get("time_slot", "10:30 AM"),
        amount_inr=service.price_inr,
        razorpay_order_id=order_id,
    )
    return redirect("booking_detail", booking_id=booking.id)


def booking_detail(request, booking_id: int):
    booking = get_object_or_404(Booking.objects.select_related("service"), id=booking_id)
    logs = booking.logs.all()
    return render(request, "booking_detail.html", {"booking": booking, "logs": logs})


@require_POST
def simulate_payment(request, booking_id: int):
    booking = get_object_or_404(Booking, id=booking_id)
    if booking.status != "confirmed":
        payment_id = f"pay_demo_{uuid.uuid4().hex[:10].upper()}"
        booking.razorpay_payment_id = payment_id
        booking.status = "confirmed"
        booking.save(update_fields=["razorpay_payment_id", "status"])
        NotificationLog.objects.create(
            booking=booking,
            channel="webhook",
            status="simulated",
            recipient="razorpay_webhook",
            message=f"Payment captured (INR {booking.amount_inr}) · Order: {booking.razorpay_order_id} · Payment ID: {payment_id}",
        )
        dispatch_post_payment_notifications.delay(booking.id)
    return redirect("booking_detail", booking_id=booking.id)


# -------- REST API & Webhook --------

@api_view(["GET"])
def api_services(request):
    ensure_default_services()
    return Response(ServiceSerializer(Service.objects.all(), many=True).data)


@api_view(["GET", "POST"])
def api_bookings(request):
    if request.method == "GET":
        qs = Booking.objects.select_related("service").all()
        return Response(BookingSerializer(qs, many=True).data)

    serializer = BookingSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    service = serializer.validated_data["service"]
    booking = serializer.save(
        amount_inr=service.price_inr,
        razorpay_order_id=f"order_demo_{uuid.uuid4().hex[:10].upper()}",
    )
    return Response(BookingSerializer(booking).data, status=status.HTTP_201_CREATED)


def verify_razorpay_signature(body: bytes, signature: str, secret: str) -> bool:
    expected = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature or "")


@csrf_exempt
@require_POST
def razorpay_webhook(request):
    signature = request.headers.get("X-Razorpay-Signature", "")
    if not verify_razorpay_signature(request.body, signature, settings.RAZORPAY_WEBHOOK_SECRET):
        return HttpResponseBadRequest("Invalid Razorpay signature")

    try:
        payload = json.loads(request.body.decode("utf-8"))
        payment_entity = payload["payload"]["payment"]["entity"]
        order_id = payment_entity["order_id"]
        payment_id = payment_entity["id"]
    except (KeyError, ValueError, TypeError):
        return HttpResponseBadRequest("Malformed webhook payload")

    booking = get_object_or_404(Booking, razorpay_order_id=order_id)
    if booking.status != "confirmed":
        booking.razorpay_payment_id = payment_id
        booking.status = "confirmed"
        booking.save(update_fields=["razorpay_payment_id", "status"])
        NotificationLog.objects.create(
            booking=booking,
            channel="webhook",
            status="sent",
            recipient="razorpay_webhook",
            message=f"HMAC-SHA256 verified webhook · Payment ID: {payment_id}",
        )
        dispatch_post_payment_notifications.delay(booking.id)

    return Response({"ok": True, "booking_id": booking.id})
