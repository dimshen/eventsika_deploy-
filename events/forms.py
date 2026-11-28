from django import forms
from .models import Event, Ticket
from django.db.models import F

class EventForm(forms.ModelForm):

    class Meta:
        model = Event

        fields = [
            "name",
            "category",
            "description",
            "image",
            "video",
            "location",
            "date",
            "start_time",
            "end_time",
            "status",
        ]

        widgets = {

            "name": forms.TextInput(
                attrs={
                    "class": "dashboard-form-control",
                    "placeholder": "Ex : Concert EventSika 2026",
                }
            ),

            "category": forms.Select(
                attrs={
                    "class": "dashboard-form-control",
                }
            ),

            "description": forms.Textarea(
                attrs={
                    "class": "dashboard-form-control",
                    "placeholder": "Décrivez votre événement...",
                    "rows": 5,
                }
            ),

            "image": forms.ClearableFileInput(
                attrs={
                    "class": "dashboard-form-control",
                    "accept": "image/*",
                }
            ),

            "video": forms.ClearableFileInput(
                attrs={
                    "class": "dashboard-form-control",
                    "accept": "video/*",
                }
            ),

            "location": forms.TextInput(
                attrs={
                    "class": "dashboard-form-control",
                    "placeholder": "Ex : Antananarivo",
                }
            ),

            "date": forms.DateInput(
                attrs={
                    "class": "dashboard-form-control",
                    "type": "date",
                }
            ),

            "start_time": forms.TimeInput(
                attrs={
                    "class": "dashboard-form-control",
                    "type": "time",
                }
            ),

            "end_time": forms.TimeInput(
                attrs={
                    "class": "dashboard-form-control",
                    "type": "time",
                }
            ),

            "status": forms.Select(
                attrs={
                    "class": "dashboard-form-control",
                }
            ),
        }
        

class TicketForm(forms.ModelForm):

    class Meta:
        model = Ticket

        fields = [
            "event",
            "number",
            "category",
            "price",
            "quantity",
            "description",
        ]

        labels = {
            "event": "Événement",
            "number": "Numéro du billet",
            "category": "Catégorie du billet",
            "price": "Prix (Ar)",
            "quantity": "Quantité disponible",
            "description": "Description",
        }

        widgets = {

            "event": forms.Select(
                attrs={
                    "class": "dashboard-form-control",
                }
            ),

            "number": forms.NumberInput(
                attrs={
                    "class": "dashboard-form-control",
                    "placeholder": "Ex : 1",
                    "min": 1,
                }
            ),

            "category": forms.Select(
                attrs={
                    "class": "dashboard-form-control",
                }
            ),

            "price": forms.NumberInput(
                attrs={
                    "class": "dashboard-form-control",
                    "placeholder": "Ex : 10000",
                    "min": 0,
                    "step": "0.01",
                }
            ),

            "quantity": forms.NumberInput(
                attrs={
                    "class": "dashboard-form-control",
                    "placeholder": "Ex : 100",
                    "min": 1,
                }
            ),

            "description": forms.Textarea(
                attrs={
                    "class": "dashboard-form-control",
                    "placeholder": "Avantages du billet...",
                    "rows": 4,
                }
            ),
        }

    def __init__(self, *args, **kwargs):

        organizer = kwargs.pop("organizer", None)

        super().__init__(*args, **kwargs)

        self.fields["event"].queryset = Event.objects.none()

        if organizer is not None:
            self.fields["event"].queryset = (
                Event.objects.filter(
                    organizer=organizer
                ).order_by("name")
            )

    def clean_quantity(self):

        quantity = self.cleaned_data["quantity"]

        if quantity < 1:
            raise forms.ValidationError(
                "La quantité doit être supérieure à zéro."
            )

        if (
            self.instance.pk
            and quantity < self.instance.quantity_sold
        ):
            raise forms.ValidationError(
                "La quantité ne peut pas être inférieure "
                "au nombre de billets déjà vendus."
            )

        return quantity


class ReservationForm(forms.Form):

    ticket = forms.ModelChoiceField(
        queryset=Ticket.objects.none(),
        label="Catégorie de billet",
        empty_label="Sélectionnez un billet",
        widget=forms.Select(attrs={
            "class": "dashboard-form-control",
            "required": True,
        })
    )

    quantity = forms.IntegerField(
        min_value=1,
        initial=1,
        label="Nombre de places",
        widget=forms.NumberInput(attrs={
            "class": "dashboard-form-control",
            "min": 1,
            "required": True,
        })
    )

    def __init__(self, *args, **kwargs):
        event = kwargs.pop("event")

        super().__init__(*args, **kwargs)

        self.fields["ticket"].queryset = (
            Ticket.objects.filter(
                event=event,
                quantity__gt=F("quantity_sold")
            ).order_by("price")
        )

        self.fields["ticket"].label_from_instance = (
            lambda ticket: (
                f"{ticket.get_category_display()} "
                f"- N°{ticket.number} "
                f"- {ticket.price:,.0f} Ar"
            )
        )

    def clean(self):
        cleaned_data = super().clean()

        ticket = cleaned_data.get("ticket")
        quantity = cleaned_data.get("quantity")

        if ticket and quantity:
            if quantity > ticket.remaining:
                raise forms.ValidationError(
                    "Il ne reste que "
                    f"{ticket.remaining} place(s) "
                    "pour ce billet."
                )

        return cleaned_data
