from django.db import transaction
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods, require_safe
from django.views.generic import ListView

from .forms import PollForm, PollOptionFormSet
from .models import Poll, PollOption


class PollFeedView(ListView):
    queryset = Poll.objects.select_related("author").prefetch_related("options")
    template_name = "polls/home.html"
    context_object_name = "polls"
    paginate_by = 20


@require_http_methods(["GET", "HEAD", "POST"])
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
    try:
        poll = Poll.objects.select_related("author").get(pk=pk)
    except Poll.DoesNotExist:
        return render(request, "404.html", status=404)
    return render(request, "polls/detail.html", {"poll": poll})
