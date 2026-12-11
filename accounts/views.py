from django.contrib.auth import login
from django.contrib.auth import views as auth_views
from django.db import IntegrityError, transaction
from django.http import HttpResponseRedirect
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.generic import FormView

from .forms import LoginForm, RegistrationForm
from polls.identity import GUEST_VOTER_COOKIE, claim_guest_votes, read_guest_token


class LocalRedirectMixin(auth_views.RedirectURLMixin):
    def get_redirect_url(self):
        url = super().get_redirect_url()
        if url.startswith("/") and not url.startswith("//") and "\\" not in url:
            return url
        return ""


class LoginView(LocalRedirectMixin, auth_views.LoginView):
    authentication_form = LoginForm
    template_name = "accounts/login.html"

    def form_valid(self, form):
        guest_token = (
            read_guest_token(self.request)
            if not self.request.user.is_authenticated
            else None
        )
        response = super().form_valid(form)
        if guest_token:
            claim_guest_votes(guest_token, form.get_user())
        response.delete_cookie(GUEST_VOTER_COOKIE)
        return response


class LogoutView(LocalRedirectMixin, auth_views.LogoutView):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        response.delete_cookie(GUEST_VOTER_COOKIE)
        return response


@method_decorator(never_cache, name="dispatch")
class RegistrationView(LocalRedirectMixin, FormView):
    form_class = RegistrationForm
    template_name = "accounts/register.html"
    next_page = "polls:home"

    def get_context_data(self, **kwargs):
        return super().get_context_data(next=self.get_redirect_url(), **kwargs)

    def form_valid(self, form):
        guest_token = (
            read_guest_token(self.request)
            if not self.request.user.is_authenticated
            else None
        )
        try:
            with transaction.atomic():
                user = form.save()
                if guest_token:
                    claim_guest_votes(guest_token, user)
        except IntegrityError:
            # A concurrent registration may have claimed the username or email.
            form.check_for_duplicates()
            if form.errors:
                return self.form_invalid(form)
            raise

        login(self.request, user)
        response = HttpResponseRedirect(self.get_success_url())
        response.delete_cookie(GUEST_VOTER_COOKIE)
        return response
