from django.core.exceptions import ImproperlyConfigured


def validate_deployment_secret_key(secret_key):
    """Reject development or trivially weak Django signing keys in production."""
    if (
        len(secret_key) < 50
        or secret_key.startswith("django-insecure-")
        or len(set(secret_key)) < 20
    ):
        raise ImproperlyConfigured(
            "DJANGO_SECRET_KEY must be a unique, randomly generated value of at least 50 characters."
        )
