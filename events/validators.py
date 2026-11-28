from django.core.exceptions import ValidationError
from django.core.validators import validate_email


def validate_login_email(value):
    if not value or not value.strip():
        raise ValidationError(
            "L’adresse e-mail est obligatoire.",
            code="required",
        )

    try:
        validate_email(value.strip())
    except ValidationError:
        raise ValidationError(
            "Veuillez saisir une adresse e-mail valide.",
            code="invalid",
        )


def validate_login_password(value):
    if not value:
        raise ValidationError(
            "Le mot de passe est obligatoire.",
            code="required",
        )