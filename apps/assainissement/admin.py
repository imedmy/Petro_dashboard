# apps/assainissement/admin.py   [ASSAIN]
from django.contrib import admin

from .models import Campagne, Colis, ImportLog, Ligne


@admin.register(Campagne)
class CampagneAdmin(admin.ModelAdmin):
    list_display = ('annee', 'libelle', 'statut', 'date_debut', 'date_cloture')
    list_filter = ('statut',)


@admin.register(Colis)
class ColisAdmin(admin.ModelAdmin):
    list_display = ('code', 'type_colis', 'lieu', 'lot', 'origine', 'parent', 'campagne')
    list_filter = ('campagne', 'origine', 'type_colis')
    search_fields = ('code',)


@admin.register(Ligne)
class LigneAdmin(admin.ModelAdmin):
    list_display = ('cod_art', 'lib_art', 'campagne', 'origine', 'decision', 'qte', 'valeur', 'emballage_code')
    list_filter = ('campagne', 'origine', 'decision')
    search_fields = ('cod_art', 'lib_art')
    raw_id_fields = ('colis',)


@admin.register(ImportLog)
class ImportLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'fichier', 'campagne', 'nb_lignes', 'nb_colis', 'statut')
