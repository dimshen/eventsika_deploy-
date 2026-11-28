from django import forms
from django.contrib.auth import get_user_model
from django.utils import timezone


User = get_user_model()


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = (
            "first_name",
            "last_name",
            "username",
            "email",
            "phone",
            "birth_date",
            "photo",
        )

        labels = {
            "first_name": "Prénom",
            "last_name": "Nom",
            "username": "Nom d’utilisateur",
            "email": "Adresse e-mail",
            "phone": "Numéro de téléphone",
            "birth_date": "Date de naissance",
            "photo": "Photo de profil",
        }

        widgets = {
            "first_name": forms.TextInput(
                attrs={"autocomplete": "given-name"}
            ),
            "last_name": forms.TextInput(
                attrs={"autocomplete": "family-name"}
            ),
            "username": forms.TextInput(
                attrs={"autocomplete": "username"}
            ),
            "email": forms.EmailInput(
                attrs={"autocomplete": "email"}
            ),
            "phone": forms.TextInput(
                attrs={
                    "type": "tel",
                    "autocomplete": "tel",
                    "placeholder": "+261 34 00 000 00",
                }
            ),
            "birth_date": forms.DateInput(
                format="%Y-%m-%d",
                attrs={
                    "type": "date",
                    "autocomplete": "bday",
                },
            ),
            "photo": forms.ClearableFileInput(
                attrs={"accept": "image/jpeg,image/png"}
            ),
        }

        help_texts = {
            "photo": "JPEG ou PNG, 5 Mo maximum.",
        }

    def clean_email(self):
        email = self.cleaned_data["email"].strip()

        if (
            User.objects
            .filter(email__iexact=email)
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            raise forms.ValidationError(
                "Cette adresse e-mail est déjà utilisée."
            )

        return email

    def clean_birth_date(self):
        birth_date = self.cleaned_data.get("birth_date")

        if birth_date and birth_date > timezone.localdate():
            raise forms.ValidationError(
                "La date de naissance ne peut pas être dans le futur."
            )

        return birth_date

    def clean_phone(self):
        phone = self.cleaned_data.get("phone", "").strip()

        if not phone:
            return phone

        normalized = (
            phone.replace(" ", "")
            .replace("-", "")
            .replace(".", "")
            .replace("(", "")
            .replace(")", "")
        )

        digits = (
            normalized[1:]
            if normalized.startswith("+")
            else normalized
        )

        if (
            not digits.isascii()
            or not digits.isdigit()
            or not 8 <= len(digits) <= 15
        ):
            raise forms.ValidationError(
                "Saisissez un numéro de téléphone valide."
            )

        return normalized

    def clean_photo(self):
        photo = self.cleaned_data.get("photo")

        # Conserver la photo existante si aucun fichier n’est envoyé.
        if "photo" not in self.files:
            return photo

        if photo.size > 5 * 1024 * 1024:
            raise forms.ValidationError(
                "La photo ne doit pas dépasser 5 Mo."
            )

        image = getattr(photo, "image", None)

        if image is None or image.format not in {"JPEG", "PNG"}:
            raise forms.ValidationError(
                "Choisissez une image JPEG ou PNG."
            )

        if image.width * image.height > 20_000_000:
            raise forms.ValidationError(
                "La résolution de cette image est trop élevée."
            )

        photo.seek(0)
        return photo