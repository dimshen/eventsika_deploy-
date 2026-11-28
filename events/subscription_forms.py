from django import forms
from .models import SubscriptionPayment, SubscriptionTier


class SubscriptionPaymentForm(forms.Form):
    tier = forms.ChoiceField(choices=SubscriptionTier.choices, widget=forms.HiddenInput)
    payment_method = forms.ChoiceField(label="Moyen de paiement", choices=SubscriptionPayment.Method.choices)
    transaction_id = forms.CharField(label="Référence de transaction / reçu", max_length=100)
    screenshot = forms.ImageField(label="Justificatif JPEG ou PNG (5 Mo maximum)")

    def clean_transaction_id(self):
        value = self.cleaned_data["transaction_id"].strip().upper()
        if SubscriptionPayment.objects.filter(transaction_id=value).exists():
            raise forms.ValidationError("Cette référence a déjà été utilisée.")
        return value

    def clean_screenshot(self):
        image = self.cleaned_data["screenshot"]
        if image.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Le justificatif ne doit pas dépasser 5 Mo.")
        if image.image.format not in ("JPEG", "PNG"):
            raise forms.ValidationError("Utilisez une image JPEG ou PNG.")
        image.seek(0)
        return image
