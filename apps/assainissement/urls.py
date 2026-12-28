# apps/assainissement/urls.py   [ASSAIN]
from django.urls import path

from . import views

app_name = 'assainissement'

# NB : les noms contiennent des « verbes » (create / update / delete / import) que le contrôle des droits
#      (core/permissions.py) rattache aux droits Ajout / Modification / Suppression.
urlpatterns = [
    path('', views.index, name='index'),
    path('campagne/<int:annee>/', views.campagne_detail, name='campagne_detail'),

    path('api/campagnes/', views.api_campagne_list, name='api_campagne_list'),
    path('api/campagnes/create/', views.api_campagne_create, name='api_campagne_create'),
    path('api/campagnes/update/', views.api_campagne_update, name='api_campagne_update'),
    path('api/campagnes/delete/', views.api_campagne_delete, name='api_campagne_delete'),
    path('api/campagne/<int:annee>/stats/', views.api_stats, name='api_stats'),
    path('api/campagne/<int:annee>/lignes/', views.api_lignes, name='api_lignes'),
    path('api/campagne/<int:annee>/colis/', views.api_colis, name='api_colis'),
    path('api/liste/create/', views.api_liste_create, name='api_liste_create'),
    path('api/lignes/update/', views.api_ligne_update, name='api_ligne_update'),
    path('api/lignes/delete/', views.api_ligne_delete, name='api_ligne_delete'),
    path('api/import/', views.api_import_excel, name='api_import_excel'),
    path('campagne/<int:annee>/export/', views.export_liste, name='export_liste'),

    # intégration /articles/ (onglet « Détails (Déclassé) » + lignes barrées)
    path('api/article-codes/', views.article_codes, name='article_codes'),
    path('api/article/<str:cod_art>/', views.article_declasse, name='article_declasse'),
]
