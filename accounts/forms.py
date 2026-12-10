from django import forms
from django.contrib.auth.forms import AuthenticationForm, BaseUserCreationForm

from .models import User, validate_username


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label="Kullanıcı adı",
        max_length=User._meta.get_field("username").max_length,
        validators=[validate_username],
        widget=forms.TextInput(attrs={"autocomplete": "username", "autofocus": True}),
    )


class RegistrationForm(BaseUserCreationForm):
    class Meta:
        model = User
        fields = ("username", "email")
        widgets = {
            "username": forms.TextInput(attrs={"autocomplete": "username"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
        }

    def clean_email(self):
        return User.objects.normalize_email(self.cleaned_data["email"])

    def check_for_duplicates(self):
        username = self.cleaned_data.get("username")
        email = self.cleaned_data.get("email")
        if username and User.objects.matching_username(username).exists():
            self.add_error("username", "Bu kullanıcı adı zaten kullanılıyor.")
        if email and User.objects.filter(email__iexact=email).exists():
            self.add_error("email", "Bu e-posta adresi zaten kullanılıyor.")

    def clean(self):
        cleaned_data = super().clean()
        self.check_for_duplicates()
        return cleaned_data
