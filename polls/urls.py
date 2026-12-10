from django.contrib.auth.decorators import login_required
from django.urls import path
from django.views.decorators.cache import never_cache

from . import views


app_name = "polls"
urlpatterns = [
    path("", never_cache(views.PollFeedView.as_view()), name="home"),
    path("anket/yeni/", never_cache(login_required(views.create_poll)), name="new"),
    path("anket/<int:pk>/", never_cache(views.poll_detail), name="detail"),
]
