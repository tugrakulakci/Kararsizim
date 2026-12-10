from unicodedata import normalize

from django import forms

from .models import Poll, PollOption


TURKISH_I_CASE_MAP = str.maketrans("Iİ", "ıi")


class PollForm(forms.ModelForm):
    class Meta:
        model = Poll
        fields = ("question",)


class PollOptionForm(forms.Form):
    text = forms.CharField(
        label="Seçenek",
        max_length=PollOption._meta.get_field("text").max_length,
        required=False,
    )


class BasePollOptionFormSet(forms.BaseFormSet):
    default_error_messages = {
        "too_few_forms": "En az %(num)s seçenek yaz.",
        "too_many_forms": "En fazla %(num)s seçenek ekleyebilirsin.",
    }

    def initial_form_count(self):
        # New polls have no existing options, even if the hidden input says otherwise.
        return 0

    def clean(self):
        seen = set()
        for form in self.forms:
            text = form.cleaned_data.get("text")
            if not text:
                continue
            key = normalize("NFC", text).translate(TURKISH_I_CASE_MAP).casefold()
            if key in seen:
                form.add_error("text", "Bu seçenek zaten yazılmış.")
            seen.add(key)


PollOptionFormSet = forms.formset_factory(
    PollOptionForm,
    formset=BasePollOptionFormSet,
    extra=0,
    min_num=2,
    max_num=5,
    validate_min=True,
    validate_max=True,
    absolute_max=6,
)


class VoteForm(forms.Form):
    option = forms.ModelChoiceField(
        queryset=PollOption.objects.none(),
        label="Bir seçenek seç",
        widget=forms.RadioSelect,
        error_messages={
            "required": "Oy vermek için bir seçenek seç.",
            "invalid_choice": "Bu ankete ait bir seçenek seç.",
        },
    )

    def __init__(self, poll, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["option"].queryset = poll.options.all()
