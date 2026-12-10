from django.contrib.auth.models import AbstractUser, UserManager as DjangoUserManager
from django.core.validators import RegexValidator
from django.db import models
from django.db.models.functions import Lower, Replace


TURKISH_UPPERCASE = "ÇĞIİÖŞÜ"
TURKISH_LOWERCASE = "çğıiöşü"
TURKISH_CASE_MAP = str.maketrans(TURKISH_UPPERCASE, TURKISH_LOWERCASE)
validate_username = RegexValidator(
    r"\A[A-Za-zÇĞİÖŞÜçğıöşü0-9_]+\Z",
    "Kullanıcı adı yalnızca Türkçe harf, rakam ve alt çizgi içerebilir.",
)


def username_key(expression):
    # SQLite's LOWER only handles ASCII. Fold Turkish letters in both databases.
    for uppercase, lowercase in zip(TURKISH_UPPERCASE, TURKISH_LOWERCASE):
        expression = Replace(expression, models.Value(uppercase), models.Value(lowercase))
    return Lower(expression)


class UserManager(DjangoUserManager):
    def matching_username(self, username):
        return self.alias(username_key=username_key(models.F("username"))).filter(
            username_key=username.translate(TURKISH_CASE_MAP).lower()
        )

    def get_by_natural_key(self, username):
        return self.matching_username(username).get()

    async def aget_by_natural_key(self, username):
        return await self.matching_username(username).aget()

    @classmethod
    def normalize_email(cls, email):
        return super().normalize_email(email).lower()


class User(AbstractUser):
    username = models.CharField(
        "Kullanıcı adı",
        max_length=150,
        unique=True,
        help_text="Türkçe harf, rakam ve alt çizgi kullanabilirsin.",
        validators=[validate_username],
    )
    email = models.EmailField("E-posta")

    objects = UserManager()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                username_key(models.F("username")), name="accounts_user_username_ci_unique"
            ),
            models.UniqueConstraint(Lower("email"), name="accounts_user_email_ci_unique"),
        ]
