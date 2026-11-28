from django import forms
from .models import Review


class EventCommentForm(forms.ModelForm):
    comment = forms.CharField(
        label="Votre commentaire", max_length=300, strip=True,
        widget=forms.Textarea(attrs={"rows": 4, "maxlength": 300,
                                    "placeholder": "Partagez votre expérience…"}),
    )

    class Meta:
        model = Review
        fields = ("rating", "comment")
        labels = {"rating": "Votre appréciation"}
