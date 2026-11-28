from django import forms

from .validators import (
    validate_login_email,
    validate_login_password,
)


class LoginForm(forms.Form):
    username = forms.CharField(
        label="Adresse e-mail",
        required=False,
        validators=[validate_login_email],
        widget=forms.EmailInput(
            attrs={
                "autocomplete": "username",
                "placeholder": "vous@exemple.com",
            }
        ),
    )

    password = forms.CharField(
        label="Mot de passe",
        required=False,
        strip=False,
        validators=[validate_login_password],
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "current-password",
                "placeholder": "Votre mot de passe",
            }
        ),
    )

    def clean_username(self):
        email = self.cleaned_data["username"].strip()
        validate_login_email(email)
        return email

    def clean_password(self):
        password = self.cleaned_data["password"]
        validate_login_password(password)
        return password