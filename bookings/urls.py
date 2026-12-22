from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("book/", views.create_booking_web, name="create_booking_web"),
    path("bookings/<int:booking_id>/", views.booking_detail, name="booking_detail"),
    path("bookings/<int:booking_id>/simulate-payment/", views.simulate_payment, name="simulate_payment"),
    # REST API & Webhooks
    path("api/services/", views.api_services, name="api_services"),
    path("api/bookings/", views.api_bookings, name="api_bookings"),
    path("api/webhooks/razorpay/", views.razorpay_webhook, name="razorpay_webhook"),
]
