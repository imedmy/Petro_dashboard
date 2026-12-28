#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
===============================================================================
 apply_petro_declasse_v2.py  —  Correctifs + évolutions « Campagnes d'assainissement » (v2)
 سكريبت تنفيذي: إصلاح بيانات الـ assainissement + تطوير /articles/ و /articles/statistiques/
===============================================================================
 À lancer APRÈS apply_petro_assainissement.py (depuis la racine du projet, là où se trouve manage.py).

 1) CORRECTION DES DONNÉES (MySQL : assain_campagne / assain_ligne)
    * classe de coût : les colonnes Excel « cls » (2016), « C_Cout » (2018), « CLS » (2022) sont la classe de
      coût -> classe_cout, mais elles étaient enregistrées sans zéros (231 au lieu de 0231 comme dans l'ERP :
      impossible de filtrer / rapprocher). Désormais toujours sur 4 chiffres (import, filtres, préparation ERP).
    * nature du stock normalisée (EXPL -> EXPLOITATION, DECL -> DECLASSE …).
    * CLÉ D'UN ARTICLE = code article + nature du stock + pourcentage (VAL_ART) :
        nouvelles colonnes  assain_ligne.nat_stock_code (STOCK.NAT_STOCK)  et  assain_ligne.val_art_code (STOCK.VAL_ART)
        + colonne  assain_campagne.date_effet  (date de la campagne, 31/12/<année> par défaut, modifiable).
      Les lignes existantes sont complétées automatiquement (cas ambigus résolus par lecture de l'ERP SQL Server,
      en LECTURE SEULE ; la date de dernier mouvement manquante de 2016 est aussi reprise de l'ERP).
    * la préparation d'une liste (ERP -> campagne) identifie désormais un article par (code, nature, %) et non plus
      par (code, emplacement, nature) ; les préfixes de classe saisis (231, 25 …) sont convertis (0231, 025 …).

 2) PAGE « Campagne » (/assainissement/campagne/<année>/)
    * colonnes « Nature » et « % Val. » (avec les codes ERP), filtres Nature / % Valeur / Classe (4 chiffres),
      export Excel complété, date d'effet modifiable.

 3) /articles/  ->  onglet « Détails (Déclassé) »
    * une ligne est déclassée si classe 029x OU si SA CLÉ (code + nature + %) a été déclassée en campagne
      (avant : le code seul, ce qui barrait aussi les autres natures / valorisations de l'article) ;
    * l'onglet affiche, pour CETTE clé : la campagne (libellé, statut, date d'effet, clôture, nb d'articles, valeur),
      les données de la liste (origine, service, classe, emplacement, qté, PUMP, valeur, dernier mvt, avis technique,
      vérif.), le résultat (décision, lot, observation) et le conditionnement (emballage -> regroupement -> lieu) ;
      puis, repliées, les autres lignes du même code article ; + lien vers les mouvements postérieurs à la campagne.

 4) /articles/statistiques/  ->  classes de coût 0290 … 0299 (articles déclassés)
    * le filtre retrouve les mouvements des articles qui appartiennent AUJOURD'HUI à la classe choisie (recherche par
      code article), mais SEULEMENT ceux postérieurs à la date de la campagne de déclassement de chaque article
      (date d'effet de la première campagne où il est déclassé). Un bandeau explique le calcul.
      S'applique à tous les onglets (Achat, Consommation, Retours, Prestations, Mouvements, Résumé), aux KPI,
      au graphique et à l'export Excel.

 Utilisation :
     python apply_petro_declasse_v2.py --dry-run     # aperçu, n'écrit rien
     python apply_petro_declasse_v2.py               # applique tout
     python apply_petro_declasse_v2.py --rollback    # restaure les fichiers sauvegardés (+ annule la migration)
     python apply_petro_declasse_v2.py --extract DIR # extrait les fichiers embarqués

 Options : --no-migrate --no-fix --no-erp --no-articles --no-stats --collectstatic --no-check

 Aucune écriture dans SQL Server (lecture seule). Chaque fichier modifié est copié dans _backup_declasse_v2/<date>/.
 Le script est idempotent. Puis REDÉMARREZ le serveur / le service Windows.
===============================================================================
"""
import argparse
import base64
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zlib

MARK = '[ASSAIN-V2]'
BACKUP_ROOT = '_backup_declasse_v2'

# --- Fichiers embarqués : chemin -> zlib+base64 ---------------------------------------------------
PAYLOAD = {
    'apps/assainissement/declasse_tools.py': (
        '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'
    ),
    'apps/assainissement/management/commands/fix_declasse_data.py': (
        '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'
    ),
    'apps/assainissement/migrations/0002_cle_article_date_effet.py': (
        'eNq1VNtq3DAQffdXDAlFNnWXbSAvBT+YpIVAUkoS8rIsQiuNHSW6GEle8kntd+THKtm7yTpNAgupnuSZM5dzNONDWNRXV/XZzy83R0vg6vEPCMJc'
        'kFwh5NwKhM9gWOhdunyCNVPYuwIwgGABIxibJn0gKAac6Y61BrPGWQ3ijpnWzsQKpO6sC6Bl61iQ1vgSdEytfJZlXDHv4WLryp9Bsydj8S3LIB6B'
        'HRqBhkv0UMFiMKaTk5iESSO9R40mkBLIfD7/SqMpSKZIUQ7Y5ZjHdripMcmyU7oW4odEJfIn5wBITVPDNFZky5WUE8joTNrQQZkX7iYlrUbys9OI'
        'GqusFDP31bXrsQTTKzVeJ5FvnDW6lfU4NnVwuvsmubb9epDDQ+ekBzTAre4ihHXu8bcHjiHhY1BxUDyX27nuJYmSb+kRJ4j6YPk9TSP1niYnt8z9'
        'q4nAhvUqVCQ+rGYPVKFpw211XE75k5M0sJtxHepB/v3yV0H+K7m4EzSuzMdSO3qV2k19TuvL6z1YncV9ediPlUwh26bH+IGHrxYkckxc0369fFOY'
        'CrEsN/KMm0lVS+M/5ZWel9lfuoNUTQ=='
    ),
    'apps/assainissement/models.py': (
        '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'
        'umJlF+f/lzfl++Bk+kN11bV3agJg478AY5mZ1A=='
    ),
    'apps/assainissement/services.py': (
        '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'
    ),
    'apps/assainissement/templates/assainissement/campagne.html': (
        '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'
        'TYGVPCZdyd108C+0k7cQle4s+n9lmWwE'
    ),
    'apps/assainissement/views.py': (
        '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'
        'WZ3BtPrgcE4srD34P2q1zII='
    ),
    'apps/articles/declasse_stats.py': (
        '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'
    ),
    'apps/articles/static/articles/js/declasse-assain.js': (
        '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'
        'Y0TyVX4R9JcCXn1fWd3N/H+kI3sO'
    ),
}

# SHA-256 des fichiers livrés par apply_petro_assainissement.py (v1) – pour détecter une modification manuelle
V1_SHA = {
    "apps/assainissement/models.py": "2b70546e6513277ce37d396be70b9164320ba028df89890146a39353341039b4",
    "apps/assainissement/services.py": "c126d2d5544724cb26b6c9a3b9c78951dd218be41e92b5844dfe7056a5aa21c0",
    "apps/assainissement/views.py": "1cccf74f3d02ea8f505df3da65357588bbdd753a781f3337a8dff22e61fb25e6",
    "apps/assainissement/templates/assainissement/campagne.html": "8a1f1961dcc3f45eeb0b9896d27088550c49a4a29412c888b4743dec008a67fd"
}

# Fichiers remplacés en entier (existaient en v1) / fichiers nouveaux
REPLACED = list(V1_SHA)
NEW_FILES = [k for k in PAYLOAD if k not in V1_SHA]


# =============================================================================
# Outils
# =============================================================================
def say(msg='', color=''):
    codes = {'g': '\033[92m', 'y': '\033[93m', 'r': '\033[91m', 'c': '\033[96m', 'b': '\033[1m'}
    if color and sys.stdout.isatty() and os.name != 'nt':
        print(codes.get(color, '') + msg + '\033[0m')
    else:
        print(msg)
    sys.stdout.flush()


def payload_text(rel):
    return zlib.decompress(base64.b64decode(''.join(PAYLOAD[rel]))).decode('utf-8')


def sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def read_text(path):
    with open(path, 'rb') as fh:
        raw = fh.read()
    crlf = b'\r\n' in raw
    return raw.decode('utf-8-sig').replace('\r\n', '\n'), crlf


def write_text(path, text, crlf=False):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    data = text.replace('\n', '\r\n') if crlf else text
    with open(path, 'wb') as fh:
        fh.write(data.encode('utf-8'))


class PatchError(Exception):
    pass


class Session:
    def __init__(self, root, dry):
        self.root, self.dry = root, dry
        self.ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        self.bdir = os.path.join(root, BACKUP_ROOT, self.ts)
        self.created, self.modified, self.warnings = [], [], []

    def abs(self, rel):
        return os.path.join(self.root, *rel.split('/'))

    def backup(self, rel):
        src = self.abs(rel)
        if self.dry or not os.path.isfile(src):
            return
        dst = os.path.join(self.bdir, *rel.split('/'))
        if not os.path.exists(dst):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)

    def put(self, rel, text, label=''):
        path = self.abs(rel)
        existed = os.path.isfile(path)
        crlf = False
        if existed:
            old, crlf = read_text(path)
            if old == text:
                say('   = %-66s déjà à jour' % rel)
                return
            if rel in V1_SHA and MARK not in old and sha(old) != V1_SHA[rel]:
                msg = '%s : fichier modifié manuellement depuis la v1 -> remplacé (ancienne version sauvegardée)' % rel
                self.warnings.append(msg)
                say('   ! ' + msg, 'y')
        say('   %s %-66s %s' % ('~' if existed else '+', rel, label), 'c')
        if self.dry:
            return
        if existed:
            self.backup(rel)
            self.modified.append(rel)
        else:
            self.created.append(rel)
        write_text(path, text, crlf)

    def patch(self, rel, func, label=''):
        path = self.abs(rel)
        if not os.path.isfile(path):
            self.warnings.append('%s introuvable : %s' % (rel, label))
            say('   ! %-66s INTROUVABLE (%s)' % (rel, label), 'y')
            return False
        text, crlf = read_text(path)
        try:
            new = func(text)
        except PatchError as e:
            self.warnings.append('%s : %s' % (rel, e))
            say('   ! %-66s %s' % (rel, e), 'y')
            return False
        if new is None or new == text:
            say('   = %-66s déjà appliqué' % rel)
            return True
        say('   ~ %-66s %s' % (rel, label), 'c')
        if not self.dry:
            self.backup(rel)
            self.modified.append(rel)
            write_text(path, new, crlf)
        return True

    def save_manifest(self):
        if self.dry or not (self.created or self.modified):
            return
        os.makedirs(self.bdir, exist_ok=True)
        with open(os.path.join(self.bdir, 'manifest.json'), 'w', encoding='utf-8') as fh:
            json.dump({'created': self.created, 'modified': self.modified, 'date': self.ts}, fh, indent=1)


def manage(root, args, show=True, tail=30):
    cmd = [sys.executable, 'manage.py'] + args
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    p = subprocess.run(cmd, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
                       universal_newlines=True, encoding='utf-8', errors='replace')
    out = (p.stdout or '').strip()
    if show and out:
        for line in out.splitlines()[-tail:]:
            say('      ' + line)
    return p.returncode, out


def check_root(root):
    need = ['manage.py', os.path.join('petro_dashboard', 'settings.py'), os.path.join('apps', 'articles'),
            os.path.join('apps', 'assainissement', 'models.py')]
    missing = [n for n in need if not os.path.exists(os.path.join(root, n))]
    if missing:
        say('Lancez ce script depuis la racine du projet Petro_dashboard, après apply_petro_assainissement.py '
            '(manque : %s)' % ', '.join(missing), 'r')
        sys.exit(2)


# =============================================================================
# Correctifs de fichiers existants (idempotents)
# =============================================================================
def patch_articles_html(text):
    if 'articles/js/declasse-assain.js' in text:
        return None
    m = re.search(r"^[ \t]*<script src=\"\{% static 'articles/js/articles-table\.js' %\}\"></script>[ \t]*\n", text, re.M)
    if not m:
        raise PatchError("articles.html : balise <script …articles-table.js> introuvable")
    block = ("<!-- %s : onglet « Détails (Déclassé) » au niveau de la CLÉ (code + nature + %%) -->\n"
             "<script>\n"
             "window.PETRO_ASSAIN = window.PETRO_ASSAIN || {};\n"
             "window.PETRO_ASSAIN.statsUrl = \"{%% url 'articles:statistiques' %%}\";\n"
             "</script>\n"
             "<script src=\"{%% static 'articles/js/declasse-assain.js' %%}\"></script>\n" % MARK)
    return text[:m.end()] + block + text[m.end():]


STATS_OLD = ("    if f.classe_cout:\n"
             "        conds.append(\"%s.class_cout = %%s\" % alias)\n"
             "        params.append(f.classe_cout)\n")
STATS_NEW = ("    if f.classe_cout:\n"
             "        # %s classes 0290…0299 : mouvements (par code article) postérieurs à la date de la campagne\n"
             "        try:\n"
             "            from .declasse_stats import class_condition as _decl_cond\n"
             "            _dc = _decl_cond(alias, f.classe_cout)\n"
             "        except Exception as _e:        # ne jamais casser la page\n"
             "            logger.warning(\"stats déclassés: %%s\", _e)\n"
             "            _dc = None\n"
             "        if _dc:\n"
             "            conds.append(_dc[0])\n"
             "            params.extend(_dc[1])\n"
             "        else:\n"
             "            conds.append(\"%%s.class_cout = %%%%s\" %% alias)\n"
             "            params.append(f.classe_cout)\n" % MARK)
PAGES_LINE = "    resp['pages'] = max(1, -(-int(resp.get('total') or 0) // length))\n"
PAGES_NEW = ("    if f.classe_cout:        # %s\n"
             "        try:\n"
             "            from .declasse_stats import info as _decl_info\n"
             "            _di = _decl_info(f.classe_cout)\n"
             "            if _di:\n"
             "                resp['declasse'] = _di\n"
             "        except Exception as _e:\n"
             "            logger.warning(\"stats déclassés (info): %%s\", _e)\n" % MARK)


def patch_stats_general(text):
    if MARK in text:
        return None
    if STATS_OLD not in text:
        raise PatchError("stats_general.py : filtre classe_cout introuvable (version inattendue)")
    new = text.replace(STATS_OLD, STATS_NEW, 1)
    if PAGES_LINE not in new:
        raise PatchError("stats_general.py : fin de get_tab_data introuvable")
    return new.replace(PAGES_LINE, PAGES_NEW + PAGES_LINE, 1)


STATS_JS = """  // %s bandeau : classes 0290…0299 (articles déclassés)
  function renderDeclasseNote(d) {
    const box = $('sgDeclasseNote'); if (!box) return;
    const x = d && d.declasse;
    if (!x || d.tab === 'commandees') { box.classList.add('d-none'); box.innerHTML = ''; return; }
    const fd = (s) => { if (!s) return 'sans borne'; const p = String(s).split('-'); return p[2] + '/' + p[1] + '/' + p[0]; };
    const dates = (x.dates || []).map((e) => `${fd(e.date)} (${fmtInt(e.n)} art.)`).join(' · ');
    box.innerHTML = x.error
      ? `<i class="bi bi-exclamation-triangle me-1"></i>Classe <b>${esc(x.classe)}</b> : lecture des articles impossible (${esc(x.error)}).`
      : `<i class="bi bi-recycle me-1"></i>Classe <b>${esc(x.classe)}</b> = articles <b>déclassés</b>. Les mouvements sont recherchés par <b>code article</b> `
        + `(${fmtInt(x.nb_articles)} article(s) actuellement dans cette classe) et limités aux mouvements <b>postérieurs à la date de la campagne</b> `
        + `de déclassement de chaque article : ${dates || '—'}. <span class="text-muted">(date d'effet modifiable dans la page de la campagne)</span>`;
    box.classList.remove('d-none');
  }

""" % MARK


def patch_statistiques_html(text):
    if MARK in text:
        return None
    new = text
    anchor = "  <!-- ===== Onglets ===== -->"
    if anchor not in new:
        raise PatchError("statistiques.html : ancre « Onglets » introuvable")
    new = new.replace(anchor, "  <div id=\"sgDeclasseNote\" class=\"alert alert-warning small py-2 mb-2 d-none\"></div>   <!-- %s -->\n\n%s" % (MARK, anchor), 1)
    m = re.search(r"^  function render\(d\) \{\n    state\.last = d;\n    renderKpis\(d\); renderChart\(d\); renderTable\(d\);\n", new, re.M)
    if not m:
        raise PatchError("statistiques.html : fonction render(d) introuvable")
    new = new[:m.start()] + STATS_JS + new[m.start():m.end()] + "    renderDeclasseNote(d);   // %s\n" % MARK + new[m.end():]
    return new


# =============================================================================
# Rollback / extract
# =============================================================================
def do_rollback(root, which=None, skip_migrate=False):
    base = os.path.join(root, BACKUP_ROOT)
    if not os.path.isdir(base):
        say('Aucune sauvegarde (%s).' % BACKUP_ROOT, 'y')
        return
    dirs = sorted(d for d in os.listdir(base) if os.path.isfile(os.path.join(base, d, 'manifest.json')))
    if not dirs:
        say('Aucune sauvegarde exploitable.', 'y')
        return
    d = which if which in dirs else dirs[-1]
    with open(os.path.join(base, d, 'manifest.json'), encoding='utf-8') as fh:
        man = json.load(fh)
    say('Restauration depuis %s/%s' % (BACKUP_ROOT, d), 'b')
    if not skip_migrate and any(r.endswith('0002_cle_article_date_effet.py') for r in man.get('created', [])):
        say('   annulation de la migration 0002 (colonnes date_effet / nat_stock_code / val_art_code)…')
        rc, _ = manage(root, ['migrate', 'assainissement', '0001'], show=True, tail=6)
        if rc != 0:
            say('   ! migration non annulée : les fichiers ne seront pas supprimés', 'y')
            return
    for rel in man.get('modified', []):
        src = os.path.join(base, d, *rel.split('/'))
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(root, *rel.split('/')))
            say('   restauré  %s' % rel)
    for rel in man.get('created', []):
        p = os.path.join(root, *rel.split('/'))
        if os.path.isfile(p):
            os.remove(p)
            say('   supprimé  %s' % rel)
    say('Terminé. Redémarrez le serveur.', 'g')


def do_extract(dest):
    for rel in PAYLOAD:
        write_text(os.path.join(dest, *rel.split('/')), payload_text(rel))
        say('   %s' % rel)
    say('Fichiers extraits dans %s' % dest, 'g')


# =============================================================================
# Programme principal
# =============================================================================
def main():
    for stream in (sys.stdout, sys.stderr):       # consoles Windows (cp1252) : ne jamais planter sur un accent
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="Correctifs + évolutions des campagnes d'assainissement (v2)")
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--rollback', nargs='?', const='', metavar='DATE')
    ap.add_argument('--extract', metavar='DIR')
    ap.add_argument('--no-migrate', action='store_true', help="(avec --rollback : n'annule pas la migration MySQL)")
    ap.add_argument('--no-fix', action='store_true', help="ne corrige pas les données déjà chargées")
    ap.add_argument('--no-erp', action='store_true', help="la correction ne lit pas SQL Server")
    ap.add_argument('--no-articles', action='store_true', help="ne modifie pas /articles/")
    ap.add_argument('--no-stats', action='store_true', help="ne modifie pas /articles/statistiques/")
    ap.add_argument('--collectstatic', action='store_true')
    ap.add_argument('--no-check', action='store_true')
    a = ap.parse_args()

    if a.extract:
        do_extract(a.extract)
        return
    root = os.path.abspath(os.getcwd())
    check_root(root)
    if a.rollback is not None:
        do_rollback(root, a.rollback or None, a.no_migrate)
        return

    S = Session(root, a.dry_run)
    say('=' * 78)
    say(' Petro Dashboard — assainissement v2 %s' % ('(SIMULATION)' if a.dry_run else ''), 'b')
    say('=' * 78)

    say('\n[1/5] Module « assainissement » (modèles, services, vues, page campagne, outils)', 'b')
    for rel in PAYLOAD:
        if rel.startswith('apps/assainissement/'):
            S.put(rel, payload_text(rel), 'v2' if rel in V1_SHA else 'nouveau')

    say('\n[2/5] /articles/ : onglet « Détails (Déclassé) »', 'b')
    if a.no_articles:
        say('   (ignoré : --no-articles)')
    else:
        S.put('apps/articles/static/articles/js/declasse-assain.js',
              payload_text('apps/articles/static/articles/js/declasse-assain.js'), 'nouveau')
        S.patch('apps/articles/templates/articles/articles.html', patch_articles_html, 'chargement de declasse-assain.js')

    say('\n[3/5] /articles/statistiques/ : classes 0290 … 0299', 'b')
    if a.no_stats:
        say('   (ignoré : --no-stats)')
    else:
        S.put('apps/articles/declasse_stats.py', payload_text('apps/articles/declasse_stats.py'), 'nouveau')
        S.patch('apps/articles/stats_general.py', patch_stats_general, 'filtre classe 029x -> mouvements après campagne')
        S.patch('apps/articles/templates/articles/statistiques.html', patch_statistiques_html, 'bandeau explicatif')
    S.save_manifest()

    if a.dry_run:
        say('\nSimulation terminée : rien n\'a été écrit. Relancez sans --dry-run pour appliquer.', 'y')
        return

    say('\n[4/5] Base MySQL : migration + correction des données', 'b')
    if a.no_migrate:
        say('   (migration ignorée : --no-migrate)')
    else:
        rc, _ = manage(root, ['migrate', 'assainissement'], tail=8)
        if rc != 0:
            say('   ! La migration a échoué : corrigez l\'erreur ci-dessus puis relancez le script.', 'r')
            sys.exit(1)
        if not a.no_fix:
            args = ['fix_declasse_data'] + (['--no-erp'] if a.no_erp else [])
            rc, _ = manage(root, args, tail=40)
            if rc != 0:
                say('   ! La correction des données a échoué (voir ci-dessus). Relancez-la avec :  python manage.py fix_declasse_data', 'y')
        rc, out = manage(root, ['makemigrations', '--check', '--dry-run', 'assainissement'], show=False)
        if rc != 0:
            say('   ! makemigrations détecte encore une différence de modèle :\n' + out[-400:], 'y')

    say('\n[5/5] Vérifications', 'b')
    if not a.no_check:
        rc, _ = manage(root, ['check'], tail=8)
        say('   manage.py check : %s' % ('OK' if rc == 0 else 'ERREURS (voir ci-dessus)'), 'g' if rc == 0 else 'r')
    if a.collectstatic:
        manage(root, ['collectstatic', '--noinput'], tail=3)

    say('\n' + '=' * 78)
    say(' Terminé. Fichiers créés : %d, modifiés : %d. Sauvegardes : %s' % (
        len(S.created), len(S.modified), os.path.join(BACKUP_ROOT, S.ts)), 'g')
    for w in S.warnings:
        say(' ! ' + w, 'y')
    say(' -> REDÉMARREZ le serveur (run_petro_dashbord.bat / service Windows) puis faites Ctrl+F5 dans le navigateur.')
    say('=' * 78)


if __name__ == '__main__':
    main()
