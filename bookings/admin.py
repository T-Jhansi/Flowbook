from django.contrib import admin
from .models import Booking, NotificationLog, Service


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "duration_minutes", "price_inr")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "client_name", "service", "booking_date", "time_slot", "amount_inr", "status")
    list_filter = ("status", "booking_date")
    search_fields = ("client_name", "client_email", "razorpay_payment_id")


@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    list_display = ("id", "booking", "channel", "status", "recipient", "created_at")
    list_filter = ("channel", "status")
