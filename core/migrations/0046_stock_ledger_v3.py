# -*- coding: utf-8 -*-
# [STOCK-V3] N° de bon (num_bon) dans stock_evolution_workflow + index de jointure
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0045_v2_modules_pages_stock_ledger'),
    ]

    operations = [
        migrations.AddField(model_name='stockevolutionworkflow', name='num_bon',
                            field=models.CharField(blank=True, db_index=True, max_length=40, null=True)),
        migrations.AddField(model_name='stockevolutionworkflow', name='stock_before',
                            field=models.DecimalField(blank=True, decimal_places=3, max_digits=15, null=True)),
        migrations.AddField(model_name='stockevolutionworkflow', name='val_art',
                            field=models.CharField(default='1', max_length=10)),
        migrations.AddField(model_name='stockevolutionworkflow', name='nat_stock',
                            field=models.CharField(default='1', max_length=10)),
        migrations.AddField(model_name='stockevolutionworkflow', name='seq',
                            field=models.PositiveIntegerField(default=0)),
        migrations.AlterField(model_name='stockevolutionworkflow', name='stock_value',
                              field=models.DecimalField(decimal_places=3, max_digits=15)),
        migrations.AlterField(model_name='stockevolutionworkflow', name='movement_qty',
                              field=models.DecimalField(decimal_places=3, default=0, max_digits=15)),
        migrations.AddIndex(model_name='stockevolutionworkflow',
                            index=models.Index(fields=['cod_art', 'num_bon'], name='stock_wf_art_num_idx')),
        migrations.AddIndex(model_name='stockevolution',
                            index=models.Index(fields=['cod_art', 'num_bon'], name='stock_evol_art_num_idx')),
    ]
