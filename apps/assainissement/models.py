# -*- coding: utf-8 -*-
# apps/assainissement/models.py   [ASSAIN]
"""
Gestion des campagnes d'assainissement des stocks (articles déclassés).

Conception (MySQL, tables préfixées « assain_ ») :

    assain_campagne      1 ligne par année (campagne)
        |
        +-- assain_colis        emballages / regroupements (carton -> caisse / palette -> lieu)
        |
        +-- assain_ligne        articles de la liste (candidats, déclassés, conservés) + résultat
        |
        +-- assain_import_log   journal des imports Excel
"""
from django.conf import settings
from django.db import models


ORIGINE_LOCALE = 'LOCALE'
ORIGINE_ETRANGERE = 'ETRANGERE'
ORIGINE_INCONNUE = 'INCONNUE'
ORIGINE_CHOICES = [
    (ORIGINE_LOCALE, 'Locale'),
    (ORIGINE_ETRANGERE, 'Étrangère'),
    (ORIGINE_INCONNUE, 'Non définie'),
]

DEC_A_EXAMINER = 'A_EXAMINER'
DEC_DECLASSE = 'DECLASSE'
DEC_CONSERVE = 'CONSERVE'
DECISION_CHOICES = [
    (DEC_A_EXAMINER, 'À examiner'),
    (DEC_DECLASSE, 'Déclassé'),
    (DEC_CONSERVE, 'Conservé'),
]

ST_BROUILLON = 'BROUILLON'
ST_LISTE = 'LISTE_PRETE'
ST_ENCOURS = 'EN_COURS'
ST_CLOTUREE = 'CLOTUREE'
STATUT_CHOICES = [
    (ST_BROUILLON, 'Brouillon'),
    (ST_LISTE, 'Liste prête'),
    (ST_ENCOURS, 'En cours (avis techniques)'),
    (ST_CLOTUREE, 'Clôturée'),
]


class Campagne(models.Model):
    annee = models.PositiveSmallIntegerField('Année', unique=True)
    libelle = models.CharField('Libellé', max_length=200, blank=True, default='')
    statut = models.CharField('Statut', max_length=20, choices=STATUT_CHOICES, default=ST_BROUILLON)
    date_debut = models.DateField('Date de début', null=True, blank=True)
    date_cloture = models.DateField('Date de clôture', null=True, blank=True)
    criteres = models.TextField('Critères de la dernière préparation (JSON)', blank=True, default='')
    # [ASSAIN-V2] date de la campagne : sert à retrouver les mouvements des articles 029x APRÈS la campagne
    date_effet = models.DateField("Date d'effet (mouvements pris en compte après cette date)", null=True, blank=True)
    observation = models.TextField('Observation', blank=True, default='')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'assain_campagne'
        ordering = ['-annee']
        verbose_name = "Campagne d'assainissement"
        verbose_name_plural = "Campagnes d'assainissement"

    def __str__(self):
        return "Campagne %s" % self.annee

    @property
    def date_effet_effective(self):
        import datetime as _d
        return self.date_effet or _d.date(self.annee, 12, 31)


class Colis(models.Model):
    """Emballage (carton…) ou regroupement (caisse, palette, rack, groupe…).
    ``parent`` = le regroupement qui contient cet emballage."""
    campagne = models.ForeignKey(Campagne, on_delete=models.CASCADE, related_name='colis')
    code = models.CharField('Code', max_length=40)
    type_colis = models.CharField('Type', max_length=40, blank=True, default='')
    lieu = models.CharField('Lieu', max_length=80, blank=True, default='')
    lot = models.CharField('Lot', max_length=80, blank=True, default='')
    origine = models.CharField('Origine', max_length=10, choices=ORIGINE_CHOICES, default=ORIGINE_INCONNUE)
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='contenu')
    observation = models.CharField('Observation', max_length=255, blank=True, default='')

    class Meta:
        db_table = 'assain_colis'
        ordering = ['code']
        unique_together = [('campagne', 'code')]
        verbose_name = 'Emballage / regroupement'
        verbose_name_plural = 'Emballages / regroupements'

    def __str__(self):
        return "%s (%s)" % (self.code, self.type_colis)


class Ligne(models.Model):
    """Un article d'une campagne : candidat, puis résultat (déclassé / conservé)."""
    campagne = models.ForeignKey(Campagne, on_delete=models.CASCADE, related_name='lignes')
    cod_art = models.CharField('Code article', max_length=50, db_index=True)
    lib_art = models.CharField('Libellé', max_length=255, blank=True, default='')
    origine = models.CharField('Origine', max_length=10, choices=ORIGINE_CHOICES, default=ORIGINE_INCONNUE)
    classe_cout = models.CharField('Classe coût', max_length=10, blank=True, default='')
    service = models.CharField('Service / SG', max_length=40, blank=True, default='')
    emplacement = models.CharField('Emplacement', max_length=30, blank=True, default='')
    nature_stock = models.CharField('Nature du stock', max_length=40, blank=True, default='')
    # [ASSAIN-V2] clé ERP de l'article : COD_ART + NAT_STOCK + VAL_ART
    nat_stock_code = models.CharField('Code nature stock (ERP)', max_length=5, blank=True, default='')
    val_art_code = models.CharField('Code VAL_ART (ERP)', max_length=2, blank=True, default='')
    pct_valeur = models.DecimalField('% Valeur', max_digits=6, decimal_places=2, null=True, blank=True)
    unite = models.CharField('Unité', max_length=10, blank=True, default='')
    qte = models.DecimalField('Quantité', max_digits=16, decimal_places=3, default=0)
    pump = models.DecimalField('PUMP (TND)', max_digits=18, decimal_places=5, default=0)
    valeur = models.DecimalField('Valeur (TND)', max_digits=20, decimal_places=4, default=0)
    date_dernier_mvt = models.DateField('Dernier mouvement', null=True, blank=True)
    avis_technique = models.CharField('Avis technique', max_length=5, blank=True, default='')
    decision = models.CharField('Décision', max_length=12, choices=DECISION_CHOICES, default=DEC_A_EXAMINER)
    # --- conditionnement / regroupement (résultat de l'opération) ---
    colis = models.ForeignKey(Colis, null=True, blank=True, on_delete=models.SET_NULL, related_name='lignes')
    emballage_code = models.CharField('Emballage', max_length=40, blank=True, default='')
    type_colis = models.CharField('Type de colis', max_length=40, blank=True, default='')
    regroupement_code = models.CharField('N° regroupement', max_length=40, blank=True, default='')
    nature_regroupement = models.CharField('Nature regroupement', max_length=40, blank=True, default='')
    lot = models.CharField('Lot', max_length=80, blank=True, default='')
    verif = models.CharField('Vérif.', max_length=20, blank=True, default='')
    observation = models.CharField('Observation', max_length=255, blank=True, default='')
    # --- traçabilité ---
    source_fichier = models.CharField('Fichier source', max_length=150, blank=True, default='')
    ligne_source = models.PositiveIntegerField('N° ligne source', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'assain_ligne'
        ordering = ['campagne_id', 'origine', 'id']
        indexes = [
            models.Index(fields=['campagne', 'decision'], name='assain_lg_camp_dec'),
            models.Index(fields=['campagne', 'origine'], name='assain_lg_camp_ori'),
            models.Index(fields=['campagne', 'cod_art'], name='assain_lg_camp_art'),
            models.Index(fields=['cod_art', 'nat_stock_code', 'val_art_code'], name='assain_lg_cle'),
        ]
        verbose_name = "Ligne d'assainissement"
        verbose_name_plural = "Lignes d'assainissement"

    def __str__(self):
        return "%s / %s" % (self.campagne_id, self.cod_art)


class ImportLog(models.Model):
    campagne = models.ForeignKey(Campagne, null=True, blank=True, on_delete=models.SET_NULL, related_name='imports')
    fichier = models.CharField(max_length=200)
    nb_lignes = models.PositiveIntegerField(default=0)
    nb_colis = models.PositiveIntegerField(default=0)
    statut = models.CharField(max_length=10, default='OK')
    message = models.TextField(blank=True, default='')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'assain_import_log'
        ordering = ['-created_at']
