from datetime import timedelta
import requests
import logging
from requests.exceptions import RequestException
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import RegisterForm
from .models import Player, PlayerVisibility, Result, UserProfile

API = settings.API_BASE_URL

logger = logging.getLogger(__name__)

# Create your views here.
def _read_json(resp):
    try:
        return resp.json()
    except ValueError:
        logger.error("Non-JSON response from FastAPI: status=%s ctype=%s body=%r",
                     resp.status_code, resp.headers.get("Content-Type"),
                     resp.text[:500])
        return None

def index(request):
    return render(request, 'index.html')

def results(request):
    return render(request, 'results.html')

def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('profile')
    else:
        form = RegisterForm()
    return render(request, 'cabinet/register.html', {'form': form})


def _api_headers(request):
    token = request.session.get("parent_token")
    if not token:
        return None
    return {"Authorization": f"Bearer {token}"}


def cabinet_login(request):
    if request.method == "POST":
        try:
            resp = requests.post(
                f"{API}/auth/login",
                json={"email": request.POST["email"],
                      "password": request.POST["password"]},
                timeout=10,
            )
        except RequestException:
            logger.exception("FastAPI login unreachable")
            messages.error(request, "Сервис авторизации недоступен")
            return render(request, "cabinet/login.html")

        data = _read_json(resp)
        if resp.status_code == 200 and data:
            request.session["parent_token"] = data["access_token"]
            return redirect("cabinet_profile")

        detail = (data or {}).get("detail")
        if isinstance(detail, list):
            detail = "; ".join(f"{e.get('loc',['?'])[-1]}: {e.get('msg','')}"
                               for e in detail)
        messages.error(request, detail or f"Ошибка входа (HTTP {resp.status_code})")
    return render(request, "cabinet/login.html")


def cabinet_register(request):
    if request.method == "POST":
        resp = requests.post(
            f"{API}/auth/register",
            json={
                "email": request.POST["email"],
                "password": request.POST["password"],
                "full_name": request.POST["full_name"],
                "phone": request.POST["phone"],
                "invite_code": request.POST["invite_code"],
            },
        )
        if resp.status_code == 200:
            request.session["parent_token"] = resp.json()["access_token"]
            return redirect("cabinet_profile")
        messages.error(request, resp.json().get("detail", "Ошибка регистрации"))
    return render(request, "cabinet/register.html")


def cabinet_profile(request):
    headers = _api_headers(request)
    if not headers:
        return redirect("cabinet_login")

    player = requests.get(f"{API}/me/player", headers=headers).json()
    return render(request, "cabinet/profile.html", {"player": player})


def cabinet_results(request):
    headers = _api_headers(request)
    if not headers:
        return redirect("cabinet_login")

    results = requests.get(f"{API}/me/player/results", headers=headers).json()
    return render(request, "cabinet/results.html", {"results": results})


def cabinet_progress(request):
    headers = _api_headers(request)
    if not headers:
        return redirect("cabinet_login")

    progress = requests.get(f"{API}/me/player/progress", headers=headers).json()
    return render(request, "cabinet/progress.html", {"progress": progress})


@login_required
def profile(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    players = []
    if profile.player:
        players.append(profile.player)
    history = []
    for player in players:
        results = Result.objects.filter(player=player).order_by('-test_date')
        visibility = PlayerVisibility.objects.filter(player=player).first()
        history.append({
            'player': player,
            'results': results,
            'visibility': visibility,
        })
    return render(request, 'profile.html', {'history': history})


@login_required
def hide_card_payment(request, player_id):
    player = get_object_or_404(Player, pk=player_id)

    user_profile = UserProfile.objects.filter(user=request.user).first()
    if not user_profile or user_profile.player_id != player.id:
        return redirect('profile')

    if request.method == 'POST':
        # TODO: заменить на реальный вызов ЮKassa.
        # В вебхуке после оплаты нужно снова выполнить этот блок.
        visibility, _ = PlayerVisibility.objects.get_or_create(player=player)
        visibility.is_hidden = True
        visibility.hidden_until = timezone.now() + timedelta(days=365)
        visibility.payment_id = 'MOCK_PAYMENT_500RUB'
        visibility.save()
        return redirect('profile')

    return render(request, 'payment/hide_card.html', {'player': player})


def visible_players_queryset():
    """Возвращает игроков, у которых карточка не скрыта (или срок истёк)."""
    now = timezone.now()
    return Player.objects.exclude(
        Q(visibility__is_hidden=True) &
        (Q(visibility__hidden_until__isnull=True) | Q(visibility__hidden_until__gt=now))
    )
    

def pay_hide_player(request):
    headers = _api_headers(request)
    if not headers:
        return redirect("cabinet_login")
    resp = requests.post(f"{API}/payments/hide", headers=headers)
    if resp.status_code == 200:
        return redirect(resp.json()["confirmation_url"])
    messages.error(request, "Не удалось создать платёж")
    return redirect("cabinet_profile")


def cabinet_logout(request):
    request.session.pop("parent_token", None)
    return redirect("cabinet_login")