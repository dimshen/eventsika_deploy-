from django.core.management.base import BaseCommand
from django.db import transaction
from events.models import User
from events.services.subscriptions import sync_existing_events


class Command(BaseCommand):
    help = "Initialise le registre des créations depuis les événements existants, sans doublons."

    def handle(self, *args, **options):
        for pk in User.objects.order_by("pk").values_list("pk", flat=True).iterator():
            with transaction.atomic():
                User.objects.select_for_update().get(pk=pk)
                sync_existing_events(pk)
        self.stdout.write(self.style.SUCCESS("Registre initialisé. Les créations restent comptées après suppression."))
