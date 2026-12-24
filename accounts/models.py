# accounts/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models

class CustomUser(AbstractUser):
    phone = models.CharField("Téléphone", max_length=20, blank=True, null=True)
    address = models.TextField("Adresse", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.username

    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"

# [UPGRADE-ADMIN] suivi des sessions
from .models_sessions import UserSession  # noqa: E402,F401
