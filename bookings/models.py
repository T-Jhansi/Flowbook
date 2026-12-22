from django.db import models


class Service(models.Model):
    name = models.CharField(max_length=120)
    duration_minutes = models.PositiveIntegerField(default=30)
    price_inr = models.PositiveIntegerField()
    description = models.TextField(blank=True)

    def __str__(self):
        return f"{self.name} (₹{self.price_inr})"


class Booking(models.Model):
    STATUS_CHOICES = [
        ("pending_payment", "Pending Payment"),
        ("confirmed", "Confirmed"),
        ("cancelled", "Cancelled"),
    ]

    service = models.ForeignKey(Service, on_delete=models.PROTECT, related_name="bookings")
    client_name = models.CharField(max_length=120)
    client_email = models.EmailField()
    client_phone = models.CharField(max_length=24)
    booking_date = models.DateField()
    time_slot = models.CharField(max_length=20)
    amount_inr = models.PositiveIntegerField()
    razorpay_order_id = models.CharField(max_length=80, blank=True)
    razorpay_payment_id = models.CharField(max_length=80, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending_payment")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Booking #{self.id} — {self.client_name} ({self.status})"


class NotificationLog(models.Model):
    CHANNEL_CHOICES = [
        ("webhook", "Razorpay Webhook"),
        ("email", "Email"),
        ("whatsapp", "WhatsApp"),
        ("sms", "SMS"),
    ]
    STATUS_CHOICES = [
        ("sent", "Sent"),
        ("simulated", "Simulated"),
        ("failed", "Failed"),
    ]

    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="logs")
    channel = models.CharField(max_length=16, choices=CHANNEL_CHOICES)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="simulated")
    recipient = models.CharField(max_length=120, blank=True)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"[{self.channel}:{self.status}] Booking #{self.booking_id}"
