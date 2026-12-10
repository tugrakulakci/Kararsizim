import hashlib

from django.conf import settings
from django.core import signing
from django.db import IntegrityError, transaction

from .models import Poll, Vote


GUEST_VOTER_COOKIE = "kararsizim_guest_voter"
GUEST_VOTER_COOKIE_SALT = "polls.guest-voter.v2"
GUEST_VOTER_COOKIE_MAX_AGE = 60 * 60 * 24 * 365


def read_guest_token(request):
    signed_token = request.COOKIES.get(GUEST_VOTER_COOKIE)
    if not signed_token:
        return None
    try:
        token = signing.loads(
            signed_token,
            salt=GUEST_VOTER_COOKIE_SALT,
            max_age=GUEST_VOTER_COOKIE_MAX_AGE,
        )
    except (signing.BadSignature, TypeError):
        return None
    if not isinstance(token, str) or not 16 <= len(token) <= 128:
        return None
    return token


def set_guest_cookie(response, token):
    response.set_cookie(
        GUEST_VOTER_COOKIE,
        signing.dumps(token, salt=GUEST_VOTER_COOKIE_SALT),
        max_age=GUEST_VOTER_COOKIE_MAX_AGE,
        httponly=True,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite="Lax",
    )
    return response


def guest_voter_key(token):
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    return f"guest:{digest}"


def claim_guest_votes(token, user):
    guest_key = guest_voter_key(token)
    member_key = f"member:{user.pk}"
    poll_ids = list(
        Vote.objects.filter(voter_key=guest_key)
        .order_by("poll_id")
        .values_list("poll_id", flat=True)
    )
    for poll_id in poll_ids:
        try:
            with transaction.atomic():
                if not Poll.objects.select_for_update().filter(pk=poll_id).exists():
                    continue
                if Vote.objects.filter(poll_id=poll_id, voter_key=member_key).exists():
                    continue
                Vote.objects.filter(poll_id=poll_id, voter_key=guest_key).update(
                    voter_key=member_key
                )
        except IntegrityError:
            # Another request claimed the guest vote or created a member vote first.
            continue
