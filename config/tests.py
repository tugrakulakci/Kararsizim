from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from .security import validate_deployment_secret_key


class ProductionSecretKeyTests(SimpleTestCase):
    def test_accepts_long_random_key(self):
        validate_deployment_secret_key(
            "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!@#$%^&*()-_=+[]{}:,.?"
        )

    def test_rejects_short_key(self):
        with self.assertRaises(ImproperlyConfigured):
            validate_deployment_secret_key("short")

    def test_rejects_django_development_key(self):
        with self.assertRaises(ImproperlyConfigured):
            validate_deployment_secret_key(
                "django-insecure-this-is-a-long-example-secret-value-for-testing-only"
            )

    def test_rejects_repeated_characters(self):
        with self.assertRaises(ImproperlyConfigured):
            validate_deployment_secret_key("a" * 64)
