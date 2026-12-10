from django.urls import include, path


urlpatterns = [
    path("", include("polls.urls")),
    path("", include("accounts.urls")),
]
