# -*- coding: utf-8 -*-
# accounts/middleware.py   [UPGRADE-ADMIN]
"""
UserActivityMiddleware
----------------------
* enregistre pour chaque session authentifiée : IP, navigateur, dernière page,
  dernière activité, nombre de requêtes ;
* informe l'utilisateur (message sur la page de connexion) lorsqu'un
  administrateur a fermé sa session.

A placer APRES MessageMiddleware et AuthenticationMiddleware dans MIDDLEWARE.
Une erreur de suivi n'interrompt jamais une requête.
"""
import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.signals import user_logged_out
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.db.models import F
from django.dispatch import receiver
from django.utils import timezone

from .activity import client_ip
from .models_sessions import UserSession

logger = logging.getLogger(__name__)

THROTTLE_SECONDS = getattr(settings, 'USER_ACTIVITY_THROTTLE', 15)
IGNORE_PREFIXES = tuple(getattr(settings, 'USER_ACTIVITY_IGNORE_PREFIXES', (
    '/static/', '/media/', '/favicon', '/__debug__',
    '/core/api/notifications',      # interrogé automatiquement toutes les 60 s
    '/users/api/sessions',          # rafraîchissement automatique de l'écran admin
)))


@receiver(user_logged_out)
def _mark_logout(sender, request, user, **kwargs):
    try:
        key = request.session.session_key
        if key:
            UserSession.objects.filter(session_key=key, ended_at__isnull=True).update(
                ended_at=timezone.now(), end_reason=UserSession.END_LOGOUT)
    except Exception:       # pragma: no cover
        logger.debug('logout tracking failed', exc_info=True)


class UserActivityMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            self._notify_if_kicked(request)
        except Exception:   # pragma: no cover
            logger.debug('kick notification failed', exc_info=True)
        response = self.get_response(request)
        try:
            self._track(request)
        except Exception:   # pragma: no cover
            logger.debug('activity tracking failed', exc_info=True)
        return response

    # ------------------------------------------------------------------ #
    @staticmethod
    def _notify_if_kicked(request):
        user = getattr(request, 'user', None)
        if user is not None and user.is_authenticated:
            return
        key = request.COOKIES.get(settings.SESSION_COOKIE_NAME)
        if not key or request.path.startswith(IGNORE_PREFIXES):
            return
        us = (UserSession.objects.filter(session_key=key, notified=False)
              .exclude(end_reason__in=['', UserSession.END_LOGOUT, UserSession.END_EXPIRED]).first())
        if us is None:
            return
        UserSession.objects.filter(pk=us.pk).update(notified=True)
        if us.end_reason == UserSession.END_BLOCKED:
            msg = "Votre compte a été bloqué par un administrateur."
        else:
            msg = "Votre session a été fermée par un administrateur. Veuillez vous reconnecter."
        messages.warning(request, msg)

    @staticmethod
    def _track(request):
        user = getattr(request, 'user', None)
        if user is None or not user.is_authenticated:
            return
        path = request.path
        if path.startswith(IGNORE_PREFIXES):
            return
        session = getattr(request, 'session', None)
        key = session.session_key if session is not None else None
        if not key:
            return
        # une navigation vers une nouvelle page est toujours enregistrée ; les appels AJAX répétés sont limités
        is_page = request.method == 'GET' and 'text/html' in (request.META.get('HTTP_ACCEPT') or '')
        ck = 'ua-throttle:' + key + (':' + str(hash(path)) if is_page else '')
        if not cache.add(ck, 1, THROTTLE_SECONDS):
            return                                  # déjà enregistré il y a < 15 s
        now = timezone.now()
        ip = client_ip(request)
        ua = (request.META.get('HTTP_USER_AGENT') or '')[:400]
        updated = UserSession.objects.filter(session_key=key).update(
            last_activity=now, last_path=path[:255], request_count=F('request_count') + 1,
            ip_address=ip, user_agent=ua)
        if updated:
            return
        try:
            with transaction.atomic():
                UserSession.objects.create(
                    user=user, session_key=key, ip_address=ip, user_agent=ua,
                    login_at=now, last_activity=now, last_path=path[:255], request_count=1)
        except IntegrityError:
            pass
