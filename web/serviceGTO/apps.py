from django.apps import AppConfig


class ServicegtoConfig(AppConfig):
    name = 'serviceGTO'
    verbose_name = 'Сервис ГТО'
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'serviceGTO'

    def ready(self):
        from . import signals