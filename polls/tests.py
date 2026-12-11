from datetime import timedelta
import hashlib
import re
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import signing
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .identity import GUEST_VOTER_COOKIE, GUEST_VOTER_COOKIE_MAX_AGE, GUEST_VOTER_COOKIE_SALT
from .models import Poll, PollOption, Vote

VOTE_PASSWORD = "vote-test-password-57"


class PollTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.author = users.create_user(username="Deniz", email="deniz@example.com")
        cls.reader = users.create_user(username="Ece", email="ece@example.com")

    def setUp(self):
        self.home = reverse("polls:home")
        self.new_poll = reverse("polls:new")

    def create_poll(self, question, options, **extra):
        data = {
            "question": question,
            "options-TOTAL_FORMS": len(options),
            "options-INITIAL_FORMS": 0,
            **{f"options-{index}-text": text for index, text in enumerate(options)},
            **extra,
        }
        return self.client.post(self.new_poll, data)

    def test_guest_cannot_open_or_submit_creation_form(self):
        login_url = f"{reverse('accounts:login')}?next={self.new_poll}"
        self.assertRedirects(self.client.get(self.new_poll), login_url)
        self.assertRedirects(self.create_poll("Ne yapsam?", ["Sinema", "Gezi"]), login_url)
        self.assertFalse(Poll.objects.exists())

    def test_creation_starts_with_two_option_fields(self):
        self.client.force_login(self.author)
        response = self.client.get(self.new_poll)
        self.assertEqual(response.context["options"].total_form_count(), 2)
        self.assertContains(response, "Anketi yayımla")

    def test_public_poll_uses_session_author_and_preserves_option_order(self):
        self.client.force_login(self.author)
        response = self.create_poll(
            "  Bu akşam ne yapsam?  ", ["  Sinemaya git  ", "  Yeni restoranı dene  "],
            author=self.reader.pk,
        )
        poll = Poll.objects.get()
        self.assertRedirects(response, poll.get_absolute_url())
        self.assertEqual(poll.author, self.author)
        self.assertEqual(poll.question, "Bu akşam ne yapsam?")
        self.assertEqual(
            list(poll.options.values_list("position", "text")),
            [(1, "Sinemaya git"), (2, "Yeni restoranı dene")],
        )

        self.client.post(reverse("accounts:logout"))
        reader_client = Client()
        reader_client.force_login(self.reader)
        for client in (self.client, reader_client):
            for path in (self.home, poll.get_absolute_url()):
                with self.subTest(client=client, path=path):
                    page = client.get(path)
                    self.assertContains(page, poll.question)
                    self.assertContains(page, "Deniz")
                    self.assertNotContains(page, self.author.email)
                    self.assertContains(page, "Oy ver")
                    html = page.content.decode()
                    self.assertLess(html.index("Sinemaya git"), html.index("Yeni restoranı dene"))
        self.assertContains(self.client.get(self.home), f'href="{poll.get_absolute_url()}"')

    def test_five_options_can_be_published(self):
        self.client.force_login(self.author)
        options = [f"Seçenek {index}" for index in range(1, 6)]
        response = self.create_poll("Nereye gidelim?", options)
        poll = Poll.objects.get()
        self.assertRedirects(response, poll.get_absolute_url())
        self.assertEqual(list(poll.options.values_list("text", flat=True)), options)

    def test_blank_optional_fields_are_skipped(self):
        self.client.force_login(self.author)
        response = self.create_poll("Ne yapsam?", ["Sinema", "Gezi", "  "])
        poll = Poll.objects.get()
        self.assertRedirects(response, poll.get_absolute_url())
        self.assertEqual(list(poll.options.values_list("position", "text")), [(1, "Sinema"), (2, "Gezi")])

    def test_option_count_validation_rejects_one_and_six_options(self):
        self.client.force_login(self.author)
        for choices, message in (
            (["Sinema", "  "], "En az 2 seçenek yaz."),
            ([f"Seçenek {index}" for index in range(1, 7)], "En fazla 5 seçenek ekleyebilirsin."),
        ):
            with self.subTest(choices=choices):
                response = self.create_poll("Ne yapsam?", choices, **{"options-INITIAL_FORMS": 2})
                self.assertContains(response, message)
                self.assertEqual(response.context["form"]["question"].value(), "Ne yapsam?")
                self.assertEqual(response.context["options"].forms[0]["text"].value(), choices[0])
                self.assertFalse(Poll.objects.exists())
                self.assertFalse(PollOption.objects.exists())

    def test_question_and_option_length_errors_are_shown_together(self):
        self.client.force_login(self.author)
        response = self.create_poll("ş" * 201, ["ç" * 81, "Gezi"])
        self.assertIn("question", response.context["form"].errors)
        self.assertIn("text", response.context["options"].forms[0].errors)
        self.assertFalse(Poll.objects.exists())

        response = self.create_poll("ş" * 200, ["ç" * 80, "Gezi"])
        self.assertRedirects(response, Poll.objects.get().get_absolute_url())

    def test_duplicate_options_show_a_field_error_and_keep_input(self):
        self.client.force_login(self.author)
        for first, duplicate in (("İstanbul", "istanbul"), ("IŞIK", "ışık")):
            with self.subTest(first=first):
                response = self.create_poll("Hangisi?", [first, f" {duplicate} "])
                field = response.context["options"].forms[1]["text"]
                self.assertIn("Bu seçenek zaten yazılmış.", field.errors)
                self.assertEqual(field.value(), f" {duplicate} ")
                self.assertFalse(Poll.objects.exists())

    def test_option_write_failure_rolls_back_poll_and_options(self):
        self.client.force_login(self.author)

        def insert_duplicate_position(options):
            option = next(iter(options))
            option.save()
            PollOption.objects.create(poll=option.poll, text="Aynı sıra", position=option.position)

        with patch.object(PollOption.objects, "bulk_create", side_effect=insert_duplicate_position):
            with self.assertRaises(IntegrityError):
                self.create_poll("Ne yapsam?", ["Sinema", "Gezi"])

        self.assertFalse(Poll.objects.exists())
        self.assertFalse(PollOption.objects.exists())

    def test_feed_paginates_by_newest_date_then_id(self):
        polls = Poll.objects.bulk_create(
            Poll(author=self.author, question=f"Anket {index}") for index in range(22)
        )
        now = timezone.now()
        Poll.objects.update(created_at=now)
        Poll.objects.filter(pk=polls[0].pk).update(created_at=now + timedelta(seconds=1))
        newest_first = [polls[0], *reversed(polls[1:])]

        first_page = self.client.get(self.home)
        second_page = self.client.get(self.home, {"page": 2})
        self.assertEqual(list(first_page.context["polls"]), newest_first[:20])
        self.assertEqual(list(second_page.context["polls"]), newest_first[20:])
        self.assertContains(first_page, 'href="?page=2"')
        self.assertContains(second_page, 'href="?page=1"')

    def test_unknown_poll_has_a_link_back_to_the_feed(self):
        response = self.client.get(reverse("polls:detail", kwargs={"pk": 999}))
        self.assertContains(response, "Anketlere dön", status_code=404)

    def test_poll_submission_requires_csrf(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.author)
        self.assertEqual(csrf_client.post(self.new_poll).status_code, 403)


class VoteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.author = users.create_user(
            username="Deniz", email="deniz@example.com", password=VOTE_PASSWORD
        )
        cls.reader = users.create_user(
            username="Ece", email="ece@example.com", password=VOTE_PASSWORD
        )
        cls.poll = Poll.objects.create(author=cls.author, question="Bu akşam ne yapsam?")
        cls.first_option = PollOption.objects.create(poll=cls.poll, text="Sinemaya git", position=1)
        cls.second_option = PollOption.objects.create(poll=cls.poll, text="Yeni restoranı dene", position=2)
        cls.other_poll = Poll.objects.create(author=cls.author, question="Nereye gidelim?")
        cls.other_option = PollOption.objects.create(poll=cls.other_poll, text="Sahil", position=1)

    def vote_url(self, poll=None):
        return reverse("polls:vote", kwargs={"pk": (poll or self.poll).pk})

    def detail_url(self, poll=None):
        return (poll or self.poll).get_absolute_url()

    def vote_data(self, option, poll=None):
        poll = poll or self.poll
        return {f"poll-{poll.pk}-option": str(option.pk)}

    def test_guest_get_sets_a_signed_persistent_http_only_cookie(self):
        response = self.client.get(self.detail_url())
        cookie = response.cookies[GUEST_VOTER_COOKIE]
        token = signing.loads(cookie.value, salt=GUEST_VOTER_COOKIE_SALT, max_age=GUEST_VOTER_COOKIE_MAX_AGE)

        self.assertGreaterEqual(len(token), 16)
        self.assertEqual(cookie["max-age"], GUEST_VOTER_COOKIE_MAX_AGE)
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "Lax")
        self.assertEqual(bool(cookie["secure"]), response.wsgi_request.is_secure())
        self.assertNotContains(response, token)
        self.assertFalse(Vote.objects.exists())

    def test_guest_can_vote_from_the_feed_and_see_results(self):
        feed = self.client.get(reverse("polls:home"))
        self.assertContains(feed, "Oy ver")
        self.assertContains(feed, "0 oy")
        response = self.client.post(self.vote_url(), self.vote_data(self.first_option))

        self.assertRedirects(response, f"{self.detail_url()}?gorunum=sonuclar")
        vote = Vote.objects.get()
        token = signing.loads(
            self.client.cookies[GUEST_VOTER_COOKIE].value,
            salt=GUEST_VOTER_COOKIE_SALT,
            max_age=GUEST_VOTER_COOKIE_MAX_AGE,
        )
        self.assertEqual(vote.option, self.first_option)
        self.assertEqual(vote.voter_key, f"guest:{hashlib.sha256(token.encode()).hexdigest()}")
        self.assertNotIn(token, vote.voter_key)

        results = self.client.get(response.url)
        self.assertContains(results, "Toplam 1 oy")
        self.assertContains(results, "%100")
        self.assertContains(results, "Senin seçimin")
        self.assertNotContains(results, self.author.email)

    def test_results_are_public_and_zero_votes_show_zero_percent(self):
        response = self.client.get(self.detail_url(), {"gorunum": "sonuclar"})

        self.assertContains(response, "Henüz oy yok.")
        self.assertContains(response, "0 oy · %0")
        self.assertContains(response, "Oy ver")
        self.assertFalse(Vote.objects.exists())

    def test_member_vote_is_shared_across_devices_and_cannot_be_repeated(self):
        first_device = Client()
        first_device.force_login(self.reader)
        response = first_device.post(self.vote_url(), self.vote_data(self.first_option))
        self.assertRedirects(response, f"{self.detail_url()}?gorunum=sonuclar")

        second_device = Client()
        second_device.force_login(self.reader)
        response = second_device.get(self.detail_url())
        self.assertRedirects(response, f"{self.detail_url()}?gorunum=sonuclar")
        response = second_device.post(self.vote_url(), self.vote_data(self.second_option))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bu ankette daha önce oy kullandın.")
        self.assertContains(response, "Senin seçimin")
        self.assertEqual(Vote.objects.count(), 1)
        self.assertEqual(Vote.objects.get().voter_key, f"member:{self.reader.pk}")

    def test_guest_vote_is_recognized_after_login_and_does_not_duplicate(self):
        self.client.get(self.detail_url())
        response = self.client.post(self.vote_url(), self.vote_data(self.first_option))
        self.assertEqual(response.status_code, 302)

        login = self.client.post(
            reverse("accounts:login"), {"username": "Ece", "password": VOTE_PASSWORD}
        )
        self.assertRedirects(login, reverse("polls:home"))
        self.assertEqual(Vote.objects.get().voter_key, f"member:{self.reader.pk}")
        self.assertEqual(self.client.cookies[GUEST_VOTER_COOKIE].value, "")
        response = self.client.get(self.detail_url())
        self.assertRedirects(response, f"{self.detail_url()}?gorunum=sonuclar")
        response = self.client.post(self.vote_url(), self.vote_data(self.second_option))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Senin seçimin")
        self.assertEqual(Vote.objects.count(), 1)
        self.assertEqual(Vote.objects.get().option, self.first_option)

        other_device = Client()
        other_device.force_login(self.reader)
        self.assertRedirects(
            other_device.get(self.detail_url()), f"{self.detail_url()}?gorunum=sonuclar"
        )

    def test_new_account_does_not_inherit_previous_browser_vote(self):
        self.client.get(self.detail_url())
        self.client.post(self.vote_url(), self.vote_data(self.first_option))
        login_url = reverse("accounts:login")
        logout_url = reverse("accounts:logout")

        self.assertRedirects(
            self.client.post(login_url, {"username": "Deniz", "password": VOTE_PASSWORD}),
            reverse("polls:home"),
        )
        self.assertRedirects(self.client.post(logout_url), reverse("polls:home"))
        self.assertRedirects(
            self.client.post(login_url, {"username": "Ece", "password": VOTE_PASSWORD}),
            reverse("polls:home"),
        )

        detail = self.client.get(self.detail_url())
        self.assertEqual(detail.status_code, 200)
        self.assertNotContains(detail, "Senin seçimin")
        self.assertContains(detail, "Oy ver")
        self.assertEqual(Vote.objects.count(), 1)
        self.client.post(self.vote_url(), self.vote_data(self.second_option))
        self.assertEqual(Vote.objects.count(), 2)
        self.assertEqual(
            Vote.objects.get(voter_key=f"member:{self.reader.pk}").option,
            self.second_option,
        )

    def test_guest_vote_is_claimed_on_registration_then_isolated_after_logout(self):
        self.client.get(self.detail_url())
        self.client.post(self.vote_url(), self.vote_data(self.first_option))
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "Yeni",
                "email": "yeni@example.com",
                "password1": VOTE_PASSWORD,
                "password2": VOTE_PASSWORD,
            },
        )
        self.assertRedirects(response, reverse("polls:home"))
        new_user = get_user_model().objects.get(username="Yeni")
        self.assertEqual(Vote.objects.get().voter_key, f"member:{new_user.pk}")
        self.assertEqual(self.client.cookies[GUEST_VOTER_COOKIE].value, "")

        self.client.post(reverse("accounts:logout"))
        self.client.force_login(self.reader)
        self.assertEqual(self.client.get(self.detail_url()).status_code, 200)
        self.assertEqual(Vote.objects.count(), 1)

    def test_failed_login_preserves_guest_vote_for_later_claim(self):
        self.client.get(self.detail_url())
        self.client.post(self.vote_url(), self.vote_data(self.first_option))
        guest_key = Vote.objects.get().voter_key
        response = self.client.post(
            reverse("accounts:login"), {"username": "Ece", "password": "wrong-password"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Vote.objects.get().voter_key, guest_key)
        self.assertTrue(self.client.cookies[GUEST_VOTER_COOKIE].value)
        self.assertRedirects(
            self.client.get(self.detail_url()), f"{self.detail_url()}?gorunum=sonuclar"
        )

    def test_authenticated_account_ignores_stale_guest_vote_cookie(self):
        self.client.get(self.detail_url())
        self.client.post(self.vote_url(), self.vote_data(self.first_option))
        self.client.force_login(self.reader)
        self.assertEqual(self.client.get(self.detail_url()).status_code, 200)
        self.client.post(self.vote_url(), self.vote_data(self.second_option))
        self.assertEqual(Vote.objects.count(), 2)
        self.client.post(reverse("accounts:logout"))
        self.assertEqual(self.client.cookies[GUEST_VOTER_COOKIE].value, "")
        self.assertEqual(self.client.get(self.detail_url()).status_code, 200)

    def test_votes_cast_while_logged_in_stay_with_each_account(self):
        self.client.force_login(self.author)
        self.client.post(self.vote_url(), self.vote_data(self.first_option))
        self.client.post(reverse("accounts:logout"))
        self.client.force_login(self.reader)
        self.assertEqual(self.client.get(self.detail_url()).status_code, 200)
        self.client.post(self.vote_url(), self.vote_data(self.second_option))
        self.assertEqual(Vote.objects.count(), 2)

    def test_direct_account_switch_discards_a_stale_guest_cookie(self):
        self.client.get(self.detail_url())
        stale_cookie = self.client.cookies[GUEST_VOTER_COOKIE].value
        self.client.post(self.vote_url(), self.vote_data(self.first_option))
        self.client.post(
            reverse("accounts:login"), {"username": "Deniz", "password": VOTE_PASSWORD}
        )
        self.client.cookies[GUEST_VOTER_COOKIE] = stale_cookie
        self.assertRedirects(
            self.client.post(
                reverse("accounts:login"), {"username": "Ece", "password": VOTE_PASSWORD}
            ),
            reverse("polls:home"),
        )
        self.assertEqual(self.client.cookies[GUEST_VOTER_COOKIE].value, "")
        self.assertEqual(self.client.get(self.detail_url()).status_code, 200)
        self.assertEqual(Vote.objects.get().voter_key, f"member:{self.author.pk}")

    def test_login_claims_every_guest_vote_without_changing_totals(self):
        self.client.get(self.detail_url())
        self.client.post(self.vote_url(), self.vote_data(self.first_option))
        self.client.post(
            self.vote_url(self.other_poll), self.vote_data(self.other_option, self.other_poll)
        )
        self.client.post(
            reverse("accounts:login"), {"username": "Ece", "password": VOTE_PASSWORD}
        )
        self.assertEqual(Vote.objects.count(), 2)
        self.assertEqual(
            Vote.objects.filter(voter_key=f"member:{self.reader.pk}").count(), 2
        )

    def test_tampered_guest_cookie_cannot_claim_votes_on_login(self):
        self.client.get(self.detail_url())
        self.client.post(self.vote_url(), self.vote_data(self.first_option))
        guest_key = Vote.objects.get().voter_key
        self.client.cookies[GUEST_VOTER_COOKIE] = "tampered"
        self.client.post(
            reverse("accounts:login"), {"username": "Ece", "password": VOTE_PASSWORD}
        )
        self.assertEqual(self.client.cookies[GUEST_VOTER_COOKIE].value, "")
        self.assertEqual(Vote.objects.get().voter_key, guest_key)
        self.assertEqual(self.client.get(self.detail_url()).status_code, 200)

    def test_legacy_guest_cookie_cannot_be_claimed_by_a_new_account(self):
        old_token = "legacy-browser-token-at-least-sixteen"
        old_guest_key = f"guest:{hashlib.sha256(old_token.encode()).hexdigest()}"
        Vote.objects.create(
            poll=self.poll, option=self.first_option, voter_key=old_guest_key
        )
        self.client.cookies[GUEST_VOTER_COOKIE] = signing.dumps(
            old_token, salt="polls.guest-voter.v1"
        )

        self.client.post(
            reverse("accounts:login"), {"username": "Ece", "password": VOTE_PASSWORD}
        )
        self.assertEqual(self.client.get(self.detail_url()).status_code, 200)
        self.assertEqual(Vote.objects.get().voter_key, old_guest_key)
        self.assertEqual(self.client.cookies[GUEST_VOTER_COOKIE].value, "")

    def test_member_vote_takes_precedence_when_guest_and_member_both_voted(self):
        self.client.get(self.detail_url())
        self.client.post(self.vote_url(), self.vote_data(self.first_option))

        another_device = Client()
        another_device.force_login(self.reader)
        another_device.post(self.vote_url(), self.vote_data(self.second_option))

        self.client.post(
            reverse("accounts:login"), {"username": "Ece", "password": VOTE_PASSWORD}
        )

        response = self.client.get(f"{self.detail_url()}?gorunum=sonuclar")
        self.assertContains(response, "Toplam 2 oy")
        selected_result = response.content.decode().split("Yeni restoranı dene", 1)[1]
        self.assertIn("Senin seçimin", selected_result)
        self.assertEqual(Vote.objects.count(), 2)
        self.assertEqual(self.client.cookies[GUEST_VOTER_COOKIE].value, "")

    def test_missing_guest_cookie_requires_a_retry_and_does_not_record_vote(self):
        response = self.client.post(self.vote_url(), self.vote_data(self.first_option))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Tarayıcı kimliği doğrulanamadı")
        self.assertIn(GUEST_VOTER_COOKIE, response.cookies)
        self.assertFalse(Vote.objects.exists())

        response = self.client.post(self.vote_url(), self.vote_data(self.first_option))
        self.assertRedirects(response, f"{self.detail_url()}?gorunum=sonuclar")
        self.assertEqual(Vote.objects.count(), 1)

    def test_missing_or_foreign_option_is_rejected_without_writing(self):
        self.client.get(self.detail_url())
        response = self.client.post(self.vote_url(), {f"poll-{self.poll.pk}-option": ""})
        self.assertContains(response, "Oy vermek için bir seçenek seç.")
        self.assertFalse(Vote.objects.exists())

        response = self.client.post(self.vote_url(), self.vote_data(self.other_option))
        self.assertContains(response, "Bu ankete ait bir seçenek seç.")
        self.assertFalse(Vote.objects.exists())

    def test_results_round_percentages_half_up_and_keep_option_order(self):
        for index in range(8):
            Vote.objects.create(
                poll=self.poll,
                option=self.first_option if index < 5 else self.second_option,
                voter_key=f"member:test-{index}",
            )

        response = self.client.get(f"{self.detail_url()}?gorunum=sonuclar")
        html = response.content.decode()
        self.assertContains(response, "%63")
        self.assertContains(response, "%38")
        self.assertContains(response, "Toplam 8 oy")
        self.assertLess(html.index("Sinemaya git"), html.index("Yeni restoranı dene"))

    def test_database_constraint_prevents_a_second_vote_for_the_same_key(self):
        Vote.objects.create(poll=self.poll, option=self.first_option, voter_key="member:123")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Vote.objects.create(poll=self.poll, option=self.second_option, voter_key="member:123")
        self.assertEqual(Vote.objects.count(), 1)

    def test_vote_endpoint_requires_post_and_csrf(self):
        self.assertEqual(self.client.get(self.vote_url()).status_code, 405)

        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.reader)
        csrf_client.get(self.detail_url())
        response = csrf_client.post(self.vote_url(), self.vote_data(self.first_option))
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Vote.objects.exists())


class PollManagementTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.author = users.create_user(username="Deniz", email="deniz@example.com")
        cls.reader = users.create_user(username="Ece", email="ece@example.com")
        cls.poll = Poll.objects.create(author=cls.author, question="Bu akşam ne yapsam?")
        cls.option = PollOption.objects.create(poll=cls.poll, text="Sinemaya git", position=1)

    def setUp(self):
        self.close_url = reverse("polls:close", kwargs={"pk": self.poll.pk})
        self.delete_url = reverse("polls:delete", kwargs={"pk": self.poll.pk})
        self.vote_url = reverse("polls:vote", kwargs={"pk": self.poll.pk})

    def test_only_author_can_close_and_closed_poll_rejects_votes(self):
        for path in (reverse("polls:home"), self.poll.get_absolute_url()):
            self.assertNotContains(self.client.get(path), "Anketi kapat")
            self.assertNotContains(self.client.get(path), "Anketi sil")
        self.assertEqual(self.client.post(self.close_url).status_code, 302)

        self.client.force_login(self.reader)
        self.assertEqual(self.client.post(self.close_url).status_code, 404)
        self.assertNotContains(self.client.get(self.poll.get_absolute_url()), "Anketi kapat")
        self.poll.refresh_from_db()
        self.assertFalse(self.poll.is_closed)

        self.client.force_login(self.author)
        self.assertContains(self.client.get(reverse("polls:home")), "Anketi kapat")
        self.assertContains(self.client.get(self.poll.get_absolute_url()), "Anketi sil")
        self.assertRedirects(
            self.client.post(self.close_url, {"return_to": "feed", "feed_page": "1"}),
            f"{reverse('polls:home')}#poll-{self.poll.pk}",
        )
        self.assertRedirects(
            self.client.post(self.close_url), f"{self.poll.get_absolute_url()}?gorunum=sonuclar"
        )
        self.poll.refresh_from_db()
        self.assertTrue(self.poll.is_closed)
        self.assertContains(self.client.get(self.poll.get_absolute_url()), "Kapalı")

        self.client.force_login(self.reader)
        response = self.client.post(self.vote_url, {f"poll-{self.poll.pk}-option": self.option.pk})
        self.assertRedirects(response, f"{self.poll.get_absolute_url()}?gorunum=sonuclar")
        self.assertFalse(Vote.objects.exists())
        feed = self.client.get(reverse("polls:home"))
        self.assertContains(feed, "Kapalı")
        self.assertContains(feed, "Henüz oy yok.")
        self.assertNotContains(feed, "Oy ver")

    def test_only_author_can_delete_after_confirmation(self):
        Vote.objects.create(poll=self.poll, option=self.option, voter_key="member:test")
        self.assertEqual(self.client.get(self.delete_url).status_code, 302)
        self.assertEqual(self.client.post(self.delete_url).status_code, 302)

        self.client.force_login(self.reader)
        self.assertEqual(self.client.get(self.delete_url).status_code, 404)
        self.assertEqual(self.client.post(self.delete_url).status_code, 404)
        self.assertTrue(Poll.objects.filter(pk=self.poll.pk).exists())

        self.client.force_login(self.author)
        confirmation = self.client.get(self.delete_url)
        self.assertContains(confirmation, "Evet, anketi sil")
        self.assertContains(confirmation, self.poll.question)
        self.assertTrue(Poll.objects.filter(pk=self.poll.pk).exists())
        self.assertRedirects(self.client.post(self.delete_url), reverse("polls:home"))
        self.assertFalse(Poll.objects.filter(pk=self.poll.pk).exists())
        self.assertFalse(PollOption.objects.exists())
        self.assertFalse(Vote.objects.exists())
        self.assertEqual(self.client.get(self.poll.get_absolute_url()).status_code, 404)

    def test_management_changes_require_post_and_csrf(self):
        self.client.force_login(self.author)
        self.assertEqual(self.client.get(self.close_url).status_code, 405)
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.author)
        self.assertEqual(csrf_client.post(self.close_url).status_code, 403)
        self.assertEqual(csrf_client.post(self.delete_url).status_code, 403)
        self.poll.refresh_from_db()
        self.assertFalse(self.poll.is_closed)
        self.assertTrue(Poll.objects.filter(pk=self.poll.pk).exists())


    def test_close_form_has_a_valid_csrf_token_in_feed_and_detail(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.author)
        close_token = None

        for path in (reverse("polls:home"), self.poll.get_absolute_url()):
            with self.subTest(path=path):
                response = csrf_client.get(path)
                html = response.content.decode()
                close_form = re.search(
                    rf'<form method="post" action="{re.escape(self.close_url)}">(.*?)</form>',
                    html,
                    flags=re.DOTALL,
                )
                self.assertIsNotNone(close_form)
                token = re.search(
                    r'name="csrfmiddlewaretoken" value="([^"]+)"',
                    close_form.group(1),
                )
                self.assertIsNotNone(token)
                if token is None:
                    continue
                if path == self.poll.get_absolute_url():
                    close_token = token.group(1)

        if close_token is None:
            self.fail("Anket detayındaki kapatma formunda CSRF token bulunamadı.")

        response = csrf_client.post(
            self.close_url,
            {"csrfmiddlewaretoken": close_token},
        )
        self.assertRedirects(
            response,
            f"{self.poll.get_absolute_url()}?gorunum=sonuclar",
        )
        self.poll.refresh_from_db()
        self.assertTrue(self.poll.is_closed)
