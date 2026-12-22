from rest_framework import serializers
from .models import Booking, NotificationLog, Service


class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = ["id", "name", "duration_minutes", "price_inr", "description"]


class NotificationLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationLog
        fields = ["id", "channel", "status", "recipient", "message", "created_at"]


class BookingSerializer(serializers.ModelSerializer):
    service_name = serializers.ReadOnlyField(source="service.name")
    logs = NotificationLogSerializer(many=True, read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "service",
            "service_name",
            "client_name",
            "client_email",
            "client_phone",
            "booking_date",
            "time_slot",
            "amount_inr",
            "razorpay_order_id",
            "razorpay_payment_id",
            "status",
            "logs",
            "created_at",
        ]
        read_only_fields = ["id", "amount_inr", "razorpay_order_id", "razorpay_payment_id", "status", "logs", "created_at"]
