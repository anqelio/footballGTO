from datetime import timedelta

from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import RegisterForm
from .models import Player, PlayerVisibility, Result, UserProfile

# Create your views here.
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
    return render(request, 'registration/register.html', {'form': form})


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