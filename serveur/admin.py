from django.contrib import admin, messages
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin
from django.core.mail import send_mail
from django.conf import settings
import threading
from django.core.mail import EmailMultiAlternatives

from .models import (
    Licence,
    ServiceImei,
    Category,
    Historique,
    Wallet,
    Transaction,
    Commande,
    PaymentConfig,
    Service,
    Notification,
)

# =========================
# CATEGORY
# =========================
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("nom", "date_ajout")


# =========================
# LICENCE
# =========================
@admin.register(Licence)
class LicenceAdmin(admin.ModelAdmin):
    list_display = ("nom", "prix", "category", "date_ajout")
    list_editable = ("prix",)


# =========================
# SERVICE IMEI
# =========================
@admin.register(ServiceImei)
class ServiceImeiAdmin(admin.ModelAdmin):
    list_display = ("nom", "prix", "category", "date_ajout")
    list_editable = ("prix",)


# =========================
# HISTORIQUE (LECTURE SEULE)
# =========================
@admin.register(Historique)
class HistoriqueAdmin(admin.ModelAdmin):
    list_display = ("user", "nom_service", "prix", "statut", "date")
    readonly_fields = ("user", "nom_service", "prix", "statut", "date")


# =========================
# WALLET
# =========================
@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ("user", "solde")
    readonly_fields = ("user",)


# =========================
# ACTION : VALIDER COMMANDE
# =========================
def valider_commande(modeladmin, request, queryset):
    count = 0
    for c in queryset:
        if c.statut == "attente":
            c.statut = "succes"
            c.save()

            Historique.objects.create(
                user=c.user,
                nom_service=c.nom_produit,
                prix=c.prix,
                statut="succes",
            )

            # 📧 EMAIL UTILISATEUR
            send_mail(
                subject="✅ Commande validée - SK Serveur",
                message=(
                    f"Bonjour {c.user.username},\n\n"
                    f"Votre commande '{c.nom_produit}' a été VALIDÉE avec succès.\n"
                    f"Montant : {c.prix} FCFA\n\n"
                    f"Merci pour votre confiance.\n"
                    f"— SK Serveur"
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[c.user.email],
                fail_silently=True,
            )

            count += 1

    messages.success(request, f"{count} commande(s) validée(s).")


# =========================
# ACTION : REFUSER COMMANDE
# =========================
def refuser_commande(modeladmin, request, queryset):
    count = 0
    for c in queryset:
        if c.statut == "attente":
            c.statut = "refuse"
            c.save()

            # 💰 remboursement
            wallet, _ = Wallet.objects.get_or_create(user=c.user)
            wallet.solde += c.prix
            wallet.save()

            Historique.objects.create(
                user=c.user,
                nom_service=c.nom_produit,
                prix=c.prix,
                statut="echec",
            )

            # 📧 EMAIL UTILISATEUR
            send_mail(
                subject="❌ Commande refusée - SK Serveur",
                message=(
                    f"Bonjour {c.user.username},\n\n"
                    f"Votre commande '{c.nom_produit}' a été REFUSÉE.\n"
                    f"Le montant de {c.prix} FCFA a été remboursé dans votre solde.\n\n"
                    f"— SK Serveur"
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[c.user.email],
                fail_silently=True,
            )

            count += 1

    messages.warning(
        request,
        f"{count} commande(s) refusée(s) et remboursée(s)."
    )


# =========================
# COMMANDE
# =========================
@admin.register(Commande)
class CommandeAdmin(admin.ModelAdmin):
    list_display = ("user", "nom_produit", "prix", "statut", "date")
    list_filter = ("statut",)
    readonly_fields = ("user", "nom_produit", "prix", "date")
    actions = [valider_commande, refuser_commande]


# =========================
# PAYMENT CONFIG
# =========================
@admin.register(PaymentConfig)
class PaymentConfigAdmin(admin.ModelAdmin):
    list_display = ("methode", "numero", "actif")
    list_editable = ("numero", "actif")


# =========================
# USERS
# =========================
class CustomUserAdmin(UserAdmin):
    pass


# =========================
# ACTION : VALIDER TRANSACTION (RECHARGE)
# =========================
def valider_transaction(modeladmin, request, queryset):
    count = 0

    for t in queryset:

        if t.statut == "attente":

            t.statut = "valide"
            t.save()

            wallet, _ = Wallet.objects.get_or_create(user=t.user)
            wallet.solde += t.montant
            wallet.save()

            # MESSAGE DANS LE SITE
            Notification.objects.create(
                user=t.user,
                message=f"Votre compte a été crédité de {t.montant} FCFA"
            )

            # EMAIL UTILISATEUR
            send_mail(
                subject="💰 Compte crédité - SK Serveur",
                message=(
                    f"Bonjour {t.user.username},\n\n"
                    f"Votre compte SK Serveur vient d'être crédité.\n\n"
                    f"Montant ajouté : {t.montant} FCFA\n"
                    f"Nouveau solde disponible sur votre compte.\n\n"
                    f"Merci d'utiliser SK Serveur."
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[t.user.email],
                fail_silently=True
            )

            count += 1

    messages.success(
        request,
        f"{count} recharge(s) validée(s) et solde crédité."
    )


# =========================
# ACTION : REFUSER TRANSACTION
# =========================
def refuser_transaction(modeladmin, request, queryset):
    count = 0
    for t in queryset:
        if t.statut == "attente":
            t.statut = "refuse"
            t.save()
            count += 1

    messages.warning(
        request,
        f"{count} recharge(s) refusée(s)."
    )


# =========================
# TRANSACTION (ADMIN)
# =========================
@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("user", "montant", "methode", "reference", "statut", "date")
    list_filter = ("statut", "methode")
    readonly_fields = ("user", "montant", "methode", "reference", "date")
    actions = [valider_transaction, refuser_transaction]




from .models import CustomField, CommandeFieldValue


@admin.register(CustomField)
class CustomFieldAdmin(admin.ModelAdmin):
    list_display = ("nom", "type", "obligatoire", "category")
    list_filter = ("category", "type")



@admin.register(CommandeFieldValue)
class CommandeFieldValueAdmin(admin.ModelAdmin):
    list_display = ("commande", "field", "value")



def envoyer_email_service(user, service_nom):

    subject = "🚀 Nouveau service disponible - SK Serveur"

    text_content = f"""
Bonjour {user.username},

Un nouveau service est disponible :

{service_nom}

Connectez-vous sur SK Serveur pour le découvrir.
"""

    html_content = f"""
    <html>
    <body style="font-family:Arial;background:#0b0f17;color:white;padding:20px">

        <div style="
        max-width:600px;
        margin:auto;
        background:#111827;
        padding:30px;
        border-radius:12px;
        text-align:center;
        ">

            <h1 style="color:#4e8cff;">🚀 Nouveau service</h1>

            <p style="font-size:16px;">
            Bonjour <b>{user.username}</b>
            </p>

            <p>
            Un nouveau service vient d'être ajouté sur <b>SK Serveur</b>
            </p>

            <div style="
            background:#0b0f17;
            padding:15px;
            border-radius:8px;
            margin:20px 0;
            font-size:18px;
            color:#2bd3ff;
            ">

            {service_nom}

            </div>

            <a href="https://sk-serveur.onrender.com"
            style="
            display:inline-block;
            padding:12px 25px;
            background:#4e8cff;
            color:white;
            text-decoration:none;
            border-radius:8px;
            font-weight:bold;
            ">

            Voir le service

            </a>

            <p style="margin-top:30px;font-size:13px;color:#9ca3af">
            Merci d'utiliser SK Serveur
            </p>

        </div>

    </body>
    </html>
    """

    email = EmailMultiAlternatives(
        subject,
        text_content,
        settings.DEFAULT_FROM_EMAIL,
        [user.email]
    )

    email.attach_alternative(html_content, "text/html")
    email.send()


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):

    list_display = (
        "nom",
        "prix",
        "prix_variable",
        "category",
        "demande_email",
        "demande_username",
        "demande_imei",
        "demande_photo",
    )

    list_filter = ("category",)
    search_fields = ("nom", "description")

    def save_model(self, request, obj, form, change):

        is_new = not change

        super().save_model(request, obj, form, change)

        if is_new:

            users = User.objects.exclude(email__isnull=True).exclude(email="")

            for user in users:

                # notification site
                Notification.objects.create(
                    user=user,
                    message=f"Nouveau service disponible : {obj.nom}"
                )

                # email utilisateur
                threading.Thread(
                target=envoyer_email_service,
                args=(user, obj.nom)
            ).start()




admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)
