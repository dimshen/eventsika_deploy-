from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (
    User,
    Category,
    Event,
    Ticket,
    Reservation,
    Payment,
    Review,
    ContactMessage,
)


# =========================================================
# USER
# =========================================================

@admin.register(User)
class CustomUserAdmin(UserAdmin):

    list_display = (
        "username",
        "email",
        "first_name",
        "last_name",
        "phone",
        "role",
        "is_active",
        "is_staff",
        "date_joined",
    )

    list_filter = (
        "role",
        "is_active",
        "is_staff",
        "is_superuser",
    )

    search_fields = (
        "username",
        "email",
        "first_name",
        "last_name",
        "phone",
    )

    ordering = (
        "-date_joined",
    )

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "username",
                    "password",
                )
            },
        ),
        (
            "Informations personnelles",
            {
                "fields": (
                    "first_name",
                    "last_name",
                    "email",
                    "phone",
                )
            },
        ),
        (
            "Rôle EventSika",
            {
                "fields": (
                    "role",
                )
            },
        ),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        (
            "Dates",
            {
                "fields": (
                    "last_login",
                    "date_joined",
                )
            },
        ),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "username",
                    "email",
                    "password1",
                    "password2",
                    "first_name",
                    "last_name",
                    "phone",
                    "role",
                    "is_active",
                    "is_staff",
                ),
            },
        ),
    )


# =========================================================
# CATEGORY
# =========================================================

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "is_active",
        "created_at",
        "updated_at",
    )

    list_filter = (
        "is_active",
    )

    search_fields = (
        "name",
        "description",
    )

    ordering = (
        "name",
    )


# =========================================================
# TICKET INLINE
# =========================================================

class TicketInline(admin.TabularInline):

    model = Ticket

    extra = 1

    fields = (
        "number",
        "price",
        "quantity",
        "quantity_sold",
        "description",
    )

    readonly_fields = (
        "quantity_sold",
    )


# =========================================================
# EVENT
# =========================================================

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "category",
        "organizer",
        "location",
        "date",
        "start_time",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
        "category",
        "date",
    )

    search_fields = (
        "name",
        "description",
        "location",
        "organizer__username",
        "organizer__email",
    )

    inlines = (
        TicketInline,
    )

    ordering = (
        "date",
        "start_time",
    )


# =========================================================
# TICKET
# =========================================================

@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):

    list_display = (
        "number",
        "event",
        "price",
        "quantity",
        "quantity_sold",
    )

    list_filter = (
        "event",
    )

    search_fields = (
        "event__name",
    )

    ordering = (
        "event",
        "number",
    )


# =========================================================
# RESERVATION
# =========================================================

@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):

    list_display = (
        "ticket",
        "user",
        "quantity",
        "amount",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
        "created_at",
    )

    search_fields = (
        "user__username",
        "user__email",
        "ticket__event__name",
    )

    ordering = (
        "-created_at",
    )


# =========================================================
# PAYMENT
# =========================================================

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):

    list_display = (
        "reservation",
        "amount",
        "payment_method",
        "transaction_id",
        "status",
        "created_at",
    )

    list_filter = (
        "payment_method",
        "status",
        "created_at",
    )

    search_fields = (
        "transaction_id",
        "reservation__user__username",
        "reservation__user__email",
    )

    ordering = (
        "-created_at",
    )


# =========================================================
# REVIEW
# =========================================================

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):

    list_display = (
        "event",
        "user",
        "rating",
        "status",
        "created_at",
    )

    list_filter = (
        "rating",
        "status",
        "created_at",
    )

    search_fields = (
        "event__name",
        "user__username",
        "user__email",
        "comment",
    )

    ordering = (
        "-created_at",
    )


# =========================================================
# CONTACT MESSAGE
# =========================================================

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "email",
        "subject",
        "is_read",
        "created_at",
    )

    list_filter = (
        "is_read",
        "created_at",
    )

    search_fields = (
        "name",
        "email",
        "subject",
        "message",
    )

    ordering = (
        "-created_at",
    )


# =========================================================
# EVENTSIKA ADMIN
# =========================================================

admin.site.site_header = "EventSika Administration"
admin.site.site_title = "EventSika Admin"
admin.site.index_title = "Gestion de la plateforme"