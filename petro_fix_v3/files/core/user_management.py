# -*- coding: utf-8 -*-
# core/user_management.py   [FIX-USERS]
"""
Gestion des utilisateurs (création / modification / suppression).

Corrige : « NameError: name 'validate_password' is not defined » à /core/users/create/
et professionnalise l'écran :

  * mot de passe : saisi par l'administrateur (avec confirmation) OU généré aléatoirement
    (``secrets``) — plus de mot de passe fixe 'TempPass123!' identique pour tout le monde ;
    dans les deux cas il est contrôlé par les validateurs Django (AUTH_PASSWORD_VALIDATORS) ;
  * validation : identifiant obligatoire + format Django + unicité (insensible à la casse),
    e-mail valide et unique, plus de MultiValueDictKeyError si un champ manque ;
  * les valeurs saisies sont conservées en cas d'erreur ;
  * modification : réinitialisation du mot de passe possible, un administrateur ne peut pas se
    désactiver lui-même ;
  * suppression : impossible de supprimer son propre compte ni le dernier super-utilisateur actif ;
  * journalisation (logger « core.users »).

Ces vues remplacent celles de core/views.py (réexportées à la fin de ce fichier-là).
"""
import logging
import secrets
import string

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import CustomUser
from .models import Page, PermissionMatrix

logger = logging.getLogger('core.users')

TEMPLATE = 'core/user_form.html'
PASSWORD_LENGTH = 12


# ---------------------------------------------------------------------------
# Droits (même logique que le reste du module : page « users » + matrice de permissions)
# ---------------------------------------------------------------------------
def _allowed(request, flag):
    try:
        page = Page.objects.get(url_name='users')
        perm = PermissionMatrix.objects.get(user=request.user, page=page)
    except (Page.DoesNotExist, PermissionMatrix.DoesNotExist):
        return False
    return bool(getattr(perm, flag, False))


# ---------------------------------------------------------------------------
# Mots de passe
# ---------------------------------------------------------------------------
def generate_temp_password(user=None, length=PASSWORD_LENGTH):
    """Mot de passe aléatoire (majuscule, minuscule, chiffre, symbole) accepté par les validateurs Django."""
    symbols = '!@#$%*-_+='
    alphabet = string.ascii_letters + string.digits + symbols
    for _ in range(50):
        pwd = ''.join(secrets.choice(alphabet) for _ in range(length))
        if not (any(c.islower() for c in pwd) and any(c.isupper() for c in pwd)
                and any(c.isdigit() for c in pwd) and any(c in symbols for c in pwd)):
            continue
        try:
            validate_password(pwd, user=user)
        except ValidationError:
            continue
        return pwd
    raise RuntimeError("Impossible de générer un mot de passe conforme aux validateurs de mot de passe")


def _clean(request):
    g = request.POST.get
    return {
        'username': (g('username') or '').strip(),
        'first_name': (g('first_name') or '').strip(),
        'last_name': (g('last_name') or '').strip(),
        'email': (g('email') or '').strip(),
        'phone': (g('phone') or '').strip(),
        'address': (g('address') or '').strip(),
        'is_active': 'is_active' in request.POST,
        'is_staff': 'is_staff' in request.POST,
    }


def _validate_identity(f, exclude_pk=None):
    errors = []
    username = f['username']
    if not username:
        errors.append("L'identifiant est obligatoire.")
    else:
        try:
            CustomUser._meta.get_field('username').run_validators(username)
        except ValidationError as e:
            errors.extend(e.messages)
        qs = CustomUser.objects.filter(username__iexact=username)
        if exclude_pk:
            qs = qs.exclude(pk=exclude_pk)
        if qs.exists():
            errors.append("Cet identifiant est déjà utilisé.")
    if f['email']:
        try:
            validate_email(f['email'])
        except ValidationError:
            errors.append("Adresse e-mail invalide.")
        else:
            qs = CustomUser.objects.filter(email__iexact=f['email'])
            if exclude_pk:
                qs = qs.exclude(pk=exclude_pk)
            if qs.exists():
                errors.append("Cette adresse e-mail est déjà utilisée par un autre compte.")
    if len(f['phone']) > 20:
        errors.append("Le téléphone ne doit pas dépasser 20 caractères.")
    return errors


def _flash_errors(request, errors):
    for e in errors:
        messages.error(request, e)


def _ctx(title, f, edit_user=None):
    return {'title': title, 'f': f, 'edit_user': edit_user}


# ---------------------------------------------------------------------------
# Création
# ---------------------------------------------------------------------------
@login_required
def user_create_view(request):
    if not _allowed(request, 'can_insert'):
        return redirect('core:forbidden')

    blank = {'username': '', 'first_name': '', 'last_name': '', 'email': '', 'phone': '',
             'address': '', 'is_active': True, 'is_staff': False}
    if request.method != 'POST':
        return render(request, TEMPLATE, _ctx('Créer un nouvel utilisateur', blank))

    f = _clean(request)
    errors = _validate_identity(f)

    password1 = request.POST.get('password1') or ''
    password2 = request.POST.get('password2') or ''
    candidate = CustomUser(username=f['username'], first_name=f['first_name'],
                           last_name=f['last_name'], email=f['email'])
    generated = False
    if password1 or password2:
        if password1 != password2:
            errors.append("Les deux mots de passe ne correspondent pas.")
        else:
            try:
                validate_password(password1, user=candidate)
            except ValidationError as e:
                errors.append("Mot de passe non conforme : " + ' '.join(e.messages))
        password = password1
    else:
        try:
            password = generate_temp_password(user=candidate)
            generated = True
        except RuntimeError as e:
            errors.append(str(e))
            password = ''

    if errors:
        _flash_errors(request, errors)
        return render(request, TEMPLATE, _ctx('Créer un nouvel utilisateur', f))

    try:
        with transaction.atomic():
            user = CustomUser.objects.create_user(
                username=f['username'], email=f['email'], password=password,
                first_name=f['first_name'], last_name=f['last_name'],
                phone=f['phone'] or None, address=f['address'] or None,
                is_active=f['is_active'], is_staff=f['is_staff'])
    except IntegrityError:
        messages.error(request, "Création impossible : cet identifiant existe déjà.")
        return render(request, TEMPLATE, _ctx('Créer un nouvel utilisateur', f))

    logger.info("Utilisateur '%s' créé par '%s'", user.username, request.user.username)
    if generated:
        messages.success(request, "Utilisateur %s créé. Mot de passe temporaire : %s  "
                                  "(à communiquer à l'utilisateur — il ne sera plus affiché)." % (user.username, password))
    else:
        messages.success(request, "Utilisateur %s créé." % user.username)
    return redirect('core:user_list')


# ---------------------------------------------------------------------------
# Modification
# ---------------------------------------------------------------------------
@login_required
def user_edit_view(request, user_id):
    user = get_object_or_404(CustomUser, id=user_id)
    if not _allowed(request, 'can_update'):
        return redirect('core:forbidden')

    title = 'Modifier l’utilisateur : %s' % user.username
    current = {'username': user.username, 'first_name': user.first_name, 'last_name': user.last_name,
               'email': user.email, 'phone': user.phone or '', 'address': user.address or '',
               'is_active': user.is_active, 'is_staff': user.is_staff}
    if request.method != 'POST':
        return render(request, TEMPLATE, _ctx(title, current, user))

    f = _clean(request)
    errors = _validate_identity(f, exclude_pk=user.pk)
    if user.pk == request.user.pk and not f['is_active']:
        errors.append("Vous ne pouvez pas désactiver votre propre compte.")
    if user.pk == request.user.pk and user.is_staff and not f['is_staff']:
        errors.append("Vous ne pouvez pas retirer vos propres droits d'administrateur.")

    new_password = None
    if 'reset_password' in request.POST:
        try:
            new_password = generate_temp_password(user=user)
        except RuntimeError as e:
            errors.append(str(e))

    if errors:
        _flash_errors(request, errors)
        return render(request, TEMPLATE, _ctx(title, f, user))

    user.username, user.first_name, user.last_name = f['username'], f['first_name'], f['last_name']
    user.email, user.phone, user.address = f['email'], f['phone'] or None, f['address'] or None
    user.is_active, user.is_staff = f['is_active'], f['is_staff']
    if new_password:
        user.set_password(new_password)
    try:
        with transaction.atomic():
            user.save()
    except IntegrityError:
        messages.error(request, "Enregistrement impossible : cet identifiant existe déjà.")
        return render(request, TEMPLATE, _ctx(title, f, user))

    logger.info("Utilisateur '%s' modifié par '%s'%s", user.username, request.user.username,
                ' (mot de passe réinitialisé)' if new_password else '')
    if new_password:
        messages.success(request, "Utilisateur %s mis à jour. Nouveau mot de passe temporaire : %s  "
                                  "(il ne sera plus affiché)." % (user.username, new_password))
    else:
        messages.success(request, "Utilisateur %s mis à jour." % user.username)
    return redirect('core:user_list')


# ---------------------------------------------------------------------------
# Suppression
# ---------------------------------------------------------------------------
@login_required
def user_delete_view(request, user_id):
    user = get_object_or_404(CustomUser, id=user_id)
    if not _allowed(request, 'can_delete'):
        return redirect('core:forbidden')

    problem = None
    if user.pk == request.user.pk:
        problem = "Vous ne pouvez pas supprimer votre propre compte."
    elif user.is_superuser and not CustomUser.objects.filter(is_superuser=True, is_active=True).exclude(pk=user.pk).exists():
        problem = "Impossible de supprimer le dernier super-utilisateur actif."
    if problem:
        messages.error(request, problem)
        return redirect('core:user_list')

    if request.method == 'POST':
        username = user.username
        user.delete()
        logger.warning("Utilisateur '%s' supprimé par '%s'", username, request.user.username)
        messages.success(request, "Utilisateur %s supprimé." % username)
        return redirect('core:user_list')

    return render(request, 'core/user_confirm_delete.html', {
        'user': user,
        'title': 'Confirmer la suppression'
    })
