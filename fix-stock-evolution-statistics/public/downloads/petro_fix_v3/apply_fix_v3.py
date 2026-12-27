#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
apply_fix_v3.py  —  correctifs Pétro Dashboard (stock reconstitué / stock_evolution / utilisateurs)

Usage (Windows) :
    1. copiez le dossier  petro_fix_v3  à la racine du projet (là où se trouve manage.py)
    2. arrêtez le serveur Django
    3. python petro_fix_v3\\apply_fix_v3.py
    4. python manage.py migrate
    5. python fill_stock_evolution.py --diagnose      (facultatif : codes article en double casse/accent)
    6. python fill_stock_evolution.py --full
    7. relancez le serveur, puis Ctrl+F5 dans le navigateur

Le script est IDEMPOTENT (peut être relancé) et sauvegarde chaque fichier modifié dans
_backup_fix_v3/<date-heure>/ avant d'y toucher.   --dry-run : n'écrit rien.
"""
import datetime
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FILES = os.path.join(HERE, 'files')
DRY = '--dry-run' in sys.argv
STAMP = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
BACKUP = os.path.join(ROOT, '_backup_fix_v3', STAMP)
MARK = '[STOCK-V3]'
changed = []


def log(msg):
    print(msg)


def read(path):
    with open(path, 'r', encoding='utf-8', newline='') as fh:
        raw = fh.read()
    nl = '\r\n' if '\r\n' in raw else '\n'
    return raw.replace('\r\n', '\n'), nl


def write(path, text, nl):
    if DRY:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='') as fh:
        fh.write(text.replace('\n', nl))


def backup(rel):
    src = os.path.join(ROOT, rel)
    if DRY or not os.path.exists(src):
        return
    dst = os.path.join(BACKUP, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


# ---------------------------------------------------------------------------
# 1) fichiers remplacés en entier
# ---------------------------------------------------------------------------
REPLACE = [
    'core/stock_ledger.py',
    'core/management/commands/fill_stock_evolution.py',
    'fill_stock_evolution.py',
    'core/user_management.py',
    'apps/articles/stats_smart.py',
    'apps/articles/templates/articles/_stats_smart_js.html',
    'templates/core/user_form.html',
]


def replace_files():
    for rel in REPLACE:
        src = os.path.join(FILES, *rel.split('/'))
        dst = os.path.join(ROOT, *rel.split('/'))
        if not os.path.exists(os.path.dirname(dst)):
            log('  ! dossier introuvable, ignoré : %s' % rel)
            continue
        new, nl_new = read(src)
        nl = nl_new
        if os.path.exists(dst):
            old, nl = read(dst)
            if old == new:
                log('  = inchangé       %s' % rel)
                continue
        backup(rel)
        write(dst, new, nl)
        changed.append(rel)
        log('  + remplacé       %s' % rel)


# ---------------------------------------------------------------------------
# 2) core/views.py : import manquant + vues utilisateurs
# ---------------------------------------------------------------------------
def patch_views():
    rel = 'core/views.py'
    path = os.path.join(ROOT, rel)
    text, nl = read(path)
    orig = text
    imp = 'from django.contrib.auth.password_validation import validate_password'
    if imp not in text:
        anchor = 'from django.core.exceptions import ValidationError'
        if anchor in text:
            text = text.replace(anchor, anchor + '\n' + imp + '  # ' + MARK + ' (NameError validate_password)', 1)
        else:
            text = imp + '  # ' + MARK + '\n' + text
    tail = '# ' + MARK + ' vues de gestion des utilisateurs'
    if tail not in text:
        text = text.rstrip('\n') + '\n\n\n' + tail + ' (remplacent les anciennes définitions ci-dessus)\n' \
            'from .user_management import user_create_view, user_edit_view, user_delete_view  # noqa: E402,F401\n'
    if text != orig:
        backup(rel)
        write(path, text, nl)
        changed.append(rel)
        log('  + patché         %s' % rel)
    else:
        log('  = inchangé       %s' % rel)


def patch_users_app_views():
    """apps/users/views.py : mêmes vues que core (évite deux implémentations divergentes)."""
    rel = 'apps/users/views.py'
    path = os.path.join(ROOT, *rel.split('/'))
    if not os.path.exists(path):
        return
    text, nl = read(path)
    tail = '# ' + MARK + ' vues utilisateurs unifiées'
    if tail in text:
        log('  = inchangé       %s' % rel)
        return
    backup(rel)
    text = text.rstrip('\n') + '\n\n\n' + tail + ' (remplacent les définitions ci-dessus)\n' \
        'from core.user_management import user_create_view, user_edit_view, user_delete_view  # noqa: E402,F401\n'
    write(path, text, nl)
    changed.append(rel)
    log('  + patché         %s' % rel)


# ---------------------------------------------------------------------------
# 3) core/models.py : stock_evolution_workflow (+ num_bon…) et index num_bon
# ---------------------------------------------------------------------------
WORKFLOW_MODEL = '''class StockEvolutionWorkflow(models.Model):
    """Copie de diagnostic de stock_evolution pour une session d'écran (même structure + num_bon)  # [STOCK-V3]"""
    session_id = models.CharField(max_length=100, db_index=True)
    cod_art = models.CharField(max_length=50)
    date_b = models.DateField()
    stock_value = models.DecimalField(max_digits=15, decimal_places=3)           # stock APRÈS le mouvement
    stock_before = models.DecimalField(max_digits=15, decimal_places=3, null=True, blank=True)
    movement_type = models.CharField(max_length=50, blank=True, null=True)
    movement_qty = models.DecimalField(max_digits=15, decimal_places=3, default=0)
    nature_bon = models.CharField(max_length=50, blank=True, null=True)
    class_cout = models.CharField(max_length=50, blank=True, null=True)
    num_bon = models.CharField(max_length=40, blank=True, null=True, db_index=True)   # jointure SQL avec fiche_ebc.num / Etat_bX.numero_bon
    val_art = models.CharField(max_length=10, default='1')
    nat_stock = models.CharField(max_length=10, default='1')
    seq = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'stock_evolution_workflow'
        ordering = ['-date_b']
        indexes = [
            models.Index(fields=['session_id', 'cod_art']),
            models.Index(fields=['cod_art', 'num_bon'], name='stock_wf_art_num_idx'),
        ]

    def __str__(self):
        return f"{self.cod_art} - {self.date_b} - {self.stock_value}"


'''

MIGRATION = '''# -*- coding: utf-8 -*-
# [STOCK-V3] N° de bon (num_bon) dans stock_evolution_workflow + index de jointure
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '%(prev)s'),
    ]

    operations = [
        migrations.AddField(model_name='stockevolutionworkflow', name='num_bon',
                            field=models.CharField(blank=True, db_index=True, max_length=40, null=True)),
        migrations.AddField(model_name='stockevolutionworkflow', name='stock_before',
                            field=models.DecimalField(blank=True, decimal_places=3, max_digits=15, null=True)),
        migrations.AddField(model_name='stockevolutionworkflow', name='val_art',
                            field=models.CharField(default='1', max_length=10)),
        migrations.AddField(model_name='stockevolutionworkflow', name='nat_stock',
                            field=models.CharField(default='1', max_length=10)),
        migrations.AddField(model_name='stockevolutionworkflow', name='seq',
                            field=models.PositiveIntegerField(default=0)),
        migrations.AlterField(model_name='stockevolutionworkflow', name='stock_value',
                              field=models.DecimalField(decimal_places=3, max_digits=15)),
        migrations.AlterField(model_name='stockevolutionworkflow', name='movement_qty',
                              field=models.DecimalField(decimal_places=3, default=0, max_digits=15)),
        migrations.AddIndex(model_name='stockevolutionworkflow',
                            index=models.Index(fields=['cod_art', 'num_bon'], name='stock_wf_art_num_idx')),
        migrations.AddIndex(model_name='stockevolution',
                            index=models.Index(fields=['cod_art', 'num_bon'], name='stock_evol_art_num_idx')),
    ]
'''


def patch_models():
    rel = 'core/models.py'
    path = os.path.join(ROOT, rel)
    text, nl = read(path)
    orig = text
    if 'stock_wf_art_num_idx' not in text:
        m = re.search(r'class StockEvolutionWorkflow\(models\.Model\):.*?(?=^class StockEvolution\(models\.Model\):)',
                      text, re.S | re.M)
        if not m:
            log('  ! StockEvolutionWorkflow introuvable dans core/models.py : à adapter à la main')
            return False
        text = text[:m.start()] + WORKFLOW_MODEL + text[m.end():]
    anchor = "models.Index(fields=['cod_art', 'seq'], name='stock_evol_art_seq_idx'),"
    if 'stock_evol_art_num_idx' not in text:
        if anchor in text:
            text = text.replace(anchor, anchor + "\n            models.Index(fields=['cod_art', 'num_bon'], name='stock_evol_art_num_idx'),", 1)
        else:
            log("  ! index stock_evolution(cod_art, num_bon) non ajouté (ancre introuvable)")
    if text != orig:
        backup(rel)
        write(path, text, nl)
        changed.append(rel)
        log('  + patché         %s' % rel)
        return True
    log('  = inchangé       %s' % rel)
    return False


def write_migration():
    mdir = os.path.join(ROOT, 'core', 'migrations')
    existing = sorted(f for f in os.listdir(mdir) if re.match(r'^\d{4}_.*\.py$', f))
    if any('stock_ledger_v3' in f for f in existing):
        log('  = migration déjà présente')
        return
    last = existing[-1]
    num = int(last[:4]) + 1
    name = '%04d_stock_ledger_v3' % num
    if DRY:
        log('  + migration      core/migrations/%s.py (dépend de %s)' % (name, last[:-3]))
        return
    with open(os.path.join(mdir, name + '.py'), 'w', encoding='utf-8', newline='') as fh:
        fh.write(MIGRATION % {'prev': last[:-3]})
    changed.append('core/migrations/%s.py' % name)
    log('  + migration      core/migrations/%s.py (dépend de %s)' % (name, last[:-3]))


# ---------------------------------------------------------------------------
# 4) settings : mode d'inventaire « auto »
# ---------------------------------------------------------------------------
def patch_settings():
    rel = 'petro_dashboard/settings.py'
    path = os.path.join(ROOT, *rel.split('/'))
    if not os.path.exists(path):
        log('  ! settings introuvable')
        return
    text, nl = read(path)
    orig = text
    text = re.sub(r"^PETRO_STOCK_INV_MODE\s*=\s*['\"]\w+['\"]", "PETRO_STOCK_INV_MODE = 'auto'", text, flags=re.M)
    if 'PETRO_STOCK_INV_MODE' not in text:
        text += "\nPETRO_STOCK_INV_MODE = 'auto'   # 'auto' | 'absolute' | 'delta'  " + MARK + "\n"
    if 'PETRO_STOCK_WORKFLOW_MIRROR' not in text:
        text = text.rstrip('\n') + ("\nPETRO_STOCK_WORKFLOW_MIRROR = True   # copie de diagnostic (avec num_bon) dans "
                                    "stock_evolution_workflow  " + MARK + "\n")
    if text != orig:
        backup(rel)
        write(path, text, nl)
        changed.append(rel)
        log('  + patché         %s' % rel)
    else:
        log('  = inchangé       %s' % rel)


def main():
    if not os.path.exists(os.path.join(ROOT, 'manage.py')):
        print("manage.py introuvable dans %s : copiez le dossier petro_fix_v3 à la racine du projet." % ROOT)
        sys.exit(1)
    print('Projet : %s%s' % (ROOT, '   (DRY-RUN)' if DRY else ''))
    print('\n[1/5] Fichiers remplacés');            replace_files()
    print('\n[2/5] core/views.py (validate_password)');  patch_views(); patch_users_app_views()
    print('\n[3/5] core/models.py (num_bon)');      patch_models()
    print('\n[4/5] Migration');                     write_migration()
    print('\n[5/5] settings.py');                   patch_settings()
    print('\n%d fichier(s) modifié(s).%s' % (len(changed), '' if DRY else '  Sauvegardes : %s' % BACKUP))
    print('''
Étapes suivantes :
    python manage.py migrate
    python fill_stock_evolution.py --diagnose      (facultatif)
    python fill_stock_evolution.py --full
    puis redémarrez le serveur et faites Ctrl+F5 dans le navigateur.''')


if __name__ == '__main__':
    main()
