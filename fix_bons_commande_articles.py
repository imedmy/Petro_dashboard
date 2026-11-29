#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fix_bons_commande_articles.py
=============================
Script de correction pour Petro_dashboard.

Ce script réalise 2 corrections (idempotent, avec sauvegarde automatique) :

  1) LIEN ARTICLE  (/core/bons-commande/)
     Avant : le code article ouvre   /articles/article-caracteristiques/?cod_art=XXXX
     Après : le code article ouvre   /articles/?cod_art=XXXX
             -> la page /articles/ reçoit le code comme une RECHERCHE :
                * le champ "Code Article" est pré-rempli (opérateur "Égal à"),
                * la liste est filtrée automatiquement,
                * la ligne de l'article est sélectionnée automatiquement
                  (les onglets Statistiques / Caractéristiques / Codification /
                  IA / Liés sont alors activés),
                * option : &tab=caract | stats | codification | ai | related
                  pour ouvrir directement un onglet.

  2) DEVISE
     Remplace tout "DZD" (et variantes : fr-DZ, ar-DZ, "DA", "Dinar Algérien")
     par "TND" / "fr-TN" / "Dinar Tunisien" dans les fichiers liés aux
     bons de commande.

UTILISATION (depuis le dossier du projet, là où se trouve manage.py) :

    python fix_bons_commande_articles.py              # applique les corrections
    python fix_bons_commande_articles.py --dry-run    # simule seulement
    python fix_bons_commande_articles.py --restore    # annule (dernière sauvegarde)
    python fix_bons_commande_articles.py --root C:\\chemin\\Petro_dashboard

Après exécution : redémarrez le serveur / service Windows
(les templates Django sont mis en cache en production) et faites Ctrl+F5.
"""

import argparse
import os
import re
import shutil
import sys
from datetime import datetime

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
BACKUP_DIR_NAME = "_backup_fix_bons_commande"
MARKER = "PETRO_ARTICLE_DEEPLINK"

SKIP_DIRS = {
    ".git", ".idea", ".vscode", "venv", ".venv", "env", "node_modules",
    "staticfiles", "vendor", "migrations", "__pycache__", "media", "logs",
    BACKUP_DIR_NAME, "Pour lancer le serveur a traver un service windows",
}
SCAN_EXT = (".html", ".js", ".py")
SELF_NAMES = {os.path.basename(__file__).lower()}

ARTICLES_TEMPLATE_CANDIDATES = [
    os.path.join("apps", "articles", "templates", "articles", "articles.html"),
    os.path.join("apps", "articles", "templates", "articles", "article.html"),
    os.path.join("templates", "articles", "articles.html"),
    os.path.join("templates", "articles", "article.html"),
]

# Fichiers considérés comme "liés aux bons de commande" (pour la devise)
BC_HINT = re.compile(
    r"bons?[_\-]commande|bon_?commande|bonDevise|suivi_etapes", re.IGNORECASE
)

# --------------------------------------------------------------------------- #
# Utilitaires
# --------------------------------------------------------------------------- #
def read_text(path):
    """Lit un fichier en conservant les fins de ligne (CRLF/LF)."""
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


def write_text(path, content):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(content)


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def should_skip_file(name):
    low = name.lower()
    if low in SELF_NAMES:
        return True
    if low.startswith("upgrade_bons_commande"):
        return True
    if ".bak" in low:
        return True
    if " -old" in low or low.endswith("-old.py"):
        return True
    return False


def iter_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        # ignorer static/vendor
        rel = os.path.relpath(dirpath, root).replace("\\", "/")
        if rel.startswith("static/vendor"):
            dirnames[:] = []
            continue
        for fn in filenames:
            if fn.lower().endswith(SCAN_EXT) and not should_skip_file(fn):
                yield os.path.join(dirpath, fn)


class Report:
    def __init__(self):
        self.changes = []   # (relpath, [descriptions])
        self.warnings = []

    def add(self, rel, desc):
        for r, d in self.changes:
            if r == rel:
                d.append(desc)
                return
        self.changes.append((rel, [desc]))


# --------------------------------------------------------------------------- #
# 1) Correction du lien article
# --------------------------------------------------------------------------- #
# NB : l'ordre est important (du plus spécifique au plus général).
LINK_RULES = [
    # {% url 'articles:article_caracteristiques_with_cod_detail' var %}  -> /articles/?cod_art=var
    (
        re.compile(
            r"\{%\s*url\s+['\"]articles:article_caracteristiques_with_cod_detail['\"]\s+([^%}]+?)\s*%\}"
        ),
        lambda m: "{% url 'articles:list' %}?cod_art={{ " + m.group(1).strip() + "|urlencode }}",
        "url Django *_detail -> articles:list?cod_art=",
    ),
    # {% url 'articles:article_caracteristiques_with_cod' %}  -> {% url 'articles:list' %}
    (
        re.compile(
            r"\{%\s*url\s+['\"]articles:article_caracteristiques_with_cod['\"]\s*%\}"
        ),
        lambda m: "{% url 'articles:list' %}",
        "url Django -> articles:list",
    ),
    # /articles/article-caracteristiques/${code}/   (code dans le chemin)  -> /articles/?cod_art=${code}
    (
        re.compile(
            r"(?P<p>/articles/)article-caracteristiques/(?P<v>\$\{[^}]+\}|\{\{[^}]+\}\})/?"
            r"(?!\?)"
        ),
        lambda m: m.group("p") + "?cod_art=" + m.group("v"),
        "chemin /article-caracteristiques/<code>/ -> /articles/?cod_art=<code>",
    ),
    # /articles/article-caracteristiques/?cod_art=   ou   /articles/article-caracteristiques?cod_art=
    (
        re.compile(r"/articles/article-caracteristiques/?(?=\?cod_art=)"),
        lambda m: "/articles/",
        "/articles/article-caracteristiques/?cod_art= -> /articles/?cod_art=",
    ),
    # Fallback : '/articles/article-caracteristiques/' + ...  -> '/articles/' + ...
    (
        re.compile(r"/articles/article-caracteristiques/?"),
        lambda m: "/articles/",
        "fallback /articles/article-caracteristiques/ -> /articles/",
    ),
]


def fix_links(text, rel, rep):
    new = text
    for rx, repl, desc in LINK_RULES:
        def _sub(m, _repl=repl, _desc=desc):
            rep.add(rel, "L%d  lien: %s" % (line_of(new, m.start()), _desc))
            return _repl(m)
        new = rx.sub(_sub, new)
    return new


# --------------------------------------------------------------------------- #
# 2) Correction de la devise  DZD -> TND
# --------------------------------------------------------------------------- #
def _keep_case(src, dst):
    if src.isupper():
        return dst.upper()
    if src.islower():
        return dst.lower()
    return dst


def _dinar(m):
    word = m.group(0)
    plural = "s" if m.group("pl") else ""
    out = "Dinar%s Tunisien%s" % (plural, plural)
    return out.upper() if word.isupper() else out


CURRENCY_RULES = [
    (re.compile(r"(?<![A-Za-z])([fa][rR])-DZ(?![A-Za-z])"),
     lambda m: m.group(1) + "-TN", "locale xx-DZ -> xx-TN"),
    (re.compile(r"(?<![A-Za-z])ar-DZ(?![A-Za-z])"),
     lambda m: "ar-TN", "locale ar-DZ -> ar-TN"),
    (re.compile(r"(?<![A-Za-z0-9_])dzd(?![A-Za-z0-9_])", re.IGNORECASE),
     lambda m: _keep_case(m.group(0), "TND"), "DZD -> TND"),
    (re.compile(r"Dinar(?P<pl>s)?\s+Alg[eé]rien(?:s)?", re.IGNORECASE),
     _dinar, "Dinar Algérien -> Dinar Tunisien"),
    # 'DA' / "DA" / ' DA' / " DA"   (chaînes JS/Python)
    (re.compile(r"(?P<q>['\"])(?P<sp>\s?)DA(?P=q)"),
     lambda m: m.group("q") + m.group("sp") + "TND" + m.group("q"), "'DA' -> 'TND'"),
    # >DA<  ou  > DA<  (texte HTML)
    (re.compile(r">(?P<a>\s*)DA(?P<b>\s*)<"),
     lambda m: ">" + m.group("a") + "TND" + m.group("b") + "<", ">DA< -> >TND<"),
    # ${montant} DA   (template literal JS)
    (re.compile(r"(?<=\})(?P<sp>\s)DA(?![A-Za-z0-9_])"),
     lambda m: m.group("sp") + "TND", "} DA -> } TND"),
]


def fix_currency(text, rel, rep):
    new = text
    for rx, repl, desc in CURRENCY_RULES:
        def _sub(m, _repl=repl, _desc=desc):
            rep.add(rel, "L%d  devise: %s" % (line_of(new, m.start()), _desc))
            return _repl(m)
        new = rx.sub(_sub, new)
    return new


# --------------------------------------------------------------------------- #
# 3) Amélioration de articles.html  (réception du code par la recherche)
# --------------------------------------------------------------------------- #
DEEPLINK_JS = r"""
<!-- %(marker)s : ouverture de /articles/?cod_art=XXXX (depuis Bons de commande) -->
<script>
(function () {
    'use strict';
    var params = new URLSearchParams(window.location.search);
    var code = (params.get('cod_art') || params.get('code') || '').trim();
    if (!code) { return; }
    var wantedTab = (params.get('tab') || '').trim().toLowerCase();
    var TAB_MAP = {
        stats: '#stats-tab', statistiques: '#stats-tab',
        caract: '#caract-tab', caracteristiques: '#caract-tab',
        codification: '#codification-tab', ai: '#ai-tab', ia: '#ai-tab',
        related: '#related-tab', lies: '#related-tab'
    };
    var handled = false;

    function toast(msg, type) {
        if (typeof window.showToast === 'function') { window.showToast(msg, type || 'info'); }
    }

    // 1) Pré-remplir le formulaire de recherche AVANT l'initialisation du tableau
    function prefill() {
        var input = document.querySelector('input[name="cod_art"]');
        if (input) { input.value = code; }
        var op = document.querySelector('select.filter-operator[data-target="cod_art"]');
        if (op) { op.value = 'exact'; }
        // si le tableau est déjà initialisé (ordre inattendu) -> recharger
        if (window.articlesApp && window.articlesApp.dataTable) {
            window.articlesApp.dataTable.ajax.reload();
        }
    }
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', prefill);
    } else {
        prefill();
    }

    // 2) Après le 1er affichage du tableau : sélectionner la ligne de l'article
    function onDraw() {
        if (handled) { return; }
        var api = window.articlesApp && window.articlesApp.dataTable;
        if (!api) { return; }
        handled = true;

        var wanted = code.toUpperCase();
        var node = null, total = 0;
        api.rows().every(function () {
            total++;
            var d = this.data();
            if (d && String(d.COD_ART || '').trim().toUpperCase() === wanted && !node) {
                node = this.node();
            }
        });

        if (!node) {
            if (total === 0) {
                toast('Article ' + code + ' introuvable', 'warning');
            }
            return;
        }

        // même comportement qu'un clic utilisateur : sélection + activation des onglets
        window.jQuery(node).trigger('click');
        try { node.scrollIntoView({ behavior: 'smooth', block: 'center' }); } catch (e) {}

        if (wantedTab && TAB_MAP[wantedTab] && window.bootstrap) {
            var tabBtn = document.querySelector(TAB_MAP[wantedTab]);
            if (tabBtn) {
                window.bootstrap.Tab.getOrCreateInstance(tabBtn).show();
            }
        }
    }

    function bindDraw(tries) {
        if (window.jQuery) {
            window.jQuery(document).on('draw.dt', '#articlesTable', onDraw);
        } else if (tries < 100) {
            setTimeout(function () { bindDraw(tries + 1); }, 50);
        }
    }
    bindDraw(0);
})();
</script>
""" % {"marker": MARKER}


# --------------------------------------------------------------------------- #
# Sauvegarde / restauration
# --------------------------------------------------------------------------- #
def backup_file(root, path, stamp):
    rel = os.path.relpath(path, root)
    dest = os.path.join(root, BACKUP_DIR_NAME, stamp, rel)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.copy2(path, dest)


def restore_latest(root):
    base = os.path.join(root, BACKUP_DIR_NAME)
    if not os.path.isdir(base):
        print("Aucune sauvegarde trouvée dans", base)
        return 1
    stamps = sorted(os.listdir(base))
    if not stamps:
        print("Aucune sauvegarde trouvée.")
        return 1
    latest = os.path.join(base, stamps[-1])
    count = 0
    for dirpath, _dirs, files in os.walk(latest):
        for fn in files:
            src = os.path.join(dirpath, fn)
            rel = os.path.relpath(src, latest)
            dst = os.path.join(root, rel)
            shutil.copy2(src, dst)
            print("  restauré :", rel)
            count += 1
    print("\n%d fichier(s) restauré(s) depuis %s" % (count, stamps[-1]))
    return 0


# --------------------------------------------------------------------------- #
# Programme principal
# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="Correctif Bons de commande / Articles / Devise TND")
    ap.add_argument("--root", default=os.getcwd(), help="dossier racine du projet (contient manage.py)")
    ap.add_argument("--dry-run", action="store_true", help="simulation : n'écrit rien")
    ap.add_argument("--restore", action="store_true", help="restaure la dernière sauvegarde")
    ap.add_argument("--no-currency", action="store_true", help="ne pas toucher à la devise")
    ap.add_argument("--no-links", action="store_true", help="ne pas toucher aux liens")
    ap.add_argument("--no-articles", action="store_true", help="ne pas modifier articles.html")
    args = ap.parse_args()

    root = os.path.abspath(args.root)
    if not os.path.exists(os.path.join(root, "manage.py")):
        # essayer le dossier du script
        here = os.path.dirname(os.path.abspath(__file__))
        if os.path.exists(os.path.join(here, "manage.py")):
            root = here
        else:
            print("ERREUR : manage.py introuvable dans %s\n"
                  "Placez ce script à la racine du projet ou utilisez --root." % root)
            return 2

    print("=" * 70)
    print(" Petro_dashboard - correctif Bons de commande / Articles / TND")
    print(" Projet :", root)
    print(" Mode   :", "SIMULATION (dry-run)" if args.dry_run else "APPLICATION")
    print("=" * 70)

    if args.restore:
        return restore_latest(root)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    rep = Report()
    pending = {}   # path -> new content

    # --- liens + devise ---------------------------------------------------- #
    for path in iter_files(root):
        rel = os.path.relpath(path, root)
        try:
            original = read_text(path)
        except (UnicodeDecodeError, OSError):
            continue

        new = original

        relp = rel.replace("\\", "/")
        if (not args.no_links
                and ("article-caracteristiques" in new or "article_caracteristiques_with_cod" in new)
                and os.path.basename(path).lower() != "urls.py"
                and not relp.startswith("apps/articles/")):
            new = fix_links(new, rel, rep)

        if not args.no_currency and BC_HINT.search(original) and \
           re.search(r"dzd|[fa][rR]-DZ|ar-DZ|\bDA\b|Alg[eé]rien", new, re.IGNORECASE):
            new = fix_currency(new, rel, rep)

        if new != original:
            pending[path] = new

    # --- articles.html ----------------------------------------------------- #
    if not args.no_articles:
        art_path = None
        for cand in ARTICLES_TEMPLATE_CANDIDATES:
            p = os.path.join(root, cand)
            if os.path.isfile(p):
                art_path = p
                break
        if art_path is None:
            rep.warnings.append("articles.html introuvable (cherché : %s)" % ", ".join(ARTICLES_TEMPLATE_CANDIDATES))
        else:
            rel = os.path.relpath(art_path, root)
            current = pending.get(art_path) or read_text(art_path)
            # patch_articles_template relit le fichier ; on lui passe le contenu courant
            tmp_text = current
            if MARKER in tmp_text:
                rep.warnings.append("%s : déjà amélioré - ignoré" % rel)
            else:
                nl = "\r\n" if "\r\n" in tmp_text else "\n"
                block = DEEPLINK_JS.replace("\r\n", "\n").replace("\n", nl).lstrip("\r\n")
                m = re.search(r"[ \t]*<script[^>]*articles-table[^>]*>\s*</script>", tmp_text)
                if m:
                    pos, why = m.start(), "avant articles-table.js"
                else:
                    ends = list(re.finditer(r"\{%\s*endblock\s*(?:\w+\s*)?%\}", tmp_text))
                    pos, why = (ends[-1].start(), "avant le dernier endblock") if ends else (None, None)
                if pos is None:
                    rep.warnings.append("%s : aucune ancre trouvée, script NON ajouté" % rel)
                else:
                    pending[art_path] = tmp_text[:pos] + block + nl + tmp_text[pos:]
                    rep.add(rel, "L%d  recherche par code (?cod_art=) : script ajouté %s" %
                            (line_of(tmp_text, pos), why))

    # --- écriture ---------------------------------------------------------- #
    if not pending:
        print("\nRien à modifier : tout est déjà à jour.")
    else:
        print("\nFichiers modifiés (%d) :" % len(pending))
        for rel, descs in rep.changes:
            print("\n  * %s" % rel)
            shown = 0
            for d in descs:
                if shown < 12:
                    print("      - " + d)
                shown += 1
            if shown > 12:
                print("      ... (+%d autres)" % (shown - 12))

        if args.dry_run:
            print("\n[dry-run] Aucun fichier écrit.")
        else:
            for path, content in pending.items():
                backup_file(root, path, stamp)
                write_text(path, content)
            print("\nSauvegarde : %s" % os.path.join(BACKUP_DIR_NAME, stamp))

    for w in rep.warnings:
        print("  [!] " + w)

    # --- vérification finale ----------------------------------------------- #
    if not args.dry_run:
        left_links, left_cur = [], []
        for path in iter_files(root):
            rel = os.path.relpath(path, root)
            relp = rel.replace("\\", "/")
            if os.path.basename(path).lower() == "urls.py" or relp.startswith("apps/articles/"):
                continue
            try:
                t = read_text(path)
            except Exception:
                continue
            for m in re.finditer(r"article-caracteristiques|article_caracteristiques_with_cod", t):
                left_links.append("%s:L%d" % (rel, line_of(t, m.start())))
            if BC_HINT.search(t):
                for m in re.finditer(r"dzd", t, re.IGNORECASE):
                    left_cur.append("%s:L%d" % (rel, line_of(t, m.start())))
        print("\nVérification :")
        print("  - liens restants vers article-caracteristiques :", left_links or "aucun  OK")
        print("  - occurrences restantes de DZD                 :", left_cur or "aucune  OK")

    print("\nTerminé. Redémarrez le serveur (service Windows) puis Ctrl+F5 dans le navigateur.")
    print("Test : /articles/?cod_art=<un code article>   (ajoutez &tab=caract pour l'onglet Caractéristiques)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
