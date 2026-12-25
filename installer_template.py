#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
===============================================================================
 apply_petro_stock_perm_upgrade.py  —  Mise à niveau de Petro_dashboard (v2)
===============================================================================
 UNE commande applique :

 A) /articles/ -> onglet « Statistiques »
    1. Traitement INTELLIGENT des requêtes SQL lentes (apps/articles/stats_smart.py) :
       cache serveur + stale-while-revalidate, « single-flight », pool borné,
       mode 202 « pending » avec sondage, pré-chauffage dès la sélection d'une ligne,
       annulation des requêtes obsolètes côté navigateur, timeout SQL, journal
       logs/slow_sql.log, index conseillés pour le DBA.
    2. Stock reconstitué CORRIGÉ (méthode « grand-livre » des ERP : solde courant,
       inventaire = ancrage, rapprochement avec STOCK, ligne DRIFT pour tout écart) et
       graphique « Stock » basé sur la table stock_evolution.
    3. fill_stock_evolution.py réécrit et VÉRIFIÉ (--audit) : mode incrémental pour
       les nouveaux mouvements, mode --full, un seul article, dry-run.
       Les nouvelles colonnes de stock_evolution + table stock_evolution_state
       sont créées par migration.

 B) Permissions par MODULE
    1. Tables core_module + core_page enrichie (module, icône, route, motifs de routes).
    2. core_page VIDÉE puis remplacée par les interfaces réelles du système
       (core/page_catalog.py) ; les droits existants sont repris (sauvegarde JSON).
    3. Droits appliqués à chaque requête (PermissionMiddleware) : consultation /
       ajout / modification / suppression, menu latéral généré selon les droits.
    4. Administrateurs (superuser / staff) : TOUS les droits.
    5. Écran « Permissions » refait : matrice par module, cases « tout le module »,
       copie des droits d'un utilisateur, enregistrement groupé.

 Utilisation (depuis la racine du projet, là où se trouve manage.py) :

     python apply_petro_stock_perm_upgrade.py --dry-run     # aperçu, n'écrit rien
     python apply_petro_stock_perm_upgrade.py               # applique
     python apply_petro_stock_perm_upgrade.py --run-fill    # applique + reconstruit stock_evolution
     python apply_petro_stock_perm_upgrade.py --rollback    # restaure les fichiers sauvegardés
     python apply_petro_stock_perm_upgrade.py --extract DIR # extrait les fichiers lisibles

 Options : --skip-stock  --skip-perm  --no-migrate  --no-sync  --no-check

 Chaque fichier modifié est copié dans _upgrade_backup/<date>/ ; le script est idempotent.
 Puis REDÉMARREZ le serveur / le service Windows.
===============================================================================
"""
import argparse
import base64
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import zlib

MARK = '[UPGRADE-V2]'
BACKUP_ROOT = '_upgrade_backup'

# --- Fichiers embarqués : chemin -> (groupe, zlib+base64) --------------------
PAYLOAD = __PAYLOAD__


class C:
    ok, warn, err, info, end = '\033[92m', '\033[93m', '\033[91m', '\033[96m', '\033[0m'


def say(msg, color=''):
    if color and not sys.stdout.isatty():
        color = ''
    print((color or '') + msg + (C.end if color else ''))


def payload_text(rel):
    return zlib.decompress(base64.b64decode(PAYLOAD[rel][1])).decode('utf-8')


def read_text(path):
    with open(path, 'rb') as fh:
        raw = fh.read().decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in raw else '\n'
    return raw.replace('\r\n', '\n'), nl


def write_text(path, text, nl='\n'):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, 'wb') as fh:
        fh.write(text.replace('\n', nl).encode('utf-8'))


class Session:
    def __init__(self, dry):
        self.dry = dry
        self.stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        self.bdir = os.path.join(BACKUP_ROOT, self.stamp)
        self.created, self.modified, self.notes = [], [], []
        self.extra = {}

    def backup(self, rel):
        if self.dry or not os.path.exists(rel):
            return
        dst = os.path.join(self.bdir, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(rel, dst)

    def put(self, rel, text, nl='\n', label=''):
        existed = os.path.exists(rel)
        if existed:
            old, _ = read_text(rel)
            if old == text:
                say('   = %s (inchangé)' % rel)
                return False
        say('   %s %s %s' % ('~' if existed else '+', rel, label), C.info)
        if not self.dry:
            self.backup(rel)
            write_text(rel, text, nl)
        (self.modified if existed else self.created).append(rel)
        return True

    def manifest(self):
        if self.dry or not (self.created or self.modified):
            return
        os.makedirs(self.bdir, exist_ok=True)
        data = {'created': self.created, 'modified': self.modified, 'stamp': self.stamp}
        data.update(self.extra)
        with open(os.path.join(self.bdir, 'manifest.json'), 'w', encoding='utf-8') as fh:
            json.dump(data, fh, indent=1)


# =============================================================================
# Installation des fichiers
# =============================================================================
def install_files(s, groups):
    say('\n▶ Fichiers', C.warn)
    for rel, (grp, _) in PAYLOAD.items():
        if grp not in groups:
            continue
        s.put(rel, payload_text(rel))


# =============================================================================
# Patches (idempotents, marqués)
# =============================================================================
def class_segment(text, cls):
    m = re.search(r'^class %s\(.*?\):' % re.escape(cls), text, re.M)
    if not m:
        return None
    nxt = re.search(r'^class \w+\(', text[m.end():], re.M)
    end = m.end() + nxt.start() if nxt else len(text)
    return m.start(), end


PAGE_FIELDS = '''    # %(m)s  — classement par module + lien de menu + routes couvertes
    module = models.ForeignKey('core.Module', null=True, blank=True, on_delete=models.SET_NULL,
                               related_name='pages', verbose_name="Module")
    icon = models.CharField("Icône", max_length=60, blank=True, default='bi-dot')
    route_name = models.CharField("Route du menu", max_length=120, blank=True, default='')
    route_args = models.CharField("Arguments de la route", max_length=120, blank=True, default='')
    route_patterns = models.TextField("Routes couvertes (motifs)", blank=True, default='')
    show_in_menu = models.BooleanField("Afficher dans le menu", default=True)
    aliases = models.CharField("Anciens noms (reprise des droits)", max_length=255, blank=True, default='')
''' % {'m': MARK}

STOCK_FIELDS = '''    # %(m)s  — grand-livre : ordre, solde avant, n° de bon
    seq = models.PositiveIntegerField(default=0, db_index=True)
    stock_before = models.DecimalField(max_digits=15, decimal_places=3, null=True, blank=True)
    num_bon = models.CharField(max_length=40, null=True, blank=True, db_index=True)
''' % {'m': MARK}

MODELS_APPEND = '''

# =============================================================================
# %(m)s  Modules (classement des interfaces) + état du grand-livre de stock
# =============================================================================
class Module(models.Model):
    code = models.CharField("Code", max_length=40, unique=True)
    name_fr = models.CharField("Nom (FR)", max_length=100)
    name_ar = models.CharField("Nom (AR)", max_length=100, blank=True, default='')
    icon = models.CharField("Icône", max_length=60, blank=True, default='bi-folder')
    order = models.IntegerField("Ordre", default=0)
    is_active = models.BooleanField("Actif", default=True)
    shared_patterns = models.TextField("Routes partagées du module", blank=True, default='')

    class Meta:
        db_table = 'core_module'
        ordering = ['order']
        verbose_name = "Module"
        verbose_name_plural = "Modules"

    def __str__(self):
        return self.name_fr


class StockEvolutionState(models.Model):
    """Signature des mouvements/stock d'un article au moment du dernier calcul (mode incrémental)."""
    cod_art = models.CharField(max_length=50, primary_key=True)
    signature = models.CharField(max_length=160, blank=True, default='')
    nb_rows = models.IntegerField(default=0)
    drift = models.DecimalField(max_digits=18, decimal_places=3, default=0)
    stock_now = models.DecimalField(max_digits=18, decimal_places=3, default=0)
    computed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'stock_evolution_state'
''' % {'m': MARK}


def patch_models(s):
    say('\n▶ core/models.py', C.warn)
    path = 'core/models.py'
    text, nl = read_text(path)
    if MARK in text:
        say('   = déjà patché')
        return
    seg = class_segment(text, 'Page')
    if not seg:
        raise SystemExit('❌ classe Page introuvable dans core/models.py')
    a, b = seg
    body = text[a:b]
    i = body.find('    created_at = models.DateTimeField(auto_now_add=True)')
    if i < 0:
        raise SystemExit('❌ Page.created_at introuvable')
    body = body[:i] + PAGE_FIELDS + body[i:]
    text = text[:a] + body + text[b:]

    seg = class_segment(text, 'StockEvolution')
    if not seg:
        raise SystemExit('❌ classe StockEvolution introuvable')
    a, b = seg
    body = text[a:b]
    body = body.replace('stock_value = models.DecimalField(max_digits=15, decimal_places=2)',
                        'stock_value = models.DecimalField(max_digits=15, decimal_places=3)')
    body = body.replace('movement_qty = models.DecimalField(max_digits=15, decimal_places=2, default=0)',
                        'movement_qty = models.DecimalField(max_digits=15, decimal_places=3, default=0)')
    i = body.find('    created_at = models.DateTimeField(auto_now_add=True)')
    if i < 0:
        raise SystemExit('❌ StockEvolution.created_at introuvable')
    body = body[:i] + STOCK_FIELDS + body[i:]
    body = body.replace("models.Index(fields=['cod_art', 'date_b']),",
                        "models.Index(fields=['cod_art', 'date_b']),\n            models.Index(fields=['cod_art', 'seq'], name='stock_evol_art_seq_idx'),")
    text = text[:a] + body + text[b:]
    text = text.rstrip('\n') + '\n' + MODELS_APPEND
    s.put(path, text, nl, '(Page + StockEvolution + Module + StockEvolutionState)')


def patch_settings(s):
    say('\n▶ petro_dashboard/settings.py', C.warn)
    path = 'petro_dashboard/settings.py'
    text, nl = read_text(path)
    if MARK in text:
        say('   = déjà patché')
        return
    line = "    'core.permissions.PermissionMiddleware',  # %s" % MARK
    m = re.search(r"^(\s*)'accounts\.middleware\.UserActivityMiddleware',.*$", text, re.M)
    if not m:
        m = re.search(r"^(\s*)'django\.contrib\.auth\.middleware\.AuthenticationMiddleware',.*$", text, re.M)
    if not m:
        raise SystemExit('❌ MIDDLEWARE : point d\'insertion introuvable dans settings.py')
    text = text[:m.end()] + '\n' + line + text[m.end():]
    block = '''

# =============================================================================
# %(m)s  Statistiques rapides + grand-livre de stock + permissions par module
# =============================================================================
if not globals().get('CACHES'):
    CACHES = {     # cache PARTAGÉ entre processus/threads (résultats des statistiques, 3 min)
        'default': {
            'BACKEND': 'django.core.cache.backends.filebased.FileBasedCache',
            'LOCATION': str(BASE_DIR / '_cache'),
            'TIMEOUT': 3600,
            'OPTIONS': {'MAX_ENTRIES': 2000},
        }
    }
PETRO_STATS_TTL = 180            # s : résultat « frais » servi sans recalcul
PETRO_STATS_STALE = 900          # s : résultat « périmé » servi tout de suite + rafraîchi en arrière-plan
PETRO_STATS_SOFT_WAIT = 4.0      # s : au-delà, réponse 202 « pending » + sondage côté navigateur
PETRO_STATS_WORKERS = 3          # requêtes SQL lourdes simultanées au maximum
PETRO_STATS_SQL_TIMEOUT = 90     # s : timeout d'une requête SQL Server (0 = illimité)
PETRO_STATS_SLOW_LOG = 2.0       # s : seuil d'écriture dans logs/slow_sql.log
PETRO_STOCK_INV_MODE = 'absolute'     # 'absolute' : qté INV = quantité comptée ; 'delta' : qté INV = écart
PETRO_STOCK_INV_SAME_DAY = 'last'     # inventaire placé en fin de journée ('first' = début)
PETRO_PERMISSIONS_ENFORCE = True      # False = désactive temporairement le contrôle des droits
PETRO_PERMISSIONS_UNMAPPED = 'deny'   # route sans page : 'deny' (défaut) ou 'allow'
''' % {'m': MARK}
    text = text.rstrip('\n') + '\n' + block
    s.put(path, text, nl, '(middleware + réglages)')


def patch_articles_urls(s):
    say('\n▶ apps/articles/urls.py', C.warn)
    path = 'apps/articles/urls.py'
    text, nl = read_text(path)
    if MARK in text:
        say('   = déjà patché')
        return
    if 'from . import views_stats' in text:
        text = re.sub(r'^(from \. import views_stats.*)$', r'\1\nfrom . import stats_smart  # %s' % MARK, text, count=1, flags=re.M)
    else:
        text = re.sub(r'^(from \. import views\s*)$', r'\1\nfrom . import stats_smart  # %s' % MARK, text, count=1, flags=re.M)
    text = re.sub(r'^(urlpatterns\s*=\s*\[)', r"\1\n    path('api/stats-job/<str:job_id>/', stats_smart.stats_job_view, name='stats_job'),  # %s" % MARK,
                  text, count=1, flags=re.M)
    n = 0
    for name in ('statistiques_ajax_view', 'api_statistiques'):
        text, k = re.subn(r"(path\('api/stat(?:istiques|s)/',\s*)views\.statistiques_ajax_view(,\s*name='%s'\))" % name,
                          r"\1stats_smart.statistiques_smart_view\2", text)
        n += k
    if n != 2:
        raise SystemExit('❌ routes api/statistiques/ et api/stats/ introuvables (%d trouvée(s))' % n)
    s.put(path, text, nl, '(routes statistiques -> stats_smart)')


def patch_perm_urls(s):
    say('\n▶ routes des permissions', C.warn)
    path = 'core/urls.py'
    text, nl = read_text(path)
    if MARK not in text:
        text = re.sub(r'^(from \. import views\s*)$', r'\1\nfrom . import permissions_views  # %s' % MARK, text, count=1, flags=re.M)
        text, k = re.subn(r"(path\('permissions/',\s*)views\.permission_management_view(,\s*name='permissions'\),)",
                          r"\1permissions_views.permissions_matrix_view\2\n"
                          r"    path('api/save-permissions/', permissions_views.api_save_permissions_bulk, name='api_save_permissions_bulk'),  # " + MARK + "\n"
                          r"    path('api/copy-permissions/', permissions_views.api_copy_permissions, name='api_copy_permissions'),  # " + MARK,
                          text)
        if k != 1:
            raise SystemExit('❌ route permissions/ introuvable dans core/urls.py')
        s.put(path, text, nl, '(vue matrice + API)')
    else:
        say('   = core/urls.py déjà patché')
    path = 'apps/users/urls.py'
    if os.path.exists(path):
        text, nl = read_text(path)
        if MARK in text:
            say('   = apps/users/urls.py déjà patché')
        else:
            text = re.sub(r'^(from \. import views\s*)$', r'\1\nfrom core import permissions_views  # %s' % MARK, text, count=1, flags=re.M)
            text, k = re.subn(r"(path\('permissions/',\s*)views\.permission_management_view", r"\1permissions_views.permissions_matrix_view", text)
            if k:
                s.put(path, text, nl, '(vue matrice)')
            else:
                say('   ! route permissions/ absente de apps/users/urls.py (ignoré)', C.warn)


SIDEBAR_NEW = '''{# __M__  Menu généré depuis core_module / core_page selon les droits de l'utilisateur #}
                {% for mod in menu_modules %}
                    {% if mod.flat %}
                    {% with p=mod.pages.0 %}
                    <a class="nav-link{% if p.current %} active{% endif %}" href="{{ p.url }}">
                        <i class="bi {{ p.icon }}"></i> <span>{{ mod.name }}</span>
                    </a>
                    {% endwith %}
                    {% else %}
                    <a class="nav-link dropdown-toggle{% if not mod.open %} collapsed{% endif %}" data-bs-toggle="collapse" href="#menu-{{ mod.code }}" role="button" aria-expanded="{% if mod.open %}true{% else %}false{% endif %}">
                        <i class="bi {{ mod.icon }}"></i> <span>{{ mod.name }}</span>
                    </a>
                    <div class="collapse{% if mod.open %} show{% endif %}" id="menu-{{ mod.code }}">
                        <nav class="nav flex-column">
                            {% for p in mod.pages %}
                            <a class="nav-link{% if p.current %} active{% endif %}" href="{{ p.url }}"><i class="bi {{ p.icon }}"></i> {{ p.name }}</a>
                            {% endfor %}
                        </nav>
                    </div>
                    {% endif %}
                {% empty %}
                    {% if user_is_admin %}<div class="px-3 py-2 small text-warning">Menu non initialisé : exécutez <code>python manage.py sync_pages</code></div>{% endif %}
                {% endfor %}
'''.replace('__M__', MARK)


def patch_base(s):
    say('\n▶ templates/base.html (menu latéral par modules)', C.warn)
    path = 'templates/base.html'
    text, nl = read_text(path)
    if MARK in text:
        say('   = déjà patché')
        return
    m = re.search(r'<!-- Tableau de bord -->.*?\{% endif %\}\s*(?=</nav>)', text, re.S)
    if not m:
        say('   ! bloc du menu introuvable : base.html NON modifié (le menu reste statique)', C.warn)
        s.notes.append('base.html : remplacez manuellement le menu par la boucle {% for mod in menu_modules %}')
        return
    text = text[:m.start()] + SIDEBAR_NEW + '            ' + text[m.end():]
    s.put(path, text, nl, '(menu dynamique)')


def patch_articles_html(s):
    say('\n▶ articles.html (script de chargement intelligent)', C.warn)
    path = 'apps/articles/templates/articles/articles.html'
    if not os.path.exists(path):
        say('   ! articles.html introuvable (ignoré)', C.warn)
        return
    text, nl = read_text(path)
    if MARK in text:
        say('   = déjà patché')
        return
    idx = text.rfind('{% endblock %}')
    if idx < 0:
        say('   ! {% endblock %} final introuvable', C.warn)
        return
    inc = "{# " + MARK + " #}\n{% include 'articles/_stats_smart_js.html' %}\n\n"
    text = text[:idx] + inc + text[idx:]
    s.put(path, text, nl, '(include _stats_smart_js.html)')


# =============================================================================
# manage.py
# =============================================================================
def manage(args, check=True):
    cmd = [sys.executable, 'manage.py'] + args
    say('   $ ' + ' '.join(['python', 'manage.py'] + args), C.info)
    r = subprocess.run(cmd, capture_output=True, text=True)
    out = (r.stdout or '') + (r.stderr or '')
    for ln in out.strip().splitlines()[-40:]:
        print('     ' + ln)
    return r.returncode == 0


def latest_core_migration():
    d = 'core/migrations'
    names = sorted(f[:-3] for f in os.listdir(d) if re.match(r'^\d{4}_.*\.py$', f))
    return names[-1] if names else None


MIGRATION_TEXT = '''# -*- coding: utf-8 -*-
# __M__  migration écrite à la main : UNIQUEMENT les changements de cette mise à niveau
# (modules / pages enrichies / grand-livre de stock). Aucune autre table n'est modifiée.
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '__DEP__'),
    ]

    operations = [
        migrations.CreateModel(
            name='Module',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code', models.CharField(max_length=40, unique=True, verbose_name='Code')),
                ('name_fr', models.CharField(max_length=100, verbose_name='Nom (FR)')),
                ('name_ar', models.CharField(blank=True, default='', max_length=100, verbose_name='Nom (AR)')),
                ('icon', models.CharField(blank=True, default='bi-folder', max_length=60, verbose_name='Icône')),
                ('order', models.IntegerField(default=0, verbose_name='Ordre')),
                ('is_active', models.BooleanField(default=True, verbose_name='Actif')),
                ('shared_patterns', models.TextField(blank=True, default='', verbose_name='Routes partagées du module')),
            ],
            options={'verbose_name': 'Module', 'verbose_name_plural': 'Modules', 'db_table': 'core_module', 'ordering': ['order']},
        ),
        migrations.CreateModel(
            name='StockEvolutionState',
            fields=[
                ('cod_art', models.CharField(max_length=50, primary_key=True, serialize=False)),
                ('signature', models.CharField(blank=True, default='', max_length=160)),
                ('nb_rows', models.IntegerField(default=0)),
                ('drift', models.DecimalField(decimal_places=3, default=0, max_digits=18)),
                ('stock_now', models.DecimalField(decimal_places=3, default=0, max_digits=18)),
                ('computed_at', models.DateTimeField(blank=True, null=True)),
            ],
            options={'db_table': 'stock_evolution_state'},
        ),
        migrations.AddField(model_name='page', name='module', field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='pages', to='core.module', verbose_name='Module')),
        migrations.AddField(model_name='page', name='icon', field=models.CharField(blank=True, default='bi-dot', max_length=60, verbose_name='Icône')),
        migrations.AddField(model_name='page', name='route_name', field=models.CharField(blank=True, default='', max_length=120, verbose_name='Route du menu')),
        migrations.AddField(model_name='page', name='route_args', field=models.CharField(blank=True, default='', max_length=120, verbose_name='Arguments de la route')),
        migrations.AddField(model_name='page', name='route_patterns', field=models.TextField(blank=True, default='', verbose_name='Routes couvertes (motifs)')),
        migrations.AddField(model_name='page', name='show_in_menu', field=models.BooleanField(default=True, verbose_name='Afficher dans le menu')),
        migrations.AddField(model_name='page', name='aliases', field=models.CharField(blank=True, default='', max_length=255, verbose_name='Anciens noms (reprise des droits)')),
        migrations.AddField(model_name='stockevolution', name='seq', field=models.PositiveIntegerField(db_index=True, default=0)),
        migrations.AddField(model_name='stockevolution', name='stock_before', field=models.DecimalField(blank=True, decimal_places=3, max_digits=15, null=True)),
        migrations.AddField(model_name='stockevolution', name='num_bon', field=models.CharField(blank=True, db_index=True, max_length=40, null=True)),
        migrations.AlterField(model_name='stockevolution', name='stock_value', field=models.DecimalField(decimal_places=3, max_digits=15)),
        migrations.AlterField(model_name='stockevolution', name='movement_qty', field=models.DecimalField(decimal_places=3, default=0, max_digits=15)),
        migrations.AddIndex(model_name='stockevolution', index=models.Index(fields=['cod_art', 'seq'], name='stock_evol_art_seq_idx')),
    ]
'''.replace('__M__', MARK)


def write_migration(s):
    d = 'core/migrations'
    for f in os.listdir(d):
        if f.endswith('v2_modules_pages_stock_ledger.py'):
            say('   = migration déjà présente : %s' % f)
            return f[:-3], None
    prev = latest_core_migration()
    num = int(prev[:4]) + 1
    name = '%04d_v2_modules_pages_stock_ledger' % num
    s.put('%s/%s.py' % (d, name), MIGRATION_TEXT.replace('__DEP__', prev))
    return name, prev


def do_migrate(s):
    say('\n▶ Base de données (migration)', C.warn)
    prev = latest_core_migration()
    name, dep = write_migration(s)
    if dep:
        s.extra.update({'previous_core_migration': dep, 'new_core_migration': name})
    s.manifest()
    if s.dry:
        say('   (dry-run) migrate core')
        return
    if not manage(['migrate', 'core', '--noinput']):
        raise SystemExit('❌ migrate a échoué (voir ci-dessus). Corrigez puis relancez : python manage.py migrate core')


# =============================================================================
def check_root():
    for f in ('manage.py', 'core/models.py', 'petro_dashboard/settings.py'):
        if not os.path.exists(f):
            raise SystemExit('❌ %s introuvable : lancez ce script depuis la racine du projet (là où est manage.py).' % f)


def do_rollback():
    if not os.path.isdir(BACKUP_ROOT):
        raise SystemExit('Aucune sauvegarde.')
    stamps = sorted(d for d in os.listdir(BACKUP_ROOT)
                    if os.path.exists(os.path.join(BACKUP_ROOT, d, 'manifest.json')) and
                    json.load(open(os.path.join(BACKUP_ROOT, d, 'manifest.json'), encoding='utf-8')).get('stamp'))
    if not stamps:
        raise SystemExit('Aucune sauvegarde avec manifeste.')
    manifests = []
    for st in stamps:
        with open(os.path.join(BACKUP_ROOT, st, 'manifest.json'), encoding='utf-8') as fh:
            manifests.append((st, json.load(fh)))
    say('Restauration (toutes les sauvegardes, de la plus récente à la plus ancienne)', C.warn)
    for st, mf in reversed(manifests):          # la plus ancienne est appliquée en dernier = état d'origine
        for rel in mf.get('modified', []):
            src = os.path.join(BACKUP_ROOT, st, rel)
            if os.path.exists(src):
                shutil.copy2(src, rel)
                say('   ↺ %s  (%s)' % (rel, st))
    created = set()
    for st, mf in manifests:
        created.update(mf.get('created', []))
    for rel in sorted(created):
        if os.path.exists(rel) and not rel.startswith('core/migrations/'):
            os.remove(rel)
            say('   - %s' % rel)
    prev = next((mf.get('previous_core_migration') for st, mf in manifests if mf.get('previous_core_migration')), None)
    new = next((mf.get('new_core_migration') for st, mf in manifests if mf.get('new_core_migration')), None)
    say('\nBase de données : les tables/colonnes ajoutées restent (inoffensives). Pour revenir en arrière :', C.warn)
    if prev:
        say('   python manage.py migrate core %s' % prev.split('_')[0])
        say('   puis supprimez core/migrations/%s.py' % (new or '<nouvelle migration>'))
    say('Redémarrez le serveur.', C.ok)


def do_extract(dest):
    for rel in PAYLOAD:
        write_text(os.path.join(dest, rel), payload_text(rel))
    say('Fichiers extraits dans %s' % dest, C.ok)


def main():
    ap = argparse.ArgumentParser(description='Mise à niveau Petro_dashboard v2 (statistiques + permissions)')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--rollback', action='store_true')
    ap.add_argument('--extract', metavar='DIR')
    ap.add_argument('--skip-stock', action='store_true')
    ap.add_argument('--skip-perm', action='store_true')
    ap.add_argument('--no-migrate', action='store_true')
    ap.add_argument('--no-sync', action='store_true', help='ne pas exécuter sync_pages')
    ap.add_argument('--no-check', action='store_true')
    ap.add_argument('--run-fill', action='store_true', help='lance fill_stock_evolution --full à la fin')
    a = ap.parse_args()

    if a.extract:
        return do_extract(a.extract)
    check_root()
    if a.rollback:
        return do_rollback()

    groups = set()
    if not a.skip_stock:
        groups.add('stock')
    if not a.skip_perm:
        groups.add('perm')
    s = Session(a.dry_run)
    say('=' * 70 + '\n Petro_dashboard — mise à niveau v2 %s\n' % ('(DRY-RUN)' if a.dry_run else '') + '=' * 70, C.ok)

    install_files(s, groups)
    patch_models(s)
    if not a.no_migrate:
        s.manifest()
        do_migrate(s)
    patch_settings(s)
    if 'stock' in groups:
        patch_articles_urls(s)
        patch_articles_html(s)
    if 'perm' in groups:
        patch_perm_urls(s)
        patch_base(s)
    s.manifest()

    if 'perm' in groups and not a.no_sync and not a.dry_run:
        say('\n▶ Pages & droits (sync_pages)', C.warn)
        if not manage(['sync_pages']):
            say('   ! sync_pages a échoué : relancez  python manage.py sync_pages  après correction.', C.err)
    if not a.no_check and not a.dry_run:
        say('\n▶ manage.py check', C.warn)
        if not manage(['check']):
            say('   ! check a signalé des erreurs (voir ci-dessus). Restauration possible : --rollback', C.err)
    if a.run_fill and not a.dry_run and 'stock' in groups:
        say('\n▶ Reconstruction de stock_evolution (peut durer plusieurs minutes)', C.warn)
        manage(['fill_stock_evolution', '--full'])

    say('\n' + '=' * 70, C.ok)
    say(' Terminé.' if not a.dry_run else ' Aperçu terminé (rien n\'a été écrit).', C.ok)
    for n in s.notes:
        say(' ⚠ ' + n, C.warn)
    if not a.dry_run:
        say(' Étapes suivantes :', C.ok)
        say('  1. python fill_stock_evolution.py --audit        (vérifie la méthode sur VOS données, n\'écrit rien)')
        say('  2. python fill_stock_evolution.py --full         (1re construction du grand-livre)')
        say('  3. Tâche planifiée nocturne :  python fill_stock_evolution.py   (incrémental)')
        say('  4. Redémarrez le serveur / service Windows.')
        say('  5. (DBA) apps/articles/sql/optimisation_indexes_stock.sql  — voir logs/slow_sql.log')
    say('=' * 70, C.ok)


if __name__ == '__main__':
    main()
