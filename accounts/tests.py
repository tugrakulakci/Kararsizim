from urllib.parse import urlencode

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse


User = get_user_model()
PASSWORD = "turuncu-daglar+57"


class MembershipTests(TestCase):
    def setUp(self):
        self.home = reverse("polls:home")
        self.new_poll = reverse("polls:new")
        self.login = reverse("accounts:login")
        self.logout = reverse("accounts:logout")
        self.registration = reverse("accounts:register")

    def register(self, username="İpek_7", email="Ipek@example.com", **extra):
        return self.client.post(
            self.registration,
            {
                "username": username,
                "email": email,
                "password1": PASSWORD,
                "password2": PASSWORD,
                **extra,
            },
        )

    def test_guest_can_view_home_but_must_sign_in_to_create_poll(self):
        response = self.client.get(self.home)
        self.assertContains(response, "Henüz anket yok. İlk soruyu sen sor.")
        self.assertContains(response, "Giriş yap")
        self.assertIn("private", response["Cache-Control"])
        self.assertIn("no-store", response["Cache-Control"])

        login_with_next = f"{self.login}?next={self.new_poll}"
        self.assertRedirects(self.client.get(self.new_poll), login_with_next)
        register_query = urlencode({"next": self.new_poll})
        self.assertContains(
            self.client.get(login_with_next), f'href="{self.registration}?{register_query}"'
        )

    def test_registration_returns_to_protected_page_and_keeps_email_private(self):
        response = self.register(next=self.new_poll)
        self.assertRedirects(response, self.new_poll)
        user = User.objects.get()
        self.assertTrue(user.check_password(PASSWORD))
        self.assertEqual(user.email, "ipek@example.com")

        for path in (self.home, self.new_poll):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertContains(response, "İpek_7")
                self.assertNotContains(response, user.email)
                self.assertIn("no-store", response["Cache-Control"])

    def test_logout_requires_post_and_username_can_be_entered_in_lowercase(self):
        self.register()
        self.assertEqual(self.client.get(self.logout).status_code, 405)
        self.assertContains(self.client.get(self.home), "İpek_7")
        self.assertRedirects(self.client.post(self.logout), self.home)
        self.assertNotContains(self.client.get(self.home), "İpek_7")

        response = self.client.post(self.login, {"username": "ipek_7", "password": PASSWORD})
        self.assertRedirects(response, self.home)
        self.assertContains(self.client.get(self.home), "İpek_7")

    def test_login_with_dotless_i_returns_to_poll_creation(self):
        User.objects.create_user(username="IŞIL", email="isil@example.com", password=PASSWORD)
        response = self.client.post(
            self.login, {"username": "ışıl", "password": PASSWORD, "next": self.new_poll}
        )
        self.assertRedirects(response, self.new_poll)
        self.assertEqual(User.objects.get_by_natural_key("ışıl").username, "IŞIL")

    def test_registration_reports_duplicate_username_and_email_as_field_errors(self):
        User.objects.create_user(username="İpek_7", email="Ipek@example.com", password=PASSWORD)
        response = self.register(username="ipek_7", email="IPEK@EXAMPLE.COM")
        form = response.context["form"]
        self.assertEqual(form.errors["username"], ["Bu kullanıcı adı zaten kullanılıyor."])
        self.assertEqual(form.errors["email"], ["Bu e-posta adresi zaten kullanılıyor."])
        self.assertEqual(User.objects.count(), 1)

    def test_database_rejects_case_duplicates_even_without_form_validation(self):
        User.objects.create(username="ÇĞIİÖŞÜ", email="Deneme@example.com")
        for fields in (
            {"username": "çğıiöşü", "email": "baska@example.com"},
            {"username": "Baska", "email": "DENEME@EXAMPLE.COM"},
        ):
            with self.subTest(fields=fields), self.assertRaises(IntegrityError), transaction.atomic():
                User.objects.create(**fields)

    def test_dotted_and_dotless_usernames_are_distinct(self):
        User.objects.create(username="İpek", email="dotted@example.com")
        User.objects.create(username="Ipek", email="dotless@example.com")
        self.assertEqual(User.objects.get_by_natural_key("ipek").username, "İpek")
        self.assertEqual(User.objects.get_by_natural_key("ıpek").username, "Ipek")

    def test_registration_enforces_username_characters_and_required_email(self):
        response = self.register(username="ipek.7", email="")
        form = response.context["form"]
        self.assertIn("username", form.errors)
        self.assertIn("email", form.errors)
        self.assertFalse(User.objects.exists())

    def test_login_rejects_characters_that_registration_does_not_accept(self):
        User.objects.create_user(username="kemal", email="kemal@example.com", password=PASSWORD)
        response = self.client.post(self.login, {"username": "Kemal", "password": PASSWORD})
        self.assertIn("username", response.context["form"].errors)

    def test_membership_posts_require_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        for path in (self.registration, self.login, self.logout):
            with self.subTest(path=path):
                self.assertEqual(client.post(path).status_code, 403)

    def test_membership_redirects_accept_only_local_paths(self):
        invalid_targets = (
            "https://example.com/",
            "//example.com/",
            "https://testserver/anket/yeni/",
            "/\\example.com/",
        )
        for index, target in enumerate(invalid_targets):
            with self.subTest(target=target):
                username = f"deniz_{index}"
                response = self.register(username, f"{username}@example.com", next=target)
                self.assertRedirects(response, self.home)
                self.assertRedirects(self.client.post(self.logout, {"next": target}), self.home)
                response = self.client.post(
                    self.login, {"username": username, "password": PASSWORD, "next": target}
                )
                self.assertRedirects(response, self.home)
                self.client.post(self.logout)
