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
PAYLOAD = {
    'core/stock_ledger.py': ('stock', (
        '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'
    )),
    'core/management/commands/fill_stock_evolution.py': ('stock', (
        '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'
    )),
    'fill_stock_evolution.py': ('stock', (
        'eNqNVM1u00AQvu9TDO3BTlUngDigSEWq2qgCSluRVlSqqtXWHjtb1rvu/qTkxkPwAIgLDWfewG/CkzBrp6KqQMQne3Z25vu++cabT0bB2dGV1C'
        'PUc2gWfmY024RsK4PcFFJXYwi+zF7GCNvY2GClVIo7b/KPHOdGBS+NHjYLgIuzk4P3u/uTbHp6vPf2EuDX5y8AFutGSQ8jqNFD+xWuTbCgBHhx'
        'pRAeFWLsUIAylbwJCOg8FEI7AmJx1GcqLCq0sV/q6bxd4mAIsIdQynwm0UIlbEFlJXXFGrUHhaxuf9QI2tRAEKh1/12K9rvRQNkqEU2Dim7Htv'
        'Slc4kaXG5l42HMGNDTSwP/pP/o2QSpc9suIwahIBXWy1yhg8J0oBzUJsw7iA5iKJ8JXbXLwTrNsqwMSj1sZjE32nkb8phDihH/9s4jpCS5IkJE'
        'LmgibaQD0dj2znVKSIdxKFrOUYQ1e5MvMqID5+fnXe9AUmFQsKK4XhERCnLFHwIE39v2J1mCBpKbWbu0SKjBkVvmppNN07QdpDpplzQZD5aGtC'
        'bkwi4yG8heJ6SFJK+IlUzaIV2iwpB+kLowt24AY/Dtt3yG0PTJ8ZSmE72hQwSdvfpfS5aqDqXQMPXUy/noaBfHJFQeiCX5q1HBbUM3H6IYQWxH'
        '8/UqQnQHiewSScpGUXSMiPDpgXEGw24lyeyGUo27f3MLx+7fi2vylWHMuCFtuLSEz6EvsBRB+TTZf7N7dHDMp5PT09dHB1P+7nj/7HCSbEPSoL'
        'eGF8LNrgwtVbzl6X/gkgHra8ZIaNIBY6Wl3VoF47IOa6FF1e/fCgbxVpxsSSdFnLc2N2IMkxdPnxPSEjjXokbOYWcHEs5rITXnybib7sOrafI3'
        'xQnuFnEeClvNL56NLwfsN4+1tnA='
    )),
    'apps/articles/stats_smart.py': ('stock', (
        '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'
        'wrQX9k/C/d8NjR'
    )),
    'apps/articles/templates/articles/_stats_smart_js.html': ('stock', (
        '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'
    )),
    'apps/articles/sql/optimisation_indexes_stock.sql': ('stock', (
        'eNrVls1u00AQx+95ir+4JEH5UD9uCCSTmBJRkjZ2oBJC1tpeUov1rutdh9ITrxN4BG74xZhdO6VIqEJthYQvWc/O/Gfm51k748d4+pBXB8C71c'
        'nR0pv6wyBcTF69B2Yy5ZfQ1Xpdb8t6q1GoqoTo1tukZBIYs9JkieB6DAyfAUquBTf48Q2BYSbTJruouMaP71a9/gJ+SZGV4SUKRjoc0+ceydOS'
        'IWaaIzg9RsDLDXmQiDYq+WjD0SPfROWF4Xg0UVJXwvBH4NqAS9JJTFVyaF4JPrCpRJcVhcgSqkFJSIql6jm81WQ1R+aa4kLwYV5/zXl/1LExS1'
        '5Qk/wKaZfFqkxJVqPkF1X91dgVCVBIzqWhHWlNKZOacqm1HmuhPkX6QozoDujZdPW2afJmKX1XXVFluqnoCpW0iFpV3dZWmYxuRpicM9rcFUzN'
        'FqUy9XbdSs9eYL4I4Z/NgjAYWWUvZYToyuIURJ9jNp8cr6Y+dEaZLEKhJP3KLr90+wVr29goYwkm5/U2Z07rQacLj8edznCIvT6OaHLSocg2lG'
        '9Mha0lc09vjFxVG4eCaupWEu1wofchS855xOMEHzJh3KO0Q5OoNCKfhmfKDI/ifuc3KOgF/rE/CbGHF8vFa+jPeuRoEuq3L/2lD8lyjqfozs6i'
        '6yxRKxw1mt2+xYHJ0vdCn8Qt0iCk4CnhnfpnuCXWRdprMUcaq9GvTnqt4+C68p3r7pn1Lsieb8ijIRTFSg6QCKY1ZamsvcoH2DDR6JBX5E4MOR'
        'HE0jn1n3SOFg79fh8Ldzw1vOScGQJuT5LK8+aUjOkEGDremlYnJU2bM2v0DIvtaPpkiOK90Sg+vA/lVuYOjP8cuSPb7v4NV8LGS9XgvMn4mt4N'
        'xESXV2VklCV5367379z1/q1d7z9E19dzdLP9X4M0oDdKbB0egMPBnTkc3Mrh4D/jcHhnDoe3cjj8xxzaN8xBnz77FAtG32Mu3DeqfYffA5X7Lx'
        'JNFtPIW4Z/Q+i3gB0YZ0Svtf4Bxxvv2O4MMPfCRmKA09CPgtUyCGl9snp90rT6E8zNBsQ='
    )),
    'schedule_fill_stock_evolution.bat': ('stock', (
        'eNqFUk1v00AQvftXPFlKaA91Qo+RGhG5AQppEjlGqMIoWtaTeul6192P0PbAnX+BuOV3+I+xdpCQUCUuq9k3M++9Gc0r4pWG3u2ibH6NTx/Wb7'
        'LZ5fxsk6/S95+B1LQHglcE1/7iFaGRTImd6NCPQpX6m8UEtbCE9ie+am9wtUyz9sf1fJnPFnOUBOs0v9vSXkvvhFbgFbv3BOWF65rG55PxuFc/'
        'seSlhSQLZpzgXVBq5Xqk1n5PNSln0UGBRN22B9juY4gzyb1sD/Y0ARZMcTK9650WFqTgWCi79y9YWQslrDPMkTdJLzsrWePoCeub/O1qCSuw19'
        '4imJVhrqfAExj2wmilegMIsfMkcUIPCdJJsSZn9LZktvqimSmLfSgvNtyIxtmieXSVVgk90GkSWXJ/ZC6O+BHJVu/m+cXge9mMI8srx+ydxSg1'
        'FFxi9BqjTYrL2dXiJkT5cWEY5UvEvTLOsBNSbv/ZcxxKMsS8LjHi4OEtUcSDo9igiDEcYnA0M3iWIGkeMZ1C6ltbPJffdj6TkMb5dPgyjvpLyl'
        'l3JdwQUYKcrIOoayoFc+FO8He4LGz1/yNEDfOWot/cnOuY'
    )),
    'core/permissions.py': ('perm', (
        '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'
    )),
    'core/context_processors.py': ('perm', (
        'eNq9VNtq20AQfddXDAlBUvGlfSsCF0KTlEIbQmiejBFraewslXbVveSCMfRrCvmO/Em/pDMr2ZJJoA+F5sFZzcyeMzvn7B7D+M0YCl1Ktc7Au9'
        'X4PUeiY4oZnBZaOXxweWN0gdZqYyfNIwDMb64+XZ+enY+vzq+/LqKjo6PoQnujpAPhH2AtlsJIZyGLAGpUPq916Su0tDWD+Yb4cARK1PQriWME'
        'jVijzeabYcybagSFNwaVowo09XYxAt0g5VaVcNsFob/4G38Ar+QPj8TrgDl33NOWhTp02kj7/GShoaahir2TlbTCIX0l1LpBIPznJyMqTHdHkA'
        '5rGygyoGqH0FARwoZRu/4gKXTdCCeXBEgAIO6wIAKhComK5xzwvEWTS5uLspaK8b4Zj20z1hMQ56ld68RqReVMkDM+dPSl0Tzd5OP08/RmepZC'
        'yQ2HOuLwRpBqYRKwOQG56gEmhVC5VATv4GT7++cvyqMqqeRkG1SUdaMpV+n1mhwRRbygXma7yGSN7kuIJTE7ZMKo0lqplY3TKIqKSlgL+WlVXV'
        'EmCwoxKSlqfUVtzWDQQ/vhm1LsMyVWGD54Jj3gpf5XvAtRWQYscTUQNDFIXrEubaHD5GdApxTOmV1yBDEn4hFcahUUBB5rKJY2BEEbUNqF2ISl'
        '9e6WDCgL6qTM9kY16OiawCbuO4jpRpCv4+E92cUOjELBcAaK7wWlWDeaJN0GFmcee7qV0TUMNYJO4KWXVZkzJd22Dn9E3Vld3WFutHdEE9hr4Y'
        'x82CPuLtNsAJFwIe8Ow5qQ/2/T/YbW47M9Syju0723Z3vXJClPt92IdOD+iH0bwhW3rwrVnSE0XtweSNbJ1u4l3VivoJ1QZfgIlNnBq+KEIQ5i'
        'OphNEjAmdxLvc36yWP2YuNrw93vaZNMDHOLtoJisXc7fLmA2a9WMsxeP2XA0AynaAfJFTDqYd4uUG3g5JX4lafN801FAM29X7K3OPhzi1WILKw'
        'KpgYa+E5kDTQi0+2y8WPzFykz50szd6hVHd847cPR+3ToaHwpsHJyHf2TiflLt6zTBXSYZ9JIBPxHO+IIzUPpw6YP/6SosK4zT/3Qr/wB0qGhj'
    )),
    'core/page_catalog.py': ('perm', (
        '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'
        'TUis5OfcTG/wH3xmFx'
    )),
    'core/permissions_views.py': ('perm', (
        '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'
    )),
    'core/management/commands/sync_pages.py': ('perm', (
        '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'
    )),
    'templates/core/permissions.html': ('perm', (
        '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'
        'dcnR5UR4atA8b/BaK7lbU='
    )),
}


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
