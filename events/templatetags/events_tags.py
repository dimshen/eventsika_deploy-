from django import template

register = template.Library()


@register.filter
def email_username(email):
    """
    Retourne uniquement la partie avant @
    Exemple :
    exemple@gmail.com -> exemple
    """
    if not email:
        return ""

    return email.split("@")[0]