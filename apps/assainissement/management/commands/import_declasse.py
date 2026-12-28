# -*- coding: utf-8 -*-
# apps/assainissement/management/commands/import_declasse.py   [ASSAIN]
"""
Charge dans MySQL les résultats des campagnes d'assainissement précédentes (fichiers Excel).

    python manage.py import_declasse declasse_locale_2016.xlsx declasse_Etranger_2016.xlsx \
                                     declasse_2018.xlsx declasse_2022.xlsx
    python manage.py import_declasse fichier.xlsx --annee 2016 --origine LOCALE
    python manage.py import_declasse fichier.xlsx --append       # sans supprimer l'import précédent du même fichier

L'année est déduite du nom du fichier (sinon --annee) ; l'origine du nom / de la feuille / de la colonne « origine ».
Le ré-import d'un même fichier est sûr : ses lignes précédentes sont remplacées (sauf --append).
"""
import os

from django.core.management.base import BaseCommand, CommandError

from apps.assainissement import services
from apps.assainissement.models import ImportLog


class Command(BaseCommand):
    help = "Importe les fichiers Excel declasse_*.xlsx dans les tables assain_*"

    def add_arguments(self, parser):
        parser.add_argument('files', nargs='+')
        parser.add_argument('--annee', type=int, default=None)
        parser.add_argument('--origine', choices=['LOCALE', 'ETRANGERE'], default=None)
        parser.add_argument('--append', action='store_true')
        parser.add_argument('--skip-existing', action='store_true',
                            help="ignore les fichiers déjà importés (journal assain_import_log) : ne touche pas aux corrections faites dans l'application")

    def handle(self, *args, **o):
        errors = 0
        for path in o['files']:
            if not os.path.isfile(path):
                self.stderr.write(self.style.ERROR('Fichier introuvable : %s' % path))
                errors += 1
                continue
            self.stdout.write(self.style.MIGRATE_HEADING('> %s' % path))
            if o['skip_existing'] and ImportLog.objects.filter(fichier=os.path.basename(path), statut='OK',
                                                                campagne__isnull=False).exists():
                self.stdout.write('  déjà importé -> ignoré (utilisez sans --skip-existing pour ré-importer)')
                continue
            try:
                res = services.import_workbook(path, annee=o['annee'], origine=o['origine'],
                                               replace=not o['append'], log=self.stdout.write)
            except Exception as e:
                self.stderr.write(self.style.ERROR('  ECHEC : %s' % e))
                errors += 1
                continue
            self.stdout.write(self.style.SUCCESS(
                '  campagne %(annee)s : %(lignes)d lignes, %(colis_crees)d emballages/regroupements créés' % res))
        if errors:
            raise CommandError('%d fichier(s) en erreur' % errors)
