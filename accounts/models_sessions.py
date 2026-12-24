# -*- coding: utf-8 -*-
# accounts/models_sessions.py   [UPGRADE-ADMIN]
"""
Suivi des sessions utilisateurs (qui est connecté, depuis quelle IP, etc.).

Une ligne = une session Django (clé = django_session.session_key).
La table est alimentée par accounts.middleware.UserActivityMiddleware.
"""
from django.conf import settings
from django.db import models
from django.utils import timezone


class UserSession(models.Model):
    END_LOGOUT = 'logout'
    END_FORCED = 'forced'
    END_BLOCKED = 'blocked'
    END_EXPIRED = 'expired'
    END_REASONS = [
        (END_LOGOUT, 'Déconnexion volontaire'),
        (END_FORCED, 'Déconnecté par un administrateur'),
        (END_BLOCKED, 'Compte bloqué par un administrateur'),
        (END_EXPIRED, 'Session expirée'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='tracked_sessions', verbose_name='Utilisateur',
    )
    session_key = models.CharField('N° de session', max_length=40, unique=True)
    ip_address = models.GenericIPAddressField('Adresse IP', null=True, blank=True)
    user_agent = models.CharField('Navigateur', max_length=400, blank=True, default='')
    login_at = models.DateTimeField('Connexion', default=timezone.now)
    last_activity = models.DateTimeField('Dernière activité', default=timezone.now, db_index=True)
    last_path = models.CharField('Dernière page', max_length=255, blank=True, default='')
    request_count = models.PositiveIntegerField('Nombre de requêtes', default=0)
    ended_at = models.DateTimeField('Fin de session', null=True, blank=True)
    end_reason = models.CharField('Motif de fin', max_length=10, blank=True, default='',
                                  choices=END_REASONS)
    ended_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='+', verbose_name='Terminée par',
    )
    notified = models.BooleanField('Utilisateur informé', default=False)

    class Meta:
        ordering = ['-last_activity']
        verbose_name = 'Session utilisateur'
        verbose_name_plural = 'Sessions utilisateurs'

    def __str__(self):
        return f'{self.user_id} @ {self.ip_address or "?"} ({self.session_key[:8]}…)'
