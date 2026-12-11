from datetime import timedelta

from django.contrib.auth.models import User
from django.db.models import Sum
from django.utils import timezone

from .models import Commande, Transaction, Wallet


def dashboard_stats(request):
    """Real database statistics for the Django admin dashboard only."""
    if request.path.rstrip("/") != "/admin":
        return {}

    today = timezone.localdate()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    chart_counts = [
        Transaction.objects.filter(date__date=day).count() for day in days
    ]
    max_count = max(chart_counts, default=0) or 1

    wallet_total = Wallet.objects.aggregate(total=Sum("solde"))["total"] or 0
    successful_revenue = (
        Commande.objects.filter(statut="succes").aggregate(total=Sum("prix"))["total"]
        or 0
    )
    licence_orders = Commande.objects.filter(type_commande="licence").count()
    service_orders = Commande.objects.filter(type_commande="service").count()
    order_total = licence_orders + service_orders
    denominator = order_total or 1

    return {
        "dashboard_stats": {
            "users": User.objects.count(),
            "orders": Commande.objects.count(),
            "transactions": Transaction.objects.count(),
            "wallet_total": f"{wallet_total:,}".replace(",", " "),
            "revenue": f"{successful_revenue:,}".replace(",", " "),
            "licence_orders": licence_orders,
            "service_orders": service_orders,
            "licence_percent": round(licence_orders * 100 / denominator),
            "service_percent": round(service_orders * 100 / denominator),
            "chart_days": [
                {
                    "label": day.strftime("%d %b"),
                    "count": count,
                    "height": max(5, round(count * 100 / max_count)),
                }
                for day, count in zip(days, chart_counts)
            ],
            "recent_transactions": Transaction.objects.select_related("user").order_by("-date")[:5],
            "today_label": timezone.localtime().strftime("%A %d %B %Y"),
            "time_label": timezone.localtime().strftime("%H:%M"),
        }
    }
