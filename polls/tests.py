from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Poll, PollOption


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
                    self.assertNotContains(page, "Oy ver")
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
