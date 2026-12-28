#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
===============================================================================
 apply_petro_assainissement.py  —  Campagnes d'assainissement des stocks (v1)
 سكريبت تنفيذي: إدارة حملات تطهير المخزون (declassé) + تبويب "Détails (Déclassé)" في /articles/
===============================================================================
 UNE commande applique :

 A) Nouveau module « Assainissement des stocks »  (/assainissement/)
    * Choix de l'ANNÉE de la campagne (création / ouverture), statuts :
      Brouillon -> Liste prête -> En cours -> Clôturée.
    * PRÉPARATION de la liste depuis l'ERP (SQL Server, lecture seule) : critères
      (années sans mouvement, qté surstock, classes coût, nature de stock, origine…),
      aperçu puis génération des lignes « À examiner ».
    * RÉSULTATS : avis technique / décision (Déclassé – Conservé), origine locale / étrangère,
      emballage, type de colis, N° de regroupement, lot, observation — en masse
      (sélection ou tous les résultats filtrés) ; synthèse + graphiques ; export Excel.
    * Import Excel des campagnes précédentes (interface + commande).
    * Nouvelles tables MySQL (migration Django 0001_initial) :
          assain_campagne   (1 ligne par année)
          assain_colis      (emballages / regroupements, hiérarchie parent -> enfant, lieu, lot)
          assain_ligne      (articles de la campagne + décision + conditionnement)
          assain_import_log (journal des imports)
    * Chargement automatique des 4 fichiers d'historique s'ils sont présents :
          declasse_locale_2016.xlsx  declasse_Etranger_2016.xlsx  declasse_2018.xlsx  declasse_2022.xlsx

 B) /articles/  ->  onglet « Détails (Déclassé) » enrichi
    * Les lignes des articles déjà déclassés (classe 029 OU présents dans une campagne
      avec décision « Déclassé ») sont barrées et l'onglet apparaît à la sélection.
    * L'onglet affiche, en plus des données ERP, l'HISTORIQUE d'assainissement : pour chaque
      campagne -> origine, emplacement, quantité, PUMP, valeur, avis technique,
      emballage -> regroupement -> lieu, lot, observation.

 C) Permissions : page « Assainissement des stocks » ajoutée au module « Gestion des articles »
    (core/page_catalog.py + table core_page, sans vider les autres pages).

 Utilisation (depuis la racine du projet, là où se trouve manage.py) :

     python apply_petro_assainissement.py --dry-run        # aperçu, n'écrit rien
     python apply_petro_assainissement.py                  # applique tout
     python apply_petro_assainissement.py --import-dir .   # dossier contenant les declasse_*.xlsx
     python apply_petro_assainissement.py --excel a.xlsx b.xlsx   # fichiers Excel supplémentaires
     python apply_petro_assainissement.py --rollback       # restaure les fichiers sauvegardés
     python apply_petro_assainissement.py --extract DIR    # extrait les fichiers embarqués

 Options : --no-migrate  --no-import  --no-register  --no-articles  --reimport  --collectstatic  --no-check

 Chaque fichier modifié est copié dans _backup_assainissement/<date>/ ; le script est idempotent
 (relançable sans risque). Les corrections faites dans l'application ne sont PAS écrasées :
 un fichier Excel déjà importé est ignoré (utiliser --reimport pour le remplacer).
 Puis REDÉMARREZ le serveur / le service Windows.
===============================================================================
"""
import argparse
import base64
import datetime
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import zlib

MARK = '[ASSAIN]'
BACKUP_ROOT = '_backup_assainissement'
DEFAULT_EXCEL = ['declasse_locale_2016.xlsx', 'declasse_Etranger_2016.xlsx', 'declasse_2018.xlsx', 'declasse_2022.xlsx']

# --- Fichiers embarqués : chemin -> zlib+base64 -------------------------------------------------
PAYLOAD = {
    'apps/assainissement/__init__.py': (
        'eNoDAAAAAAE='
    ),
    'apps/assainissement/admin.py': (
        'eNqVkk1rAyEQhu/+CqGHzUJI7oVCQ06FtJccS1lmdbKZ4qpVtyX/vup+NAlJYU+O4zvjMx8PHKz1a/AeSJP32KIOa5At6ZU9cc7f'
        'N/v95uXtgx2cabn8BN2YlTA6OKo5tda4wLOc9YpVayQqPz5tobXQaFzyrVHkl/wl+3emWfIdxQfG2HP/ncOGfEC3GGNKJlQEm3Js'
        'kmzRi1/TL9lRPrKIyWPyUEnyVsGJP/FFAVojFkteKKpRqWz6AKELyZIQsJJYn92EMqFzWJR/+Q6kIlBON4aWt4BTaRNtusxDFVGR'
        'MMLJRowU33Njl0+TGY2jhnTWWXBxSskSQ2vuQE/Pl/Fn//RxHsGJY4xEJf0Z0q1i89TGYvNldrEVuDBMZjTvkEoU5MnoZH+F7PoG'
        'hZ1LFrY1KAVNqkXObMGU+J8GXGP2Ugc/FclLaZ7YrWZN2z42bHLMbJrDuKKRKAMdSBwJ3XXfdF2pNA8/XKZNGna3ZL+kWEjN'
    ),
    'apps/assainissement/apps.py': (
        'eNptjrsKwkAQRfv9ikGLaJP0gsUaEGxsUoqESXYSVvdFZiP49+aFELGdc+Zwt4AhcIbMqJ1mJksuZuMtDW8AuMmikJfrXTSdt6Ae'
        '6Fqfjhi0Db6LIEPIvWt0K4SozdABuWrNcPfV9gcxZEFRg72JJfbRl40mo+AIydJXVWq9IsPpSbdyMM6jkEyPDi2N6jRxPXsWDFZk'
        'JuMPfFFXeaZyqWxytAFbRwzqxx8WMnD09ZM34gOFtGTc'
    ),
    'apps/assainissement/management/__init__.py': (
        'eNoDAAAAAAE='
    ),
    'apps/assainissement/management/commands/__init__.py': (
        'eNoDAAAAAAE='
    ),
    'apps/assainissement/management/commands/import_declasse.py': (
        'eNq1Vs1u2zgQvuspBg4CSamttDksiixUIOtV02DdBGt3T9nAYKSxzYQiBZJq432avWb3EXqrX2yHEv0Xt0laYHURRQ6H38x831B7'
        '0DvoQa4KLqfHUNtJ77WbCfaAVZU5ZMYwLrkxWKK0hyWTbNoOc1XSV2EOeVkpbccF5oKsManmAHB5MhqdnJ1fBZ1OJ+jPmJ4iFEwa'
        'eD8f/T4AgQb04t7UwjJroKDPnJUVm0oaFeH2qVCRab64L2hMy9GE5zOO2kB2l6OIkyCgA6Ga25mS0CJ0IB7gguVgLFTOBI6PXr76'
        'KbkT5m69klnN5BT1xtqfjfMnn5UL2vn6gdejl0dHzdTzcPrwWie9HpMSERwg+lCaT7lEGFz0TwbZj/mrKpSFh70HxhXF1FWleYka'
        'RNhu38w5FDWUi3/KlasgGIQEa3GPgIaWyazmFp2dVKV7eUOIDJcEzkcRw890wDIGb31IiQLBYII1FwJX37kSijbBl39huePL5yQY'
        'oCNOz6MswlpuY2sQmcVnDcdgiC2CN5zappBRFJXGshKMJh2nDKsnq+QQpRxt/RnKBMFEu7huiBwqyZXGZC2E5JpRkr3tLzTut8Lo'
        'gh9kWivtXThNJQ/Y7bca1B95juabhkmpChRmaX/WvAZqGgRBU+nledEGiPi44cgMRQUpdNo92MhvW0Vrth549jpeODvLrt2rxTI+'
        '6LRqK3ACrCjGJOzagTORQTHpQsU0BeKPbejZTCSbtlE44eQy7IKkKZOGL8L4cXvPH9ph5xWmXNquQ8CofaTnSuKT2z2DyEE+Uy7L'
        '6WXYaoimwuzD8OT8NBtm4dV3+m35Qj5YbrmSaWgssWNsdY1Px2RuedXDO24s9d6v++g+2n1cWdMOEZzst2tKkrxZ/O2pQn0WohtV'
        'a8nEso6+SQg1jUkopC2r6nyGBJVKXd+R+rTGBg95ZdyJpmVESCELnjO31InXZJgR2wR6Fhy4utLrQG0wAZ0ODNHw5WpqojSdaGfA'
        'JahLT4ur462g+YTahFNh4iwTbpxV5Mbx8U523PGJsQWdlXzSBDvyM3OBSTYcXgyj8K1vFMQireqPjt6Ugn0Twn4DJo533HroL1J4'
        'tbOWUy/hssbgazhUbXdxvD87HZ58yMbvspNfz85Po/DNt0+n6CkxjinjFVOugHK91n+irm+oVCahxFjUy+sxXWbM9SfJSp+zLhi6'
        'cmubhhe/PUGv5zzLW3s85kbWQqRvmTAYJw1YEz1SonVqQnjIV+i9gYbWNIxqywU3+Fd7VT2QDVTE640bgXpPGD+vRlbPd9FpdAxd'
        '9uLEy+ST0rfXSt02KSShumaUUl3arkRNw/cXN7dsNVffnVyN7j7CtKH7Zeh7C3knlaY7aduOEqmJV7bp5ZWTJukc8Mf0AZD132X9'
        'lSbwfxfE6I9+PxuNoh1X4ZpgsB+1/xDGAYvaaz0u/P3epSn6YeBmnGts5rG8ZkLQHW0ONU5J6FVzidJ/JpGFOqKLjIq9ERtJrQ1r'
        'O22aEfm27vIo3C+WrTYyMaB0G7HWTbYaF3HwH1HakR8='
    ),
    'apps/assainissement/management/commands/register_assainissement.py': (
        'eNqNVs1u2zgQvuspBioCSakst7fCCxdw0xwK7KZB3J6ygcBItM2UIgWSSmEUfZc9btBH6K1+sQ5J/cZpdwVYoIbz930zHPoZzE5n'
        'UMiSie0CGrOZvbKS4BmQutZzojVhgmlNKyrMvCKCbP2ykBV+lXqu6JZpQ1U+1c3qPQBcr9br1buLmyAMw+BceF1FgROo0RP8+Aar'
        'iRmUVIM2svik4cd3KInQwCnovTaHfyuK21BTVaE6k7gVF1LR3Lmag1tXsmw4TYL16mIN96ykCu01kAbDahfUWQmjCFM+5OEf9C8K'
        '50YnsAAtG1VQWDqPcyvOC2IIl1tElQUBAoN6b3ZSgGfEgv0FDw75RskKyjsitjKzPrOByOyWaAqsqqUy8AbXZ57YIAgKjq6g/Y5H'
        'e8nCpbCjvMYkw9WdbIwloKIODH6qMcPThCytsWcJVsqwglvQjuiezBRKJZlB2sqKCWCi4I0OPfCSbmCHSXAaa8o3KZwS/J3KNin7'
        'OLgepywp1x28v1zUFC4xxBPKY6J7k/dvP/55vk6BWWpdhZ6yHLVEa7hVRJjc5Z8TztGBuCeclcTQvG3DfdC7MkRtkbwlXEgxSk0q'
        'qFgKiCKFGheOUUtIn0w8gm0ftnFK1xEeKRrdwHIJ0ZT/aGowiR4fRUuCkWchTas79WHrkGmDva6yzwqTi1vJntPs/Orq/VUcXv6y'
        'GcitxpU7Wk/1e5gkk2CKmkaJXnTMz7LNcVBJIUepr34mb+9oYXSGGrlUeaEoliS2dC3RT0dcavuMNNzo5ZdJ+EiQiuYbFS3AqeMK'
        'lb2U9FLipQwPeidyayuUComyUgan8PKFVdM5KQy7pyj9oBr6dUBcZXpHFC2x2gaLjv2FBf1bRNmdZMIeI4sjjrxSlML1TTIxJvc0'
        'HgR1Ch5viW5sRXo2mtp15kBIo3huQS3H7fR/WPH6R7R4ccvLIwpewHNXviMiUOQnhdVNpxFbbq1fz4EToMUtm5XSRAkulR1MDsZE'
        '04mtKipNnXoDbB89MXACr9/pdPVAvaEeg0W/7UvyKIzeyc85DgY8As0kkBOkDrsNhQMDp66LkR6F6DZ9hFHPPDFpRj0gsPSPhtNo'
        'tzvKiPH4KK8/np2dr9fDYT5xlyS+u4F+gqP8j8nwtuExk0ZprLbur4f4pEyy8GgS/fY5gbjOur5Edgp1eDg80MiOpq6tcdpTbBqG'
        '7zYU8lNltn1TEEnyO6QhSi/d3TVc2I1hnOkWwAIODwVSB5ejeT97jWOr2OE9/x9/JrIwCX4CiXjUtA=='
    ),
    'apps/assainissement/migrations/0001_initial.py': (
        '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'
    ),
    'apps/assainissement/migrations/__init__.py': (
        'eNoDAAAAAAE='
    ),
    'apps/assainissement/models.py': (
        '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'
    ),
    'apps/assainissement/services.py': (
        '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'
        'pQAVmqvRG1EjvOBfxYP7qNVenhVEi1V5vMnr1oJuqFmv3kK0W1T3s5Vale4EaqGSiMgFboZdIsueic+HYruFaTBMAQ8OKrvI9wbR'
        'YNvTKi0OFMS0g+X33cX2WLt7EQzXSBmy3a3MaiENIXgYxor2fRLVSMfzecOCYHP2eHP+ePNb3CSb325tzrc2Z/Q8o2cu5zo33n3c'
        'QolGa2aoiC7wwUfJOJiE2G1gT8zaZ7/FAY6qqqxcuKBLNWAcpBtt5P4UBh7b1Oyv+dHBH6CU2T3Y3z0ZWXoqaNwxiCjQ2d560uOB'
        'OIdiLNVPVH4r1UDQy3Qb1tGoDTzKNrO0zi4K4le6kfQ2TcslN5zmpD5OqSCU352X1H3TkKTPjKCoZ6hVX+ga6ZyYGPp+qBa+k0Js'
        'lau6wM9ioM50WVFVeJVvbLvBi64KxmjD3fJTiEX0/7mu80rWeMXf4U+9rOrmil5o4zdmJovlfMG94gN2uNTfkEyBYVVFllbx/Jon'
        'goWyDIsI1VUxv1ZPVE4vsiLWUhCT66zmdb5Gj9v0smC1XH5R1aRiRTXVs0HsWZLnbBu8td7UdzSxYIlz2RG+8puqUKUXVblcmKUp'
        'ZAkOo3C+hq3a5t0QYimJsDSzBLsjO6dSftLTOuMx4d+QXoF0XBJNiiLlmfGTKrf1ZR500sglhSdJ81yJ6/ArP98asyc+z4pZfJkm'
        'sDL+6zok/8OiIVM3BvFbDLefGqn6okrnYLFUYPqgf034M3RFoF2kqqMHlavUATGqtAACE8uC3L9zMJi2pmQ+/Y47+h1KW7/44W+h'
        'GNOHiTF+kCtnszehqMrXyJrTYjlHlSOFgUZAs1UMH2p/nhX4MNzmQeOjGk3IjL+OyyK/GZ5WwO/RLwDoGW5bnBvsJBQLYzKYpgEb'
        'SyRHy9cT2w7iMYt/FnXa+Ngq6OX4NGj83ObQoeLThPp5sohzIGWkzuW8qG2IgIPjtCmhYSregmE4X+zAgGbpm9tI/IpXAN3NZY5O'
        '1lok87PsYnn3VzZHed3Ryrz7rych2pnMPxzTEtripN/eGgkIFvcMKCDPkjolq8jmz4jxeW37Y2h9YKLu2vSgBa1MrKQgo2pCnSl9'
        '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'
        'SQ=='
    ),
    'apps/assainissement/templates/assainissement/campagne.html': (
        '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'
    ),
    'apps/assainissement/templates/assainissement/index.html': (
        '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'
        'n+i/+ZS8PkE9mOUrW3boN4iyO6DGjdH/AE9ILLY='
    ),
    'apps/assainissement/urls.py': (
        'eNqNlLFu2zAQhnc9xQEeZKOutRtJABddOjSLxyAQGOriMJBIlqRS95GMrt261S/WI2k5lCUF1kT+P/mRd0fdDJjWtmDWMiGFtdig'
        'dEVrarvSvwDgYbPdbr7dP2bPRjVQvTK5Uytvg2i0Mg40cy9ZdFed9ibwp80yIpeSNQi3kPcPyLNsBvdfYA01WpCqscCVdAKlJBcq'
        'Ev/9hjc0T370F+bcIHMIBbS6ioMKawyDeOYCfrRItMAxxz808pTKKOEsHRa+OVcGC42moYsIJX2MCzDMOcZfEFi7P22AzatqHcG/'
        'q0o8C84crabpttXaYNi7yigLFLxDIy1F+JD5E3w25nm+jClYCVnhfgk+Cbd5mOSLZbKQs0azncTiRki3ZhQ93hXn3Z1bVuiYqDvO'
        'heyJCZJpUXQr7DuL5PK8sRbWdbSB0b9hHxfLMEGN5ig3Wh+RY10nyNEcJUfrI3J8KBPkaI6SozVN7tXMOuYush2klByEK3m1GJYv'
        'aikxKlciuaLqXqTBS73gvTDk+WeBo8UPzkjlU32MN1nzYI0UPNUngWOljhuHdU71ITA2lT4paiXuOdYpKdWv+L1x30fHecxYh021'
        '8/89A6IcDztz6kbMOMGpfxYwV3JHcfie+fV48E3BwpxGvKa2ezwsfAv9BDFJ8MSMOR7QLi5CPuE+c1X1Xl6UyyCfw07FYfZOdnFj'
        'nVnTmpKEuyGywnBBvKR2ugc/Zv8B61BLWw=='
    ),
    'apps/assainissement/views.py': (
        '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'
    ),
    '_patch/articles_block.html': (
        'eNqNkcFqGzEQhu/7FNOEsDFEW2+8pqB1DCHuoZemxMmhlLLI0uxGVCstkowdjB/I9BFyi18s2vW6LTmE6jAI/TOfZv6ZfCAEflzP'
        '59dfvv6EG1Y3rNLoQMTMOSa1dA5r1B4oCKP1fhe0xiwtqNjoSqGHl98w2+88k8rBebhxFSr3uwG8PAMh02ji/JPCaZQI7CQkPPwC'
        'G1gw/quyZqkFPS3LMoeFsQItTZs1OKOkgNMy5UOeHRWisPQ0+ysLPhpn4z+yZUIuHU2HzTqHhgkhdUWTT2OLNaQh5FAzW0lNFsZ7'
        'U/dSDts3vZFHZCI0KKRrFHuipcIAbCNZWdbQNuTAlKw0kR5rR3lwCG0OVVCTrIdOPvaTTxy3svHTaCW1MKvk2+f7u9vi4DlcwSaC'
        'cLgR6B6sonCyOYOlVfBmA5RZL7nCosuM4Wx7ctFV9u//VXucM4a4KG5uZ0XxD4j323+XdEwKqHbnMaSXo6xlJBaDWxzP4/Ylvmh/'
        '+B74gwM8jI7rd8ldRtdOtM1b93rXXgGR5+QR'
    ),
    '_patch/js_declasse_codes.js': (
        'eNqNU8uO2jAU3fMVF6ma2BJ4qu46aFQhYFGpKtUwqIvRCLmOk5gah9pO0Yjhg/iGLvmxXockMEBRvUnk+zjnnnMNt7fw1J9M+p+/'
        'PkPfeiW0hHi3FZo7t9vCPZR/EkS+++Ph/YePAOMpAD9P1bl1EEeFwWS+WPIUf+IIY1wZhS0W0vgWrJSJ8xX7Nnp8GM+Go8EXBB/N'
        'BuPhaIJg16Kvr7De9JoOylV0h7KieA9JYYRXuSE2X1FYtyAclQBplxdW+sIaSLh2sncITrxVJg01rAREvOljgIsiyjC2IJQ5jxO7'
        '78pnJEIRItp087aom1U37faVMZ6O0cbDWf/hBOoZm+GYLTh2RmTcphJIENfJAoVPcuUoaA5aOY9CS1d74o5McSBN40YHloVyyLK7'
        '4PZXISHkaoURrE0SJbLdVroWkFpGtJTH/dLAQY4IpNFU5MZ5EEl66tmecONVoz+mMhF6TK0O0VqiRHqR1VpWBeUdOa7owBqElTFu'
        'kELz7iByfCG7uVWpMhFs6L4wHOYzachhEZBy7Ytl+U/4hJ+5wwiFOzCF1r1r5fNm4vqU08zLEeZ7fifs63N90avak5q9rLE/qFp7'
        '2l8u4ebmwi2LueeP/IeWvXOisT/jH07sGa4f2snkb2lfDuNezD4QM0gZqflMORb+Ce1dTg/YIYHCu/2X+TxNtRyErSRRXL3YLrKI'
        'Ov980KQECvMRSi9BbU4vN+cS/LeOorAW96viQPHhBFEnEkePuX1Bid2bed9sjeBhZY91LLltaCj5C432pSQ='
    ),
    '_patch/js_declasse_history.js': (
        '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'
    ),
}

APP_FILES = [k for k in PAYLOAD if not k.startswith('_patch/')]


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


def read_text(path):
    with open(path, 'rb') as fh:
        raw = fh.read()
    crlf = b'\r\n' in raw
    text = raw.decode('utf-8-sig').replace('\r\n', '\n')
    return text, crlf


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
        if existed:
            old, _ = read_text(path)
            if old == text:
                say('   = %-62s déjà à jour' % rel)
                return
        say('   %s %-62s %s' % ('~' if existed else '+', rel, label), 'c')
        if self.dry:
            return
        if existed:
            self.backup(rel)
            self.modified.append(rel)
        else:
            self.created.append(rel)
        write_text(path, text)

    def patch(self, rel, func, label=''):
        path = self.abs(rel)
        if not os.path.isfile(path):
            self.warnings.append('%s introuvable : %s' % (rel, label))
            say('   ! %-62s INTROUVABLE (%s)' % (rel, label), 'y')
            return False
        text, crlf = read_text(path)
        try:
            new = func(text)
        except PatchError as e:
            self.warnings.append('%s : %s' % (rel, e))
            say('   ! %-62s %s' % (rel, e), 'y')
            return False
        if new is None or new == text:
            say('   = %-62s déjà appliqué' % rel)
            return True
        say('   ~ %-62s %s' % (rel, label), 'c')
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


# =============================================================================
# Correctifs de fichiers existants (idempotents)
# =============================================================================
def patch_settings(text):
    if "'apps.assainissement'" in text:
        return None
    for anchor in ("'apps.projets'", "'apps.users'", "'apps.articles'"):
        m = re.search(r"^([ \t]*)%s,[^\n]*\n" % re.escape(anchor), text, re.M)
        if m:
            ins = "%s'apps.assainissement',   # %s\n" % (m.group(1), MARK)
            return text[:m.end()] + ins + text[m.end():]
    raise PatchError("INSTALLED_APPS : ajoutez manuellement 'apps.assainissement',")


def patch_urls(text):
    if 'assainissement.urls' in text:
        return None
    m = re.search(r"^([ \t]*)path\(\s*'articles/'[^\n]*\n", text, re.M)
    if not m:
        raise PatchError("urls.py : ajoutez path('assainissement/', include('apps.assainissement.urls', namespace='assainissement')),")
    ins = "%spath('assainissement/', include('apps.assainissement.urls', namespace='assainissement')),   # %s\n" % (
        m.group(1), MARK)
    return text[:m.end()] + ins + text[m.end():]


CATALOG_PAGE = """            {'code': 'assainissement', 'fr': "Assainissement des stocks", 'ar': 'تطهير المخزون', 'icon': 'bi-recycle',   # [ASSAIN]
             'route': 'assainissement:index',
             'patterns': ['assainissement:index', 'assainissement:campagne_*', 'assainissement:api_*',
                          'assainissement:export_*']},
"""


def patch_catalog(text):
    new = text
    if "'assainissement:article_*'" not in new:
        m = re.search(r"('shared':\s*\[\s*'articles:\*',)", new)
        if not m:
            raise PatchError("page_catalog.py : module « articles » (shared) introuvable")
        new = new[:m.end()] + " 'assainissement:article_*'," + new[m.end():]
    if "'code': 'assainissement'" not in new:
        m = re.search(r"'articles:api_stats_general\*'\]\},[ \t]*\n", new)
        if not m:
            raise PatchError("page_catalog.py : ancre « stats_globales » introuvable")
        new = new[:m.end()] + CATALOG_PAGE + new[m.end():]
    return None if new == text else new


def patch_articles_html(text):
    if MARK in text:
        return None
    m = re.search(r"^[ \t]*<script src=\"\{% static 'articles/js/articles-table\.js' %\}\"></script>", text, re.M)
    if not m:
        raise PatchError("articles.html : balise <script …articles-table.js> introuvable")
    block = payload_text('_patch/articles_block.html')
    return text[:m.start()] + block + '\n' + text[m.start():]


def patch_articles_js(text):
    if MARK in text:
        return None
    new = text
    # 1) définition d'« article déclassé »
    pat = re.compile(r"^[ \t]*window\.isArticleDeclasse\s*=\s*function\s*\(row\)\s*\{.*?^[ \t]*\};?[ \t]*\n", re.S | re.M)
    if not pat.search(new):
        raise PatchError("articles-table.js : window.isArticleDeclasse introuvable (version inattendue)")
    new = pat.sub(lambda m: payload_text('_patch/js_declasse_codes.js'), new, count=1)
    # 2) ligne barrée
    pat2 = re.compile(r"const isDeclasse\s*=\s*String\(classCout\)\.trim\(\)\.startsWith\('029'\);")
    new = pat2.sub("const isDeclasse = window.isArticleDeclasse(data);   // " + MARK, new, count=1)
    # 3) fonctions d'historique, avant loadDeclasseDetails
    m = re.search(r"^[ \t]*window\.loadDeclasseDetails\s*=\s*function", new, re.M)
    if not m:
        raise PatchError("articles-table.js : window.loadDeclasseDetails introuvable")
    new = new[:m.start()] + payload_text('_patch/js_declasse_history.js') + new[m.start():]
    # 4) appel de l'historique en fin de loadDeclasseDetails
    m = re.search(r"^[ \t]*window\.loadDeclasseDetails\s*=\s*function", new, re.M)
    m2 = re.compile(r"^([ \t]*)content\.style\.display\s*=\s*'block';[ \t]*\n", re.M).search(new, m.end())
    if not m2:
        raise PatchError("articles-table.js : fin de loadDeclasseDetails introuvable")
    call = ("%sif (typeof window.loadDeclasseHistory === 'function') window.loadDeclasseHistory(article.COD_ART);   // %s\n"
            % (m2.group(1), MARK))
    new = new[:m2.end()] + call + new[m2.end():]
    return new


# =============================================================================
# manage.py
# =============================================================================
def manage(root, args, show=True):
    cmd = [sys.executable, 'manage.py'] + args
    p = subprocess.run(cmd, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       universal_newlines=True, encoding='utf-8', errors='replace')
    out = (p.stdout or '').strip()
    if show and out:
        for line in out.splitlines()[-25:]:
            say('      ' + line)
    return p.returncode, out


def check_root(root):
    need = ['manage.py', os.path.join('petro_dashboard', 'settings.py'), os.path.join('apps', 'articles'),
            os.path.join('core', 'page_catalog.py')]
    missing = [n for n in need if not os.path.exists(os.path.join(root, n))]
    if missing:
        say('Lancez ce script depuis la racine du projet Petro_dashboard (manque : %s)' % ', '.join(missing), 'r')
        sys.exit(2)


# =============================================================================
# Rollback / extract
# =============================================================================
def do_rollback(root, which=None):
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
    for rel in man.get('modified', []):
        src = os.path.join(base, d, *rel.split('/'))
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(root, *rel.split('/')))
            say('   restauré : %s' % rel, 'g')
    for rel in man.get('created', []):
        p = os.path.join(root, *rel.split('/'))
        if os.path.isfile(p):
            os.remove(p)
            say('   supprimé : %s' % rel, 'g')
    say('')
    say('Les tables MySQL assain_* ne sont PAS supprimées. Pour les supprimer (perte des données) :', 'y')
    say('   python manage.py migrate assainissement zero      (AVANT de retirer apps.assainissement)')
    say('Redémarrez le serveur.')


def do_extract(dest):
    for rel in PAYLOAD:
        p = os.path.join(dest, *rel.split('/'))
        write_text(p, payload_text(rel))
    say('%d fichiers extraits dans %s' % (len(PAYLOAD), dest), 'g')


# =============================================================================
# main
# =============================================================================
def main():
    ap = argparse.ArgumentParser(description="Campagnes d'assainissement des stocks – installation")
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--rollback', nargs='?', const='', default=None, metavar='DATE')
    ap.add_argument('--extract', metavar='DIR')
    ap.add_argument('--no-migrate', action='store_true')
    ap.add_argument('--no-import', action='store_true')
    ap.add_argument('--no-register', action='store_true')
    ap.add_argument('--no-articles', action='store_true', help="ne modifie pas /articles/")
    ap.add_argument('--no-check', action='store_true')
    ap.add_argument('--reimport', action='store_true', help="ré-importe les fichiers Excel déjà chargés")
    ap.add_argument('--collectstatic', action='store_true')
    ap.add_argument('--import-dir', default=None, help="dossier des fichiers declasse_*.xlsx (défaut : racine du projet)")
    ap.add_argument('--excel', nargs='*', default=[], help="fichiers Excel supplémentaires à importer")
    o = ap.parse_args()

    if o.extract:
        return do_extract(o.extract)
    root = os.path.abspath(os.getcwd())
    check_root(root)
    if o.rollback is not None:
        return do_rollback(root, o.rollback or None)

    s = Session(root, o.dry_run)
    say('=' * 78)
    say(' Campagnes d\'assainissement des stocks — %s' % ('APERÇU (dry-run)' if o.dry_run else 'installation'), 'b')
    say('=' * 78)

    # 1) application ----------------------------------------------------------
    say('\n[1/6] Application « assainissement » (modèles, vues, gabarits, migration)', 'b')
    for rel in APP_FILES:
        s.put(rel, payload_text(rel))

    # 2) branchements ---------------------------------------------------------
    say('\n[2/6] Branchements (settings, urls, permissions)', 'b')
    s.patch('petro_dashboard/settings.py', patch_settings, 'INSTALLED_APPS += apps.assainissement')
    s.patch('petro_dashboard/urls.py', patch_urls, "route /assainissement/")
    s.patch('core/page_catalog.py', patch_catalog, "page « Assainissement des stocks »")

    # 3) /articles/ -----------------------------------------------------------
    say('\n[3/6] /articles/ : onglet « Détails (Déclassé) » + historique des campagnes', 'b')
    if o.no_articles:
        say('   (ignoré : --no-articles)')
    else:
        s.patch('apps/articles/templates/articles/articles.html', patch_articles_html, 'URLs + styles')
        s.patch('apps/articles/static/articles/js/articles-table.js', patch_articles_js,
                'lignes barrées + historique des campagnes')
    s.save_manifest()

    if o.dry_run:
        say('\nAperçu terminé : rien n\'a été écrit.', 'g')
        return

    # 4) vérification + migration --------------------------------------------
    say('\n[4/6] Vérification Django et migration MySQL', 'b')
    if not o.no_check:
        rc, out = manage(root, ['check'], show=False)
        if rc != 0:
            say('   ÉCHEC de « manage.py check » :', 'r')
            say(out[-2500:])
            say("\n   -> corrigez ou annulez : python apply_petro_assainissement.py --rollback", 'r')
            sys.exit(1)
        say('   manage.py check : OK', 'g')
    if not o.no_migrate:
        rc, out = manage(root, ['makemigrations', 'assainissement', '--check', '--dry-run'], show=False)
        if rc != 0:
            say('   écart modèle/migration détecté -> makemigrations assainissement', 'y')
            manage(root, ['makemigrations', 'assainissement'])
        rc, out = manage(root, ['migrate', 'assainissement', '--noinput'])
        if rc != 0:
            say('   ÉCHEC de la migration (voir ci-dessus). Base MySQL accessible ?', 'r')
            sys.exit(1)
        say('   Tables assain_campagne / assain_colis / assain_ligne / assain_import_log : OK', 'g')
    else:
        say('   (ignoré : --no-migrate) -> python manage.py migrate assainissement')

    # 5) permissions ------------------------------------------------------------
    say('\n[5/6] Permissions : page « Assainissement des stocks »', 'b')
    if o.no_register:
        say('   (ignoré : --no-register) -> python manage.py register_assainissement')
    else:
        rc, out = manage(root, ['register_assainissement'])
        if rc != 0:
            say('   Enregistrement échoué : lancez  python manage.py sync_pages  (catalogue déjà mis à jour)', 'y')

    # 6) import des fichiers Excel ------------------------------------------------
    say('\n[6/6] Import des campagnes précédentes (Excel)', 'b')
    if o.no_import or o.no_migrate:
        say('   (ignoré)')
    else:
        folder = os.path.abspath(o.import_dir or root)
        files = []
        for name in DEFAULT_EXCEL:
            hit = [p for p in glob.glob(os.path.join(folder, '*')) if os.path.basename(p).lower() == name.lower()]
            if hit:
                files.append(hit[0])
            else:
                say('   absent : %s (dans %s)' % (name, folder), 'y')
        files += [os.path.abspath(f) for f in o.excel]
        if files:
            args = ['import_declasse'] + files + ([] if o.reimport else ['--skip-existing'])
            rc, out = manage(root, args)
            if rc != 0:
                say('   Import partiel/échoué : relancez  python manage.py import_declasse <fichier.xlsx>', 'y')
        else:
            say('   aucun fichier à importer ; plus tard : python manage.py import_declasse fichier.xlsx')

    if o.collectstatic:
        say('\n[+] collectstatic', 'b')
        manage(root, ['collectstatic', '--noinput'])

    say('\n' + '=' * 78)
    say(' TERMINÉ', 'g')
    say('=' * 78)
    say(' 1) REDÉMARREZ le serveur / le service Windows.')
    say(' 2) Ouvrez  /assainissement/  (menu « Gestion des articles » -> Assainissement des stocks).')
    say(' 3) /articles/ : sélectionnez un article déclassé -> onglet « Détails (Déclassé) ».')
    if os.path.isfile(os.path.join(root, 'staticfiles', 'articles', 'js', 'articles-table.js')) and not o.collectstatic:
        say(' 4) Si /static/ est servi depuis « staticfiles » :  python manage.py collectstatic --noinput', 'y')
    say(' 5) Droits des autres utilisateurs : écran Permissions -> « Assainissement des stocks ».')
    say(' Annuler : python apply_petro_assainissement.py --rollback')
    if s.warnings:
        say('\n Avertissements :', 'y')
        for w in s.warnings:
            say('   - ' + w, 'y')


if __name__ == '__main__':
    main()
