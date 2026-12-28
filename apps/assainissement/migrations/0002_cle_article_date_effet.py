# [ASSAIN-V2] clé d'article (code + nature + % valeur) et date d'effet de la campagne
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('assainissement', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='campagne',
            name='date_effet',
            field=models.DateField(blank=True, null=True,
                                   verbose_name="Date d'effet (mouvements pris en compte après cette date)"),
        ),
        migrations.AddField(
            model_name='ligne',
            name='nat_stock_code',
            field=models.CharField(blank=True, default='', max_length=5, verbose_name='Code nature stock (ERP)'),
        ),
        migrations.AddField(
            model_name='ligne',
            name='val_art_code',
            field=models.CharField(blank=True, default='', max_length=2, verbose_name='Code VAL_ART (ERP)'),
        ),
        migrations.AddIndex(
            model_name='ligne',
            index=models.Index(fields=['cod_art', 'nat_stock_code', 'val_art_code'], name='assain_lg_cle'),
        ),
    ]
