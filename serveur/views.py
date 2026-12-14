from urllib import request

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.core.mail import send_mail
from django.db.models import Q
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.core.mail import EmailMultiAlternatives
import requests
from django.conf import settings

from django.conf import settings

from .models import (
    Category,
    Licence,
    ServiceImei,
    Wallet,
    Transaction,
    Commande,
    Historique,
    PaymentConfig,
    CommandeFieldValue,
    Service,
    OTP,
    Notification,
)
def generate_otp():
    import random
    return str(random.randint(100000, 999999))

def envoyer_email_otp(user, code):

    subject = "🔐 Code de vérification - SK Serveur"

    text_content = f"""
Bonjour {user.username}

Votre code OTP est : {code}

Ce code expire dans 10 minutes.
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

    <h2 style="color:#4e8cff;">🔐 Vérification de sécurité</h2>

    <p>Bonjour <b>{user.username}</b></p>

    <p>Votre code OTP :</p>

    <div style="
    font-size:32px;
    letter-spacing:6px;
    font-weight:bold;
    background:#0b0f17;
    padding:15px;
    border-radius:10px;
    color:#2bd3ff;
    margin:20px 0;
    ">

    {code}

    </div>

    <p style="font-size:14px;color:#9ca3af">
    Ce code expire dans 10 minutes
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
    email.send(fail_silently=False)
    

def verifier_turnstile(token):

        response = requests.post(
            "https://challenges.cloudflare.com/turnstile/v0/siteverify",
            data={
                "secret": settings.TURNSTILE_SECRET_KEY,
                "response": token,
            },
            timeout=10,
        )

        resultat = response.json()

        return resultat.get("success", False)
            
# =====================================================
# PAGE D’ACCUEIL PUBLIQUE (AVANT CONNEXION)
# =====================================================


def home(request):
    # si connecté → accueil privé
    if request.user.is_authenticated:
        return redirect("accueil")

    query = request.GET.get("q", "").strip()

    categories = Category.objects.prefetch_related(
    "licences",
    "services",              # ServiceImei
    "services_generaux"      # Service
)

    if query:
        categories = categories.filter(
            Q(licences__nom__icontains=query) |
            Q(licences__destription__icontains=query) |
            Q(services__nom__icontains=query) |
            Q(services__destription__icontains=query)
        ).distinct()

    return render(request, "affirche/home.html", {
        "categories": categories,
        "query": query,
    })



# =====================================================
# ACCUEIL PRIVÉ (APRÈS CONNEXION) – DYNAMIQUE PAR CATÉGORIE
# =====================================================

from django.db.models import Q, Prefetch

@login_required
def accueil(request):
    query = request.GET.get("q", "").strip()

    if query:
        # 🔹 éléments filtrés UNIQUEMENT par le mot recherché
        licences_qs = Licence.objects.filter(
            Q(nom__icontains=query) |
            Q(destription__icontains=query)
        )

        services_imei_qs = ServiceImei.objects.filter(
            Q(nom__icontains=query) |
            Q(destription__icontains=query)
        )

        services_generaux_qs = Service.objects.filter(
            Q(nom__icontains=query) |
            Q(description__icontains=query)
        )

        # 🔹 catégories QUI CONTIENNENT AU MOINS UN MATCH
        categories = Category.objects.filter(
            Q(licences__in=licences_qs) |
            Q(services__in=services_imei_qs) |
            Q(services_generaux__in=services_generaux_qs)
        ).distinct().prefetch_related(
            Prefetch("licences", queryset=licences_qs),
            Prefetch("services", queryset=services_imei_qs),
            Prefetch("services_generaux", queryset=services_generaux_qs),
        )

    else:
        # 🔹 pas de recherche → affichage normal
        categories = Category.objects.prefetch_related(
            "licences",
            "services",
            "services_generaux",
        )

    commandes_attente = Commande.objects.filter(
        user=request.user,
        statut="attente"
    ).order_by("-date")

    historiques = Historique.objects.filter(
        user=request.user
    ).order_by("-date")

    wallet, _ = Wallet.objects.get_or_create(user=request.user)
    notifications = Notification.objects.filter(
    user=request.user,
    lu=False
).order_by("-date")

# marquer les notifications comme lues
    for n in notifications:
        n.lu = True
        n.save()
    return render(request, "affirche/accueil.html", {
        "categories": categories,
        "commandes_attente": commandes_attente,
        "historiques": historiques,
        "wallet": wallet,
        "notifications": notifications,
        "query": query,
})



# =====================================================
# PAGE FONDS
# =====================================================
@login_required
def fonds(request):
    wallet, _ = Wallet.objects.get_or_create(user=request.user)

    transactions = Transaction.objects.filter(
        user=request.user
    ).order_by("-date")

    payment_configs = PaymentConfig.objects.filter(actif=True)

    return render(request, "affirche/fonds.html", {
        "wallet": wallet,
        "transactions": transactions,
        "payment_configs": payment_configs,
    })


# =====================================================
# AJOUTER DES FONDS
# =====================================================
@login_required
def ajouter_fonds(request):
    print("🚨 ajouter_fonds APPELÉ 🚨")

    if request.method != "POST":
        print("❌ PAS UN POST")
        return redirect("fonds")

    print("✅ POST DÉTECTÉ")

    montant = request.POST.get("montant")
    methode = request.POST.get("methode")
    reference = request.POST.get("reference")

    print("📦 DONNÉES :", montant, methode, reference)

    if not montant or not methode or not reference:
        print("❌ CHAMPS MANQUANTS")
        messages.error(request, "Tous les champs sont obligatoires.")
        return redirect("fonds")

    transaction = Transaction.objects.create(
        user=request.user,
        montant=int(montant),
        methode=methode,
        reference=reference,
        statut="attente"
    )

    print("✅ TRANSACTION CRÉÉE")

    config = PaymentConfig.objects.filter(
        methode=methode,
        actif=True
    ).first()

    numero = config.numero if config else "NON DÉFINI"

    print("📧 AVANT SEND_MAIL")

    send_mail(
        subject="💰 Nouvelle demande d'ajout de fonds",
        message=(
            f"Utilisateur : {request.user.username}\n"
            f"Email : {request.user.email}\n"
            f"Méthode : {methode}\n"
            f"Numéro : {numero}\n"
            f"Montant : {montant} FCFA\n"
            f"Référence : {reference}"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[settings.ADMIN_EMAIL],
        fail_silently=False,
    )

    print("✅ APRÈS SEND_MAIL")

    messages.success(request, "Demande envoyée. En attente de validation.")
    return redirect("fonds")




# =====================================================
# AUTHENTIFICATION
# =====================================================
from django.utils import timezone
from datetime import timedelta

from django.utils import timezone
from datetime import timedelta

def login_view(request):

    if request.method == "POST":

        username = request.POST.get("username")
        password = request.POST.get("password")
        token = request.POST.get("cf-turnstile-response")
        if not verifier_turnstile(token):
            messages.error(request, "Veuillez valider la vérification de sécurité.")
            return redirect("login")

        user = authenticate(request, username=username, password=password)

        if user:

            # supprimer anciens OTP
            OTP.objects.filter(user=user).delete()

            code = generate_otp()

            OTP.objects.create(
                user=user,
                code=code
            )

            try:
                envoyer_email_otp(user, code)
            except Exception:
                messages.error(
                    request,
                    "Impossible d'envoyer le code de vérification. Vérifiez que votre adresse e-mail est valide ou réessayez plus tard."
                )
                return redirect("login")

            request.session["otp_login_user"] = user.id

            messages.success(request, "Code OTP envoyé par email")

            return redirect("verify_login_otp")

        messages.error(request, "Identifiants incorrects")

    return render(
        request,
        "affirche/login.html",
        {
            "TURNSTILE_SITE_KEY": settings.TURNSTILE_SITE_KEY,
        },
    )

def register_view(request):

    if request.method == "POST":

        username = request.POST["username"]
        email = request.POST["email"]
        password1 = request.POST["password1"]
        password2 = request.POST["password2"]
        token = request.POST.get("cf-turnstile-response")
        if not verifier_turnstile(token):
            messages.error(request, "Veuillez valider la vérification de sécurité.")
            return redirect("register")

        if password1 != password2:
            messages.error(request, "Les mots de passe ne correspondent pas.")
            return redirect("register")

        if User.objects.filter(username=username).exists():
            messages.error(request, "Nom d’utilisateur déjà utilisé.")
            return redirect("register")

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password1,
            is_active=False
        )

        # supprimer anciens OTP
        OTP.objects.filter(user=user).delete()

        code = generate_otp()

        OTP.objects.create(
            user=user,
            code=code
        )

        try:
            envoyer_email_otp(user, code)
        except Exception:
            user.delete()  # supprime le compte créé si l'e-mail n'a pas pu être envoyé
            messages.error(
                request,
                "Impossible d'envoyer le code de vérification. Vérifiez votre adresse e-mail puis réessayez."
            )
            return redirect("register")

        request.session["otp_user"] = user.id

        return redirect("verify_otp")

    return render(
    request,
    "affirche/register.html",
    {
        "TURNSTILE_SITE_KEY": settings.TURNSTILE_SITE_KEY,
    },
)


# =====================================================
# COMMANDE (LICENCE / SERVICE)
# =====================================================
@login_required
def commande(request, type_produit, produit_id):

    # =========================
    # RÉCUPÉRATION PRODUIT
    # =========================
    if type_produit == "licence":
        produit = get_object_or_404(Licence, id=produit_id)
        produit.need_email = True
        produit.need_username = True
        produit.need_imei = False
        produit.need_photo = False

    elif type_produit == "service":
        produit = get_object_or_404(ServiceImei, id=produit_id)
        produit.need_email = True
        produit.need_username = True
        produit.need_imei = True
        produit.need_photo = False

    elif type_produit == "service_general":
        produit = get_object_or_404(Service, id=produit_id)
        produit.need_email = produit.demande_email
        produit.need_username = produit.demande_username
        produit.need_imei = produit.demande_imei
        produit.need_photo = produit.demande_photo

    else:
        messages.error(request, "Produit invalide")
        return redirect("accueil")

    # =========================
    # WALLET
    # =========================
    wallet, _ = Wallet.objects.get_or_create(user=request.user)

    # =========================
    # CHAMPS DYNAMIQUES
    # =========================
    custom_fields = []

    if hasattr(produit, "custom_fields"):
        custom_fields.extend(produit.custom_fields.all())

    if hasattr(produit, "category") and produit.category:
        for field in produit.category.custom_fields.all():
            if field not in custom_fields:
                custom_fields.append(field)

    # =========================
    # POST
    # =========================
    if request.method == "POST":

        total_prix = produit.prix
        custom_text = ""

        # 🔥 MULTIPLICATION SI CHAMP NUMBER
        est_variable = (
            type_produit == "service_general"
            and produit.prix_variable
        )

        quantite = 1

        if est_variable:
            valeur = request.POST.get("quantite", "").strip()

            try:
                quantite = int(valeur)
                if quantite < 1 or quantite > 1000000:
                    raise ValueError
            except (ValueError, TypeError):
                messages.error(request, "Quantité invalide.")
                return redirect(request.path)

        total_prix = produit.prix * quantite

        # 🔴 Vérification solde
        if wallet.solde < total_prix:
            messages.error(request, "Solde insuffisant.")
            return redirect("fonds")

        # 🔥 Débit wallet
        wallet.solde -= total_prix
        wallet.save()

        # =========================
        # CRÉATION COMMANDE
        # =========================
        commande = Commande.objects.create(
            user=request.user,
            type_commande=type_produit,
            nom_produit=produit.nom,
            prix=total_prix,
            quantite=quantite,
            email=request.POST.get("email", ""),
            username_service=request.POST.get("username_service", ""),
            imei=request.POST.get("imei", ""),
            photo_lien=request.POST.get("photo_lien", ""),
            statut="attente"
        )

        # =========================
        # SAUVEGARDE CHAMPS CUSTOM
        # =========================
        for field in custom_fields:
            value = request.POST.get(f"custom_{field.id}")
            if value:
                CommandeFieldValue.objects.create(
                    commande=commande,
                    field=field,
                    value=value
                )
                custom_text += f"{field.nom} : {value}\n"

        # =========================
        # EMAIL ADMIN
        # =========================
        send_mail(
            subject="🛒 Nouvelle commande - SK Serveur",
            message=(
                f"Utilisateur : {request.user.username}\n"
                f"Email compte : {request.user.email}\n\n"
                f"Produit : {commande.nom_produit}\n"
                f"Type : {type_produit}\n"
                f"Prix total : {total_prix} FCFA\n\n"
                f"Email service : {commande.email}\n"
                f"Username : {commande.username_service}\n"
                f"IMEI : {commande.imei}\n"
                f"Photo : {commande.photo_lien}\n\n"
                f"--- CHAMPS PERSONNALISÉS ---\n"
                f"{custom_text if custom_text else 'Aucun'}"
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[settings.ADMIN_EMAIL],
            fail_silently=False,
        )

        messages.success(request, f"Commande envoyée. Total débité : {total_prix} FCFA")

        return redirect("accueil")

    # =========================
    # GET
    # =========================
    return render(request, "affirche/commande.html", {
    "produit": produit,
    "custom_fields": custom_fields,
    "prix_variable": (
        type_produit == "service_general"
        and produit.prix_variable
    )
   })



def verify_otp(request):

    user_id = request.session.get("otp_user")

    if not user_id:
        return redirect("login")

    user = get_object_or_404(User, id=user_id)

    if request.method == "POST":

        code = request.POST.get("otp")

        # sécurité : seulement des chiffres
        if not code.isdigit():
            messages.error(request, "Code OTP invalide")
            return redirect("verify_otp")

        otp = OTP.objects.filter(user=user).last()

        if not otp:
            messages.error(request, "OTP introuvable")
            return redirect("verify_otp")

        if not otp.is_valid():
            messages.error(request, "Code OTP expiré")
            return redirect("verify_otp")

        if otp.code != code:
            messages.error(request, "Code OTP incorrect")
            return redirect("verify_otp")

        user.is_active = True
        user.save()

        # supprimer session OTP
        del request.session["otp_user"]

        messages.success(request, "Compte vérifié avec succès")

        return redirect("login")

    return render(request, "affirche/verify_otp.html")


def verify_login_otp(request):

    user_id = request.session.get("otp_login_user")

    if not user_id:
        return redirect("login")

    user = get_object_or_404(User, id=user_id)

    if request.method == "POST":

        code = request.POST.get("otp")

        # sécurité : seulement chiffres
        if not code.isdigit():
            messages.error(request, "Code OTP invalide")
            return redirect("verify_login_otp")

        otp = OTP.objects.filter(user=user).last()

        if not otp:
            messages.error(request, "OTP introuvable")
            return redirect("verify_login_otp")

        if not otp.is_valid():
            messages.error(request, "Code OTP expiré")
            return redirect("verify_login_otp")

        if otp.code != code:
            messages.error(request, "Code OTP incorrect")
            return redirect("verify_login_otp")

        login(request, user)

        del request.session["otp_login_user"]

        messages.success(request, "Connexion sécurisée")

        return redirect("accueil")

    return render(request, "affirche/verify_otp.html")



def resend_otp(request):

    user_id = request.session.get("otp_user") or request.session.get("otp_login_user")

    if not user_id:
        return redirect("login")

    user = get_object_or_404(User, id=user_id)

    # SUPPRIMER TOUS LES ANCIENS OTP
    OTP.objects.filter(user=user).delete()

    # GENERER NOUVEAU OTP
    code = generate_otp()

    OTP.objects.create(
        user=user,
        code=code
    )

    # ENVOYER EMAIL
    envoyer_email_otp(user, code)

    messages.success(request, "Un nouveau code OTP a été envoyé")

    return redirect(request.META.get("HTTP_REFERER"))
