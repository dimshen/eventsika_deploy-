"""Dossier organisateur : pièces image privées, sans chemin MEDIA public."""
import re
from django import forms


class OrganizerApplicationForm(forms.Form):
    phone = forms.CharField(label="Numéro de téléphone", max_length=20)
    stat_number = forms.CharField(label="Numéro STAT", max_length=60)
    nif_number = forms.CharField(label="Numéro NIF", max_length=60)
    rcs_number = forms.CharField(label="Numéro RCS (si applicable)", max_length=100, required=False)
    photo = forms.ImageField(label="Photo du participant")
    stat_photo = forms.ImageField(label="Photo du document STAT")
    nif_photo = forms.ImageField(label="Photo du document NIF")
    rcs_photo = forms.ImageField(label="Photo du document RCS (si applicable)", required=False)
    motivation = forms.CharField(label="Présentez votre projet", min_length=20, max_length=2000,
                                 widget=forms.Textarea(attrs={"rows": 5}))

    def clean_phone(self):
        value = self.cleaned_data["phone"].strip()
        if not re.fullmatch(r"\+?[\d\s().-]+", value) or not 8 <= len(re.sub(r"\D", "", value)) <= 15:
            raise forms.ValidationError("Saisissez un numéro de téléphone valide (8 à 15 chiffres).")
        return value

    def clean(self):
        data = super().clean()
        for name in ("photo", "stat_photo", "nif_photo", "rcs_photo"):
            image = data.get(name)
            if not image:
                continue
            if image.size > 5 * 1024 * 1024:
                self.add_error(name, "Chaque photo doit faire au maximum 5 Mo.")
            elif image.image.format not in ("JPEG", "PNG"):
                self.add_error(name, "Formats acceptés : JPEG ou PNG.")
            elif image.image.width * image.image.height > 20_000_000:
                self.add_error(name, "L’image ne doit pas dépasser 20 mégapixels.")
            image.seek(0)
        if data.get("rcs_number") and not data.get("rcs_photo"):
            self.add_error("rcs_photo", "Joignez le RCS correspondant au numéro renseigné.")
        if data.get("rcs_photo") and not data.get("rcs_number"):
            self.add_error("rcs_number", "Renseignez le numéro du RCS joint.")
        return data


def application_is_complete(application):
    required = (application.phone, application.stat_number, application.nif_number,
                application.photo_data, application.stat_data, application.nif_data)
    return (application.documents_version == 1 and all(required)
            and (not application.rcs_number or bool(application.rcs_data)))


def application_values(form):
    values = {name: form.cleaned_data[name] for name in ("phone", "stat_number", "nif_number", "rcs_number", "motivation")}
    values["documents_version"] = 1
    for field, kind in (("photo", "photo"), ("stat_photo", "stat"), ("nif_photo", "nif"), ("rcs_photo", "rcs")):
        image = form.cleaned_data.get(field)
        if image:
            image.seek(0)
            values[kind + "_data"] = image.read()
            values[kind + "_content_type"] = "image/jpeg" if image.image.format == "JPEG" else "image/png"
        else:
            values[kind + "_data"] = b""
            values[kind + "_content_type"] = ""
    return values
