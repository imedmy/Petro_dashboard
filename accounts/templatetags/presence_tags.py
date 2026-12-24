# -*- coding: utf-8 -*-
# accounts/templatetags/presence_tags.py   [UPGRADE-ADMIN]
from django import template
from django.utils import timezone

from accounts.activity import alive_session_keys, status_of
from accounts.models_sessions import UserSession

register = template.Library()


@register.simple_tag
def presence_map(users):
    """{{ user_id: {'state': 'online'|'idle'|'offline', 'last': datetime|None, 'ip': str} }}"""
    try:
        ids = [u.pk for u in users]
        if not ids:
            return {}
        now = timezone.now()
        alive = alive_session_keys(now)
        result = {i: {'state': 'offline', 'last': None, 'ip': ''} for i in ids}
        rows = (UserSession.objects.filter(user_id__in=ids)
                .order_by('-last_activity')
                .values('user_id', 'session_key', 'last_activity', 'ip_address', 'ended_at')[:2000])
        rank = {'offline': 0, 'idle': 1, 'online': 2}
        for r in rows:
            cur = result[r['user_id']]
            if cur['last'] is None:
                cur['last'], cur['ip'] = r['last_activity'], r['ip_address'] or ''
            if r['ended_at'] is None and r['session_key'] in alive:
                st = status_of(r['last_activity'], now)
                if rank[st] > rank[cur['state']]:
                    cur['state'] = st
        return result
    except Exception:
        return {}


@register.filter
def dict_get(d, key):
    try:
        return d.get(key)
    except Exception:
        return None
