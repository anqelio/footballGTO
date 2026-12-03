from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import UserProfile, Player
from django.db import transaction

class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, label='Email')
    player_id = forms.IntegerField(
        required=False, label='ID игрока',
        help_text='Введите ID, если уже проходили тестирование'
    )

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')

    def clean_player_id(self):
        player_id = self.cleaned_data.get('player_id')
        if player_id:
            if not Player.objects.filter(pk=player_id).exists():
                raise forms.ValidationError('Игрок с таким ID не найден')
        return player_id

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            with transaction.atomic():
                user.save()
                profile, _ = UserProfile.objects.get_or_create(user=user)
                player_id = self.cleaned_data.get('player_id')
                if player_id:
                    profile.player = Player.objects.get(pk=player_id)
                    profile.save()
        return user