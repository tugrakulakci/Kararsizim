import secrets
from decimal import Decimal, ROUND_HALF_UP

from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count, Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST, require_http_methods, require_safe
from django.views.generic import ListView

from .forms import PollForm, PollOptionFormSet, VoteForm
from .identity import (
    guest_voter_key as _guest_voter_key,
    read_guest_token as _read_guest_token,
    set_guest_cookie as _set_guest_cookie,
)
from .models import Poll, PollOption, Vote


POLL_PAGE_SIZE = 20
_UNSET = object()


def _poll_queryset():
    return (
        Poll.objects.select_related("author")
        .annotate(vote_count=Count("votes"))
        .order_by("-created_at", "-id")
        .prefetch_related(
            Prefetch(
                "options",
                queryset=PollOption.objects.annotate(vote_count=Count("votes")),
            )
        )
    )


def _voter_keys(request, guest_token):
    if request.user.is_authenticated:
        return [f"member:{request.user.pk}"]
    return [_guest_voter_key(guest_token)] if guest_token else []


def _find_current_vote(poll, voter_keys):
    if not voter_keys:
        return None
    votes = {
        vote.voter_key: vote
        for vote in Vote.objects.filter(
            poll=poll,
            voter_key__in=voter_keys,
        ).select_related("option")
    }
    return next((votes[key] for key in voter_keys if key in votes), None)


def _prepare_results(poll):
    options = list(poll.options.all())
    total_votes = sum(option.vote_count for option in options)
    for option in options:
        option.percentage = (
            int(
                (Decimal(option.vote_count * 100) / Decimal(total_votes)).quantize(
                    Decimal("1"), rounding=ROUND_HALF_UP
                )
            )
            if total_votes
            else 0
        )
    return options, total_votes


def _result_redirect(request, poll):
    if request.POST.get("return_to") == "feed":
        page = Paginator(Poll.objects.all(), POLL_PAGE_SIZE).get_page(
            request.POST.get("feed_page", 1)
        ).number
        query = f"?page={page}" if page > 1 else ""
        return redirect(f"{reverse('polls:home')}{query}#poll-{poll.pk}")
    return redirect(f"{poll.get_absolute_url()}?gorunum=sonuclar")


def _render_poll_detail(
    request,
    poll,
    *,
    vote_form=None,
    notice=None,
    current_vote=_UNSET,
    cookie_token=None,
):
    guest_token = _read_guest_token(request)
    if current_vote is _UNSET:
        current_vote = _find_current_vote(poll, _voter_keys(request, guest_token))
    options, total_votes = _prepare_results(poll)
    if vote_form is None:
        vote_form = VoteForm(poll, prefix=f"poll-{poll.pk}")

    response = render(
        request,
        "polls/detail.html",
        {
            "poll": poll,
            "options": options,
            "total_votes": total_votes,
            "vote_form": vote_form,
            "current_vote": current_vote,
            "selected_option_id": current_vote.option_id if current_vote else None,
            "show_results": (
                poll.is_closed
                or current_vote is not None
                or (
                    request.method in {"GET", "HEAD"}
                    and request.GET.get("gorunum") == "sonuclar"
                )
            ),
            "notice": notice,
        },
    )
    if cookie_token:
        _set_guest_cookie(response, cookie_token)
    return response


class PollFeedView(ListView):
    queryset = _poll_queryset()
    template_name = "polls/home.html"
    context_object_name = "polls"
    paginate_by = POLL_PAGE_SIZE

    def get(self, request, *args, **kwargs):
        self.guest_token = _read_guest_token(request)
        self.cookie_token = None
        if not request.user.is_authenticated and not self.guest_token:
            self.guest_token = secrets.token_urlsafe(32)
            self.cookie_token = self.guest_token
        response = super().get(request, *args, **kwargs)
        if self.cookie_token:
            _set_guest_cookie(response, self.cookie_token)
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        polls = list(context["polls"])
        voter_keys = _voter_keys(self.request, self.guest_token)
        votes_by_poll = {}
        if polls and voter_keys:
            votes_by_poll = {
                (vote.poll_id, vote.voter_key): vote
                for vote in Vote.objects.filter(
                    poll_id__in=[poll.pk for poll in polls],
                    voter_key__in=voter_keys,
                )
                .select_related("option")
            }

        for poll in polls:
            poll.current_vote = next(
                (
                    votes_by_poll[(poll.pk, key)]
                    for key in voter_keys
                    if (poll.pk, key) in votes_by_poll
                ),
                None,
            )
            poll.selected_option_id = poll.current_vote.option_id if poll.current_vote else None
            poll.result_options, poll.total_votes = _prepare_results(poll)
            if poll.current_vote is None and not poll.is_closed:
                poll.vote_form = VoteForm(poll, prefix=f"poll-{poll.pk}")
        return context


def create_poll(request):
    data = request.POST if request.method == "POST" else None
    form = PollForm(data)
    options = PollOptionFormSet(data, prefix="options")

    if form.is_valid() and options.is_valid():
        option_texts = [item["text"] for item in options.cleaned_data if item.get("text")]
        poll = form.save(commit=False)
        poll.author = request.user
        with transaction.atomic():
            poll.save()
            PollOption.objects.bulk_create(
                PollOption(poll=poll, text=text, position=position)
                for position, text in enumerate(option_texts, start=1)
            )
        return redirect(poll)

    return render(request, "polls/new.html", {"form": form, "options": options})


@require_safe
def poll_detail(request, pk):
    poll = get_object_or_404(_poll_queryset(), pk=pk)
    guest_token = _read_guest_token(request)
    cookie_token = None
    if not request.user.is_authenticated and not guest_token:
        guest_token = secrets.token_urlsafe(32)
        cookie_token = guest_token

    current_vote = _find_current_vote(poll, _voter_keys(request, guest_token))
    show_results = request.GET.get("gorunum") == "sonuclar"
    if current_vote and not show_results:
        response = redirect(f"{poll.get_absolute_url()}?gorunum=sonuclar")
        if cookie_token:
            _set_guest_cookie(response, cookie_token)
        return response

    return _render_poll_detail(
        request,
        poll,
        current_vote=current_vote,
        cookie_token=cookie_token,
    )


@require_POST
def cast_vote(request, pk):
    poll = get_object_or_404(_poll_queryset(), pk=pk)
    if poll.is_closed:
        return _result_redirect(request, poll)
    guest_token = _read_guest_token(request)
    cookie_token = None
    if not request.user.is_authenticated and not guest_token:
        cookie_token = secrets.token_urlsafe(32)
        form = VoteForm(poll, data=request.POST, prefix=f"poll-{poll.pk}")
        return _render_poll_detail(
            request,
            poll,
            vote_form=form,
            notice="Tarayıcı kimliği doğrulanamadı. Yeni çerez ayarlandı; seçimini yeniden gönder.",
            cookie_token=cookie_token,
        )

    voter_keys = _voter_keys(request, guest_token)
    current_vote = _find_current_vote(poll, voter_keys)
    if current_vote:
        if request.POST.get("return_to") == "feed":
            return _result_redirect(request, poll)
        return _render_poll_detail(
            request,
            poll,
            current_vote=current_vote,
            notice="Bu ankette daha önce oy kullandın.",
        )

    form = VoteForm(poll, data=request.POST, prefix=f"poll-{poll.pk}")
    if not form.is_valid():
        return _render_poll_detail(request, poll, vote_form=form)

    existing_vote = None
    try:
        with transaction.atomic():
            locked_poll = get_object_or_404(Poll.objects.select_for_update(), pk=poll.pk)
            if locked_poll.is_closed:
                return _result_redirect(request, poll)
            existing_vote = _find_current_vote(locked_poll, voter_keys)
            if existing_vote is None:
                Vote.objects.create(
                    poll=locked_poll,
                    option=form.cleaned_data["option"],
                    voter_key=voter_keys[0],
                )
    except IntegrityError:
        existing_vote = _find_current_vote(poll, voter_keys)
        if existing_vote is None:
            raise

    if existing_vote:
        if request.POST.get("return_to") == "feed":
            return _result_redirect(request, poll)
        return _render_poll_detail(
            request,
            poll,
            current_vote=existing_vote,
            notice="Bu ankette daha önce oy kullandın.",
        )
    return _result_redirect(request, poll)


@require_POST
def close_poll(request, pk):
    with transaction.atomic():
        poll = get_object_or_404(
            Poll.objects.select_for_update(), pk=pk, author=request.user
        )
        if not poll.is_closed:
            poll.is_closed = True
            poll.save(update_fields=["is_closed"])
    return _result_redirect(request, poll)


@require_http_methods(["GET", "POST"])
def delete_poll(request, pk):
    poll = get_object_or_404(Poll, pk=pk, author=request.user)
    if request.method == "POST":
        poll.delete()
        return redirect("polls:home")
    return render(request, "polls/delete_confirm.html", {"poll": poll})
