# apps/assainissement/apps.py   [ASSAIN]
from django.apps import AppConfig


class AssainissementConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.assainissement'
    label = 'assainissement'
    verbose_name = "Campagnes d'assainissement des stocks"
