from django.contrib.auth.decorators import login_required
from django.urls import path
from django.views.decorators.cache import never_cache
from django.views.generic import TemplateView


app_name = "polls"
urlpatterns = [
    path("", never_cache(TemplateView.as_view(template_name="polls/home.html")), name="home"),
    path(
        "anket/yeni/",
        never_cache(login_required(TemplateView.as_view(template_name="polls/new.html"))),
        name="new",
    ),
]
