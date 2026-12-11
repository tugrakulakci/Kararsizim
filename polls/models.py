from django.conf import settings
from django.db import models
from django.urls import reverse


class Poll(models.Model):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="polls",
    )
    question = models.CharField("Soru", max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    is_closed = models.BooleanField(default=False)

    class Meta:
        ordering = ("-created_at", "-id")
        indexes = [models.Index(fields=["-created_at", "-id"], name="polls_feed_order_idx")]

    def get_absolute_url(self):
        return reverse("polls:detail", kwargs={"pk": self.pk})


class PollOption(models.Model):
    poll = models.ForeignKey(
        Poll,
        on_delete=models.CASCADE,
        related_name="options",
        db_index=False,
    )
    text = models.CharField("Seçenek", max_length=80)
    position = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ("position",)
        constraints = [
            models.UniqueConstraint(
                fields=("poll", "position"),
                name="polls_option_position_unique",
            ),
        ]

    def __str__(self):
        return self.text


class Vote(models.Model):
    poll = models.ForeignKey(
        Poll,
        on_delete=models.CASCADE,
        related_name="votes",
        db_index=False,
    )
    option = models.ForeignKey(PollOption, on_delete=models.CASCADE, related_name="votes")
    voter_key = models.CharField(max_length=80, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("poll", "voter_key"),
                name="polls_vote_voter_unique",
            ),
        ]
