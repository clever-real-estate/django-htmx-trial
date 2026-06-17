from django.urls import path

from . import views

app_name = "leads"

urlpatterns = [
    path("", views.queue, name="queue"),
    path("leads/<int:pk>/", views.detail, name="detail"),
    path("leads/<int:pk>/status/", views.update_status, name="update_status"),
]
