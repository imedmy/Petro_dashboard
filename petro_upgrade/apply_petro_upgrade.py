#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
===============================================================================
 apply_petro_upgrade.py  —  Mise à niveau de Petro_dashboard
===============================================================================
 Ce script applique, en UNE commande, toutes les évolutions demandées :

  1. /articles/statistiques/  ->  "Statistiques & Historiques" (vue globale)
       - même présentation que l'onglet Statistiques de /articles/
       - SANS filtre "Code Article"
       - filtres : Nature Stock, Valeur Article, Classe de coût, Centre de coût,
         période, recherche libre
       - nouvel onglet "Commandées" (articles commandés : qté commandée /
         reçue / reste, statut, fournisseur, montant, filtre par fournisseur)
       - onglet "Résumé" (entrées / sorties / solde)
       - requêtes optimisées (pagination SQL Server, 1 requête agrégée en cache,
         chargement tardif, plus de jointures inutiles) + export Excel complet

  2. Paramétrage : nouvelles interfaces (lecture seule sur la base ERP)
       - Centres de coût      (+ top articles consommés, conso mensuelle)
       - Classes de coût      (idem)
       - Fournisseurs         (+ historique de commandes, top articles commandés)
       - Unités de mesure, Devises, Centres de responsabilité
       - page d'accueil "Paramétrage — Référentiels ERP"

  3. Menu (base.html) mis à jour + routes (urls.py) + fichier SQL pour le DBA.

 Utilisation (depuis la racine du projet, là où se trouve manage.py) :

     python apply_petro_upgrade.py              # applique les changements
     python apply_petro_upgrade.py --dry-run    # affiche ce qui serait fait
     python apply_petro_upgrade.py --rollback   # annule (dernière sauvegarde)
     python apply_petro_upgrade.py --extract D  # extrait les fichiers lisibles dans D

 Sécurité : chaque fichier modifié est sauvegardé dans _upgrade_backup/<date>/.
 Aucune migration, aucune écriture sur SQL Server, aucun collectstatic requis.
 Le script est idempotent (on peut le relancer sans dupliquer les modifications).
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

MARK = "[UPGRADE-STATS]"
BACKUP_DIR = "_upgrade_backup"

# --- Fichiers embarqués (zlib + base64) : chemin relatif -> contenu ----------
PAYLOAD = {
    'apps/articles/sql/optimisation_indexes.sql': (
        'eNq1VsFyo0YQvesrunyIYBfL5c0mh2w2VRiNbRIEWkC7vlEIxjZeYPDMoNrNaa+55wNyXOWUe27hT/Il6RmQJTsux5U4OjGi502/'
        '1z2vOXgGr5/yNwIA1siiKkQqC1YnRZ3TD1RMxHUJ8OennwG6T0DOup+cRUxCmNsheASmRzZMCXg2HNkRARLOwYjeeBBRvqLcHClY'
        'j0LGqkZSSJumLDLEP4c9h9WiLSXdAyok0BpKmsmWUxC0LSl8g2sQGS8aCfm4bS54mlOFVo/ph26dtQgXusQH0XLYnjgBhwrQuYNg'
        'Ne7FZUicYDaz/akdu4EfaZ6srmlZUqEgr9sC0izr1mX3mdNaZZMxzGQvkpirkMV1iyhfwCk+M65XmLWEPZvLIkMQxa9K67xbi72J'
        '5rwPzmWKgUMqimLDmezWF90ampSDewx+EKOgbhRHYAxMOb1ibbosqTnpUQhmkCwPJ5P+4SWqU+FrzLH7VWKKit7bBYlQr75gHHVr'
        'uQCpUARq0PKsZwlgZJqy5tswLhVMnkqaLOEAKeRJyiU+1W1FOUuWrDYnYOcpVu5HUPtqVg1IWbGPJyM4nlDAiqlURHbZrasU8uL8'
        'XOloKYkkMsfd+ThdMp7rYrW16oemoAPFGcV/MSZdpbU8SBvefRa4oBlEJIYoxqJFsetEELszAoGvtz1p78Ozg9Fofx8OTfCKixqZ'
        '5nRTUtWJV6yodWuqwvl//Hbr9XNI+y4Y3SlpRDzixHAIx2EwA/FRTIYrBe9OSUigTisKr2HsniWee+KrHk38xYyEQaIenWCa2GE8'
        'BuxbYMsrvB1JkeOG4Oh7xE3cqTHe7Bubpq6LExI7JpiF73iLCK8pmYLrT8kZPHxIX1T8BT5swsDYxlkwBJoIh9B44w35saFJIWll'
        'wZuYWDAP8YyF78YWQhypYAvUkiQzEpmvRieB1viFCc4gnUBpz4tSDsI23ZoXDBU1nsM5tm1dCLQC9JB/r+tw7UmCN18tHhRzE/wo'
        'Me8i7yq4eQfG8HJHtTuakuQ4WIS+BceefZLYvr/weqmegPMW/n+gvQW/n/kut40KNz3wpYl1zy5pQpcZ9gCnkrN2pa0LMjQl7Wt4'
        'w7rftffXgFYERolOBSVj79tG9wva1H/pjZsMEgR6UKGbyEdJdAt3V5wtZUOlvu0JTTnJWCu3Er000fkC5weUZ76YzTXhwWfQoVep'
        'MvknMB59xsYFkre294+Wo3c8Soh7sXcF6QkaQ4QFQ8iOMor6VpOvTJipPqlQL+UdSKlqUI8GzULPp9szT8/Gbo1zU4DR/QKpnmTo'
        'Jwilci8wGAqc2an+3DD6SWj2o2dbnH4sWjtT0YJrjKxW6k8cyvhNkL23ICtTIXQVLdipqDrtQZm+1VknfdLJ8sV3SZ/IkKYS6m8h'
        '22SfKk9L9ZQCQLnVyV9j/+1+/KB+V0pmIy3wapbj4VNRdaEY1L/gTOCnQInnC017MZ8q2jsT/Ga2vHPjUzheeF7k2P6r+4NvzORO'
        '8F+S9Ffz'
    ),
    'apps/articles/stats_general.py': (
        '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'
    ),
    'apps/articles/templates/articles/statistiques.html': (
        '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'
        'toTUsoPMuLOhvn9R+VrG/wMrh+Vz'
    ),
    'apps/articles/views_stats.py': (
        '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'
    ),
    'apps/parametrage/apps.py': (
        'eNpFzkEOwiAQBdA9p5hddcMBTFxUE9fegExlIBhgCNDeyXN4MaGtOtv/5s+YzAH0E6NliSkVcCFxrjCmdOVonBVCPDyWAnfMGKhm'
        'tLQlh585ngS00WRw9lXhXFkZR17DGYa9XE8ysCZf5MXZsYlbB8O6GFtxp/0Bmf53tnShPHEh9VXrI+/XLj50FUJC'
    ),
    'apps/parametrage/templates/parametrage/index.html': (
        'eNrFVetqIzcU/p+nODiY2FCNL5t1tmPHUEr/LssWCv0VZOmMR41mNJU0vtQY+hB9iTxH3qRP0iPNxLGd7MLCksaQsc6c6/d9R951'
        'ATceS+mgs+AOk9wXugPd/cWuCwttxD145TWS5RO3vHh88JYvERh8fnzIHh8sll6hdvDL508UQYmaIErwnIEqWH4nnAvmmfNbjfOL'
        'pLJMcCthB1K5SvNtGr2n4MmfSRTGcq9MmZamxCkIo41NVZmjVX4KCy7ul9bUpUwvsywjg7ESbTqqNuCMVhIu8UcUeHjDvKnS68Pb'
        'Fbc9xkR/egHPf62n5VLVLh2Nq80UKi6lKpfpKBlZLGCUjOkxhRzVMvfpaDjsUseWl07FZrnWkIzeuynsDyOmuVmhpUGjX2ZskcZv'
        'mnv8vcfeVZt+6HLDXM6lWadDmFCfow/0zy4XvDf8IXyS4Yf+Cxiei0CihKEaayV9nl5PQu9tk83hteGOUDwA0pZoUH2iJtNI7lyr'
        'ZcmUx8KlgphHO4U/audVtmXC0Ln0B3tGZ+bUX0jIXUfIjnsVpadej30m0Sda1k3bN8NhCJoNWsV8UV9t6aguqVYgNHfuthPMXJU0'
        'c6Zrorxi7zpzovvYp1i0RjLn4yPrsDOfqafzQsFCsSVy24izsqrgdksuAzWHk8X49+9/XlmN2SAft1VcESTSJo7Zitqj7Mx/NqWr'
        'tY+aB4kOPF9oekgE+5RQYDhqDmFXIUBtOS1nT6PwtUVwWGvsA1+hABdSETd/1iHJVe2VVi5mTwjS0EUEY0BonKNizRqWB2AIZ9Is'
        'CFAlBPbiGsdZTsDWbDQO2mGFZJP4ZaPZdZuDnPmTayuCDkRebzukunS3A5FE4cF+34HcYnbbocK11XBVBYAx4pvSDB6vyPket9TH'
        'If1pN5IFwR7rlTW6hCWvDoO9jKMVOuM9NkbmMvQV+T4g9lqCUJZlSuuTEmc+a+awUAujifWYv7li9/sXqU8DG+kcayZGk1bEa8Ff'
        'bZQWkMK7oLIIfE3roxyUxsNHum4J2ZaR8GK/D6unXTCTvps9pMDuec2T42zAW8k/W5vQoKbvL6HLibh5fyPPxUM/I5iWPKzHnfN0'
        'XdwFCV29hXbozuBW5GqF36acL4rlYxwDZA2/hkmafF9XyMnlhBsanROjvcIQgSpcMP2kTfONVL4Rcyu632p7x61XQuObclehDcHf'
        'ibvf4iB0Ef/UjPI/ktd+aR9nP6v/AVDdMhw='
    ),
    'apps/parametrage/templates/parametrage/liste.html': (
        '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'
    ),
    'apps/parametrage/urls.py': (
        'eNp9kNEKwiAUQN/9CqEHC4a+j9WPRAyZd8twTtTV+vs0mbmgfLvneg7oDnNjHDPc8hG85QOw2SpHzRP1dhqxuHE9TDQyLEczWY8N'
        '99e0pCu6S3g4hEKq1aGDj5gURYJQ8IPmwWoXlmeEw4mdPSFVsqnUApYKR/9I3gM5VMVFbiRrnJqH2kJ/YtkLvFXSeVjdDP76jfO2'
        '7iYBXykBnktVthLZxooQLPELPpE0t7B0kDOJ/Uxkd/OO/IYLegFl2ouq'
    ),
    'apps/parametrage/views.py': (
        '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'
    ),
}


# =============================================================================
#  Utilitaires
# =============================================================================
class C:
    OK = "\033[92m"; WARN = "\033[93m"; ERR = "\033[91m"; DIM = "\033[90m"; B = "\033[1m"; E = "\033[0m"


if os.name == "nt":
    os.system("")  # active les couleurs ANSI sous Windows 10+


def say(msg, color=""):
    print(f"{color}{msg}{C.E if color else ''}")


def payload_text(rel):
    return zlib.decompress(base64.b64decode(PAYLOAD[rel])).decode("utf-8")


def read_text(path):
    with open(path, "rb") as fh:
        raw = fh.read()
    text = raw.decode("utf-8-sig")
    nl = "\r\n" if "\r\n" in text else "\n"
    return text.replace("\r\n", "\n"), nl


def write_text(path, text, nl="\n"):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(text.replace("\n", nl).encode("utf-8"))


class Session:
    def __init__(self, dry):
        self.dry = dry
        self.stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        self.bdir = os.path.join(BACKUP_DIR, self.stamp)
        self.created, self.modified = [], []

    def backup(self, rel):
        if self.dry:
            return
        dst = os.path.join(self.bdir, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(rel, dst)

    def save_manifest(self):
        if self.dry or not (self.created or self.modified):
            return
        os.makedirs(self.bdir, exist_ok=True)
        with open(os.path.join(self.bdir, "manifest.json"), "w", encoding="utf-8") as fh:
            json.dump({"created": self.created, "modified": self.modified}, fh, indent=2)


def check_root():
    needed = ["manage.py", os.path.join("apps", "articles", "urls.py"),
              os.path.join("templates", "base.html"), os.path.join("petro_dashboard", "urls.py")]
    missing = [p for p in needed if not os.path.exists(p)]
    if missing:
        say("✗ Ce script doit être lancé depuis la racine de Petro_dashboard.", C.ERR)
        say("  Fichiers introuvables : " + ", ".join(missing), C.ERR)
        sys.exit(1)


# =============================================================================
#  Étape 1 : fichiers nouveaux / remplacés
# =============================================================================
def install_files(s):
    say("\n① Copie des fichiers", C.B)
    for rel in sorted(PAYLOAD):
        new = payload_text(rel)
        exists = os.path.exists(rel)
        if exists:
            old, _ = read_text(rel)
            if old == new:
                say(f"   = inchangé   {rel}", C.DIM)
                continue
            s.backup(rel)
            s.modified.append(rel)
            say(f"   ~ remplacé   {rel}", C.WARN)
        else:
            s.created.append(rel)
            say(f"   + créé       {rel}", C.OK)
        if not s.dry:
            write_text(rel, new)


# =============================================================================
#  Étape 2 : patches de fichiers existants
# =============================================================================
def patch_articles_urls(s):
    rel = os.path.join("apps", "articles", "urls.py")
    text, nl = read_text(rel)
    if MARK in text:
        say(f"   = déjà patché {rel}", C.DIM)
        return
    # a) import
    if "views_stats" not in text:
        text, n = re.subn(r"^(from \. import views)[ \t]*$", r"\1\nfrom . import views_stats  # " + MARK,
                          text, count=1, flags=re.M)
        if n == 0:
            say(f"   ✗ import 'from . import views' introuvable dans {rel}", C.ERR)
            return False
    # b) désactive l'ancienne route 'statistiques/' (même nom d'URL)
    text, n_old = re.subn(r"^([ \t]*)(path\(\s*'statistiques/'\s*,\s*views\.statistiques_view[^\n]*)$",
                          r"\1# " + MARK + r" ancienne route désactivée : \2", text, count=1, flags=re.M)
    # c) nouvelles routes en tête de urlpatterns (priorité sur les routes dynamiques api/<cod_art>/)
    new_routes = (
        "    # " + MARK + " Statistiques & Historiques (vue globale)\n"
        "    path('statistiques/', views_stats.statistiques_page, name='statistiques'),\n"
        "    path('api/stats-general/', views_stats.api_stats_general, name='api_stats_general'),\n"
        "    path('api/stats-general/lookups/', views_stats.api_stats_general_lookups, name='api_stats_general_lookups'),\n"
        "    path('api/stats-general/export/', views_stats.api_stats_general_export, name='api_stats_general_export'),\n"
    )
    text, n = re.subn(r"^(urlpatterns\s*=\s*\[)[ \t]*\n", r"\1\n" + new_routes.replace("\\", "\\\\"), text, count=1, flags=re.M)
    if n == 0:
        say(f"   ✗ 'urlpatterns = [' introuvable dans {rel}", C.ERR)
        return False
    if n_old == 0:
        say("   ! ancienne route 'statistiques/' non trouvée (la nouvelle est prioritaire de toute façon)", C.WARN)
    s.backup(rel); s.modified.append(rel)
    if not s.dry:
        write_text(rel, text, nl)
    say(f"   ~ patché     {rel}", C.WARN)
    return True


def patch_root_urls(s):
    rel = os.path.join("petro_dashboard", "urls.py")
    text, nl = read_text(rel)
    if "apps.parametrage.urls" in text:
        say(f"   = déjà patché {rel}", C.DIM)
        return True
    line = "    path('parametrage/', include('apps.parametrage.urls', namespace='parametrage')),  # " + MARK + "\n"
    m = re.search(r"^[ \t]*path\(\s*'core/'\s*,\s*include\([^\n]*\n", text, flags=re.M)
    if m:
        text = text[:m.end()] + line + text[m.end():]
    else:
        text, n = re.subn(r"^(urlpatterns\s*=\s*\[)[ \t]*\n", r"\1\n" + line.replace("\\", "\\\\"), text, count=1, flags=re.M)
        if n == 0:
            say(f"   ✗ 'urlpatterns = [' introuvable dans {rel}", C.ERR)
            return False
    s.backup(rel); s.modified.append(rel)
    if not s.dry:
        write_text(rel, text, nl)
    say(f"   ~ patché     {rel}", C.WARN)
    return True


def patch_menu(s):
    rel = os.path.join("templates", "base.html")
    text, nl = read_text(rel)
    if "parametrage:liste" in text:
        say(f"   = déjà patché {rel}", C.DIM)
        return True
    m = re.search(r"^([ \t]*)<a[^\n]*core:valeur_article_list[^\n]*</a>[ \t]*\n", text, flags=re.M)
    if not m:
        say(f"   ✗ lien 'valeur_article_list' introuvable dans {rel} : ajoutez le menu à la main (voir README)", C.ERR)
        return False
    ind = m.group(1)
    items = [
        ("{% url 'parametrage:liste' 'centres' %}", "bi-diagram-3", "Centres de coût"),
        ("{% url 'parametrage:liste' 'classes' %}", "bi-collection", "Classes de coût"),
        ("{% url 'parametrage:liste' 'fournisseurs' %}", "bi-truck", "Fournisseurs"),
        ("{% url 'parametrage:index' %}", "bi-grid", "Autres référentiels ERP"),
    ]
    block = "".join(f'{ind}<a class="nav-link" href="{u}"><i class="bi {i}"></i> {t}</a>\n' for u, i, t in items)
    block = f"{ind}{{# {MARK} #}}\n" + block
    text = text[:m.end()] + block + text[m.end():]
    # libellé du menu Statistiques
    text = re.sub(r'(<i class="bi bi-bar-chart"></i>)\s*Statistiques(\s*</a>)', r"\1 Statistiques &amp; Historiques\2", text, count=1)
    s.backup(rel); s.modified.append(rel)
    if not s.dry:
        write_text(rel, text, nl)
    say(f"   ~ patché     {rel}", C.WARN)
    return True


def apply_patches(s):
    say("\n② Modification des fichiers existants", C.B)
    ok = True
    for fn in (patch_articles_urls, patch_root_urls, patch_menu):
        if fn(s) is False:
            ok = False
    return ok


# =============================================================================
#  Étape 3 : vérification
# =============================================================================
def run_check():
    say("\n③ Vérification Django (manage.py check)", C.B)
    try:
        r = subprocess.run([sys.executable, "manage.py", "check"], capture_output=True, text=True, timeout=180)
    except Exception as e:
        say(f"   ! impossible d'exécuter la vérification : {e}", C.WARN)
        return None
    out = (r.stdout + r.stderr).strip()
    if r.returncode == 0:
        say("   ✓ " + (out.splitlines()[-1] if out else "OK"), C.OK)
        return True
    say("   ✗ manage.py check a échoué :", C.ERR)
    print("   " + out.replace("\n", "\n   "))
    return False


# =============================================================================
#  Rollback / extract
# =============================================================================
def do_rollback(path=None):
    if not os.path.isdir(BACKUP_DIR):
        say("Aucune sauvegarde trouvée.", C.ERR); return 1
    runs = sorted(d for d in os.listdir(BACKUP_DIR) if os.path.isfile(os.path.join(BACKUP_DIR, d, "manifest.json")))
    if not runs:
        say("Aucune sauvegarde valide.", C.ERR); return 1
    run = path or runs[-1]
    bdir = os.path.join(BACKUP_DIR, run)
    with open(os.path.join(bdir, "manifest.json"), encoding="utf-8") as fh:
        man = json.load(fh)
    say(f"Restauration depuis {bdir}", C.B)
    for rel in man["modified"]:
        src = os.path.join(bdir, rel)
        if os.path.exists(src):
            shutil.copy2(src, rel); say(f"   ↩ restauré  {rel}", C.WARN)
    for rel in man["created"]:
        if os.path.exists(rel):
            os.remove(rel); say(f"   ✂ supprimé  {rel}", C.WARN)
    say("✓ Retour à l'état précédent. Redémarrez le serveur.", C.OK)
    return 0


def do_extract(dest):
    for rel in sorted(PAYLOAD):
        write_text(os.path.join(dest, rel), payload_text(rel))
        say(f"   {os.path.join(dest, rel)}")
    say("✓ Fichiers extraits (lisibles).", C.OK)


# =============================================================================
def main():
    ap = argparse.ArgumentParser(description="Mise à niveau Petro_dashboard : Statistiques & Historiques + Paramétrage")
    ap.add_argument("--dry-run", action="store_true", help="n'écrit rien, affiche seulement le plan")
    ap.add_argument("--rollback", nargs="?", const="", metavar="DATE", help="annule la dernière (ou la DATE donnée) installation")
    ap.add_argument("--extract", metavar="DIR", help="extrait les fichiers embarqués dans DIR")
    ap.add_argument("--no-check", action="store_true", help="ne lance pas manage.py check")
    a = ap.parse_args()

    if a.extract:
        do_extract(a.extract); return 0
    check_root()
    if a.rollback is not None:
        return do_rollback(a.rollback or None)

    say("=== Petro_dashboard — mise à niveau ===" + ("  [DRY-RUN]" if a.dry_run else ""), C.B)
    s = Session(a.dry_run)
    install_files(s)
    ok = apply_patches(s)
    s.save_manifest()

    checked = None
    if not a.dry_run and not a.no_check:
        checked = run_check()

    say("\n=== Résumé ===", C.B)
    say(f"   fichiers créés : {len(s.created)}   modifiés : {len(s.modified)}")
    if not a.dry_run and (s.created or s.modified):
        say(f"   sauvegarde     : {s.bdir}")
    elif not a.dry_run:
        say("   Rien à faire : tout est déjà installé.", C.DIM)
    if a.dry_run:
        say("   (dry-run : rien n'a été écrit)", C.WARN)
        return 0
    if not ok or checked is False:
        say("\n⚠ Certaines étapes ont échoué. Pour revenir en arrière :  python apply_petro_upgrade.py --rollback", C.ERR)
        return 2
    say("\n✓ Terminé. Étapes suivantes :", C.OK)
    say("   1) Redémarrez le serveur / le service Windows (pas de migration, pas de collectstatic).")
    say("   2) Ouvrez  /articles/statistiques/  puis le menu Paramétrage → Centres de coût / Fournisseurs.")
    say("   3) (Optionnel) Donnez apps/articles/sql/optimisation_indexes.sql à votre DBA pour des index supplémentaires.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
