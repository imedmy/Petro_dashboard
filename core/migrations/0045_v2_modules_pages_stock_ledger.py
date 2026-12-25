# -*- coding: utf-8 -*-
# [UPGRADE-V2]  migration écrite à la main : UNIQUEMENT les changements de cette mise à niveau
# (modules / pages enrichies / grand-livre de stock). Aucune autre table n'est modifiée.
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0044_stockevolution'),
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
