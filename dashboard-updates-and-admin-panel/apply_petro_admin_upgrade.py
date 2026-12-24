#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
===============================================================================
 apply_petro_admin_upgrade.py  —  Évolutions « Administration & Utilisateurs »
===============================================================================
 Ce script applique, en UNE commande, toutes les évolutions demandées sur
 Petro_dashboard (Django) :

  1. /articles/ : la touche ENTRÉE dans les champs de filtre déclenche le
     filtrage (même action que le bouton « Filtrer »). Appliqué aussi à
     l'onglet « Statistiques » de la fiche article et à /articles/recherche/.

  2. Nouvel écran RÉSERVÉ À L'ADMINISTRATEUR : « Sessions et connexions »
     (URL : /users/sessions/) :
       - liste des utilisateurs connectés en ce moment : En ligne / Inactif /
         Hors ligne / Compte bloqué (+ dernière activité si hors ligne),
       - adresse IP, n° de session, navigateur et système, heure de connexion,
         dernière page visitée, durée, nombre de requêtes,
       - actions : DÉCONNECTER une session, déconnecter TOUTES les sessions d'un
         utilisateur, BLOQUER / DÉBLOQUER un compte, déconnecter tous les autres,
       - historique des sessions terminées (déconnexion, expulsion, expiration),
       - actualisation automatique toutes les 10 secondes.
     Le lien « Administration > Sessions et connexions » est ajouté au menu
     latéral (visible uniquement pour les comptes administrateurs : is_staff
     ou is_superuser).

  3. Interfaces « Utilisateurs » modernisées et 100 % en français :
     liste des utilisateurs (présence, rôle, dernière connexion), formulaire
     création/modification, confirmation de suppression, gestion des
     permissions (matrice avec enregistrement automatique — corrige aussi
     l'ancien écran qui enregistrait toujours des droits vides).

  4. Traduction en français des textes encore en arabe (modèles, libellés,
     messages, boîtes de dialogue, pages d'erreur, console JS...).

 Utilisation (depuis la racine du projet, là où se trouve manage.py) :

     python apply_petro_admin_upgrade.py              # applique tout
     python apply_petro_admin_upgrade.py --dry-run    # affiche sans modifier
     python apply_petro_admin_upgrade.py --no-migrate # sans makemigrations/migrate
     python apply_petro_admin_upgrade.py --rollback   # annule (dernière sauvegarde)
     python apply_petro_admin_upgrade.py --extract D  # extrait les nouveaux fichiers dans D

 Sécurité :
   * chaque fichier modifié est sauvegardé dans _upgrade_backup/<date>_admin/ ;
   * le script est idempotent (on peut le relancer sans dupliquer les changements) ;
   * une seule migration, limitée à l'application « accounts » (table des
     sessions suivies). Aucune écriture sur SQL Server.
   * Redémarrez ensuite le serveur Django (ou le service Windows NSSM).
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

MARK = "[UPGRADE-ADMIN]"
BACKUP_ROOT = "_upgrade_backup"
BACKUP_SUFFIX = "_admin"

# --------------------------------------------------------------------------- #
#  Fichiers embarqués (zlib + base64) : chemin relatif -> contenu
# --------------------------------------------------------------------------- #
PAYLOAD = {
    'accounts/activity.py': [
        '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',
        '2utPIon5D904YLSFmxXT+R/0TIrb',
    ],
    'accounts/middleware.py': [
        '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',
    ],
    'accounts/models_sessions.py': [
        'eNqtVttu4zYQfddXENkH2a2tpkUXWBgwWq8vqbG+wRegQBAItDR22FCkQlLZuIsA+zVF06d+Q/0n/ZIOdbGkbhz0oX6wYM7M4Zkz',
        'F/kNaX/VJoEMmdh3SGJ27Xf2xHlDaBDIRBj9TSRD4NrXoDWTQnvxgRByvVlcLXuDYbs3mI5nN87FxYWzStgDIyFoUvgiIONMUwOJ',
        '0qRxnzAC2uB1QkBgjs8t9I4Tpsl9ApwDGS9aBEzgNT3H2QggnO3xu0sS/M4xyeAXKvaSNAJ+fEZTmP4s2Hn507+DA4JMKDF0i8D2',
        'VspZBAJvBRJTdcrPi1gYcvhIFXgbDaoXGEzDHKblcZrdTskov83DBHaERbFUBnkZg+LpmkO4LcyZejWjFUUXdoOkfpUCHMcJONWa',
        'WA6rLItGFuxN7aPZcVB3MpwN/Mn8ar5ZY/Iul3uZGPdkGc2X/eHAWnZSBRCWlveTef9DZtpyGdxVbcOfF+NlZoPHmKmqbTnsreaz',
        'Fdqu0zP7aZQkWsQdHJ/Tgj7a6jxILoWhiOE2W/WAjFslwHZAWopEEBpGTDBtVNorX8Tm7DG4L6PYAMEc7pP/HJ4niOG5siTNE1uh',
        'cL1x0keC4mOque4jqQA78AMcGie8otxeb7P+yd+shkt/Oh8MJy2CXYdRYKCbh/d7qz6OSMlFAUd+oS9oBF0XydoynAbLbZEHUFup',
        'IXfYlMPjZiBNJ6Nw6vGSa/+WqhEDHjbc2V9/4lwVbggb0Uefg9ib2+73ly3Ui+G8ddcqgQyQxT4NQ4X+Jd4VCFAsGC96mSXH7qU/',
        '7KQirkg4T2FaWA8q7iqQVkif7nHeXqZIH9g+z6xO77KKZffDjibcdF03w8WGZ8KnFdQBwqxxiHLkftGKbhlczJgn5Mcchmrj03zS',
        'z2INQAl2/F0ByV2Pz2dQ8XTrMxHCY0WD9JKYmtsXJSjBY9SpLsN3b9++LoMCrCCipyushF9IzZAojIWBPZzEltEWr8GWsGHHPwzo',
        'ShqXGSIg+fA1YUdM1LvqleojmK+Aahy0l1KfSsN2FmzH/tWe354tfzlF5z/BrWQB6G5lb1WT2x7+t9FeDdf+bDOZnFHh3Mh//cWM',
        'r0Hh5srfSbUpF1YkBmHJ+b2UHKjIRaxsB8IErvuo1p0jyjVWI4XKXixTMLRzIiZViPMt9naxu+3aPLg3J68qWft6KNZn5b3uvujs',
        'xzxRlFdi6n8G3IwZsiW+j3vb9xsa+K7ZqShnEiXIzv1kDV66UFj4RH4k2UFlaUlFLn64eCKNzFLZj9eddzdPf3/+rek6/wBpkeuQ',
    ],
    'accounts/templatetags/__init__.py': [
        'eNoDAAAAAAE=',
    ],
    'accounts/templatetags/presence_tags.py': [
        'eNqNlFFr2zAQx9/9KY72Qc5I3KxPw9CxQssYbGVs9MkYo1hyUONIRpLTZWm+++7k2HGSPswvtk5/6e7/08nXMPswg9IIpZcptL6a',
        'faJIdA28LE2rvbvxct3U3EvPl+6msdJJXcqCRkmzBYDs+efXX/cPj7P7hx/fnvKosmYN4oXrpQG1boz10G8xnktar2o3KNRa/jVa',
        'Rp2kT57w0quN8ttex2u1kYWTzimji5Xcuik4z33rClOdrV0bIWvXi4dUz07a310siqxcKuelhbuhyOS7Wlhut/EkiqIvvSBxuLwO',
        'viMhKxhArHkTt7ilm6QR0oCrq6vdDihSKJHCjlF5kqXAjK6VluyNKVHTy1RVCEyB1dx5lAjCjCTenhAFhlWDQeftHvZ73Dfs7+22',
        'S0SPEg4rz9qkWUFlLLSgdMjt8qOmAm08SY/r6LHSt1bDbj9EtXklDoejSHCIDPrJQB6nL08gRuFRh1za2qNwp07dX7gdm2RsHwwo',
        'MoClHouy5pU8xqNjS8ziRZZ4wpWq8WjiA+yiUPoO105ObNKTGCtQstjGbEbJi76t2DvaDa9b6WJ22JUKHrnt6z9uESwUXAh07mgk',
        'tZCi4J5NsvR2Pp/nIzhcrwjNQCOFOa2nhkjh43RokhRujwgIjCUwxOL0EMuWWrdjntlsKDrPT2TYA6jMOvI5KBfgpxfmR6JpN8DT',
        'ySlDduYa58PsYDwHrJKx87QoGngMiYFrQTNjrjkZDM11WZajfhquefxeMSc9OM6PxDPnc/jcfQZTXVPm+WWmAcJBEvJGZ1emwx2i',
        '8k8pGw+P4YVW0ujyeo3/Il3Hhj+IUKUvltLHYgoI4PD7OLnehz1EQjLS/F9OQhz9A+8dyaI=',
    ],
    'apps/users/session_views.py': [
        'eNrdGttu3Mb1fb9iIEMl6ayoteMawbZr2LWURIktBZYcIFgsCGo51NLiLZzh2s5CQD+iH9DHqAH61Le+ef+kX9Jz5kLOcLmy7Nh9',
        'qF7EmTlz5twvM3uH7N3dI/MiSvKLMal5vPcVzgzukLAs2X7NaMX2GWUsKfJgmdDXzC/fEkKmL3/45sWTg8O9JwfPj45ng52dncFR',
        'zmkVh3NK3v1GnkRZkieMVyGHreQROZVIGPkDHJfn9I0YvPs3cav1NRyzXF9TEtZvSNjupHXFPH8wIMSmhO2T3r8yvKAtcFgmN22I',
        'gAo4k5HvTk+OgYowrsL1P+eLBKbCmhcZUP5zTTOac28L0j8n0aP9y2R+2aCP1teCuzmIgrw8PiQKdgsCnLKxWAjOTl6eHZ6SFCjS',
        'W0jk1DkoKkkTJgT0XsznaSFQw39gpyL7eIYepBS0kZV8m9iQrL2CL3Chh0Ne1BxxZEUeUcLCOobPRFhDXBUZiet8zosiZSTJyqLi',
        '5HUVlmwgF6NXYX5R+ICNV8m5DzJfaLALygOkJsiKiKZbwf2Izguwk6JqDkiLiyQPKvpznVQ0snYuOC812HesyF9QVgKP1AJiC1ie',
        '15yZpBTnr4DfoKiCB6MHQwKIAfmc4xfwXVkIUDXNZp5k9Jcit4+QbtSSbhGmKA++OTwbNoMfTk7PlNDC+byoc878cM6TZcLf6o3u',
        'yfGzo+PD4PTw6cnxwemQAGlBmKaB1mVQxHJSTQwH5Oa/MqwYlWoAv8oFuyD9eZLSIWE85DXi9Dp0CY2x5lRN3ktAo0LAYIADMulo',
        '2fUG3x6dnp28+Cl4dvT86AwA7o9GgwHEor1P90fuAD7yFI1o/S+w3MgByte/MjLuBB7wkxKsHk09FfGgStj6mtS5DgqfnK6IxiRh',
        'QRbmIO7KRcl4Y6GkivK6Aq+HGR8g0PSBgGQOhEYkzKN2BY2CiilXz7Ea+MABKaoGENQXg+oG4lB1YuM1LoSAyddhyqg6H4HQXl00',
        'XTWHf4+FO8vZdrLjgk1oBCQID9S4uEgZWNTdsLpg8O/u5Wv8MnDjXxKTvOCmUNRG3xBOZwPQPu61bCVE0/PdlVNcOmMieB0SJwMD',
        'hWNgZueJtIomN5H130nq2Cbi71xpR5g8GH3pDbYcqeOF64DL03FcVOdJFNHcsXcoaJTmdgENOtBKoqaZoKaUZoN5mKNRBEXuwr+i',
        'GhIOaChXsoNA/TLvGn5OwfIhrpchJMKLpCIMJtM62cvW/8go+RPkojoFRyCtZQEYF2DmrI9pQGsFD/fLSzKZKApgMO4yo/Sw82NR',
        'M0FGUS/pLzYhy4JXsFIVZaVzl98co1BbVo/OgFYkSTCXtp5/ajK41xGPkE1DzrxDhMJ0VtVoUM7nCV+n6+sqCUUFgPH0cwSiIM64',
        'G3E7AOl05kNJEaY4QhAfRBOLgbMb7e9m+7s/kd1vx7vPx7unjodqiTiBnEClPAT2qJaFocswpUTa8dUIQn8WvnGTnDfrQzKSth9B',
        'GoL1KFlC1tDLQ/LVwwcjBbGwIMDkv3yolzLwV2vpoVpAIjfMIXZW0RV5RVaLK7JwNNyiDw4hyCobj+7DDjCXBjrrg84EDFkxCc+c',
        'gb3OxJwSVVxDEs9DEG9ta8Otfcyg7bqHEd5xhEKS0tXhXefiIEogBtUgrLx4PSQZDS7p2yaAHYNeFf7zqngN7jEkBROIhxBSlglY',
        '+mSjJgB0fjuSsoQaAyBhAYsjqEE4kgVHmrSvGqk4SQTxFqDLy7YicQROvaIGnWWkrF339ZQB1UgGwEwxyh2eAakzooFPT8ms6W9k',
        'U2O3lCDslR9SCyb2UuJNyiCMogq0IUD+89e/mVBaS6AUCW5MGGBKOQDSqMkp8PBGWY7UFkzJj65YhaoMycrirgWS+TvkQmqZULGe',
        'MmWWhowHugo1Yc15S8hRSgPlsACP3u2CWZA9srHL5wUPUw3sehtoOH0j6GviyMdg0pt7sKENS2ya85sQiSPLkC+kVJuhAaISOpMQ',
        'ahSImtmA0h5jiFNPeTYY1FchVDISXTvuBQrS8JymaA8YAIxK3D88PgheHD6BBvjUw2Di2sgwmGxQd/62OVSMGs/DcGfMg8fqqG97',
        'mnZbw76xLFDxSIBeqdB1XicpNCw5VJmLguuqSIUp1PikzUkwdGUAgsy4xGDVtCtoHCoBUHkc0YWkIsIkZiAgi5JCEQseBsCQaW25',
        'yYaQ+XGSQhvsah0FQcJyiDMTTP9ef38FJ6XYTFY0xfLdFT7pDA3pen5RQVcJn66zZ3uZ56k0qZqrCZnO5AxEHopCr2VrtbqS0TbM',
        'L3EknAakfg+DRZ4mOQ7uS5hYBDhwx5blNmdJlZqaEgV5LmVsF9rYmSd5TZtJxuHsplHciA0iD7VS0kz5WNDmkfvetOV5JpnI6pTx',
        'GXkkPoU1W1LR9q2ziTBuqCpsJqwt0xZ8JliRpnEHAmuVJ+tfRQWq7rLEVw0NJcwtQjCuziUNIYJ5ZVGrVvYVirPXurabQce0/GWY',
        'gjW7TdocYtLRyQZH9v6hnW2GVmIYWvHFm47/OBqNZoaYGj7ALjh4aVin4JrT5vAZ1F9e60MixtksC2vT+m4Rt+BTZqBD0bdLUrHW',
        'aSOPfEHuSd2IO6zWL4Rx42ko30awYZq6ppc15USHS3T9hllhPlClWFaH3lC3nXePLQEOR1zB0chpVjEu9sP2mCxWRuC2cSz81rP1',
        'EGkipx0dz5A8wYQIwrX0PZHOGgyqgkD5yuIBiXVM/nCTTehmcRhEfYWhpMmwq1lLuVCS9vOVhV6Vg5Jns8xrC7zthZ1n32k5NAuT',
        'VGwWX6ows8s9u9DbUuI1RaJeanY2sGJdWoFelKMOFqtYRGaEaWtnwDrONnUpilGXNaFNRmmuSwVlDZ7WWtA2Xdu2gmKKviJKo9oo',
        'eW6JW9S7ygCMMNSxSAi/3Uq5RdFWudAOqcEV2ScrZXVXDiLT9nsDLcLgm3LKcAJvU7vK0OQthXnTZPUmV56MNAsoCooKa4npjalq',
        'ow5oE+4H1RTyQu6GS9sPrCyaWhNCvHXxOvNmqgQSlUKgQyqrM/eeoH4p4rcVqVQGEiayRPnpOkP111i0fyQiUbt4W7pHcX8nblva',
        'ORC+1jhWGMaK4qhtQjqX5kY3VmdZWGGp24lPTflkSqdrS7LaapnurOtYPjZEIbKUlBAWXVMdKGZSmDr6dzDpzHJ7THpHF5MRgVKK',
        '9zJy2AXT9/wKTBxjwFxtNrQi1qnPTisquyFLPo5yK1hRX21H8Blu0n4EW/vkeB9vXKh7optpXmLwnbLTzDRXxfig1F7/Ova7p7/g',
        'WQoubTgAT7gwNqd5YKXceGF1Nq0/gyKdU5Q9XrLZHkD298nD0ZDcUzrFYNfDDz4QyB7nsfFgJZiEpSab9fNo3cBv6fBufax4GtPn',
        '4mulPryVIZRsY1Ubqkcn6z2vNwj3hlIPcU10BbjZGk1ubCs3LgJv+RLRcxke0yqjnatwfaL1JqFuNwuoIDJ2AdybDwJmhhvq26CG',
        'N6xsi8uPJBoO63kaMR4fRZI8fzuxaZA9x6R7Q/H1yYunhwfe4D1kqDv3lop4R2HBpuzdb2TVvSu8wt8foDDX1xQE9zuMDjG2Fqd6',
        'E2V28lFiq+kJo9I7bq0u9YzzGbWVw/k9b8iuPPl/ob1VfqXN2mWeVqJ64+nTIUB9tBp5cXEB6Vqkx/8zTVoPY91GtbsCtAq8XQAW',
        'LqHDKiOs1eKEphGbTI2Wx+juPoXR/OXZydPvtdXIizvBI1AX7zzTb25b7QHwy9+7rK8xHTLzBzRwHNcGw9Srnd2P94gELefjJfLh',
        'xOuf6Kyv7XfFW3mO+uq0pF2ufk+4k78I6qT3W92tCvlhWwlwoxuuaFQXxKsQq9XWloL+u1Y/gmIxyaH7Mq5w0PuC9+Y96z7H9LyW',
        '1C/6I2H9oUFwSOibOS05SmJidocfGBcFVVZs7ATA/wKVPX5y',
    ],
    'apps/users/templates/users/sessions.html': [
        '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',
        'yj5OgA==',
    ],
    'templates/core/permissions.html': [
        'eNrNWt1u3DiWvu+nYJROVMZYcsWJu9NVrgoyibs3QKYniNODATKBoZJYVbRVkkJS/mnHwNzu/T7AXg2Q58ibzJPMd0hJRUlVzri3',
        'F7vdiE1Rh4eH5+c751C+fsD4peZZopg3ixQPl3qVeuzBzTfXD1iaRwkTj55m9EwTszSPz5gWOuWY+okrLfKMJVyxgsuVUAqPigXs',
        'zZfPWubsZaSWszySCZZiC7u6xQp7y+gkVoqmD5W+Svn0G8bCYhXEWMeu2SyXCZej4bgaBTJKRKlGj54UlzR3GahllOQXoyHbLy7Z',
        'oyF+yMUsGjwe7j55tHvww244fLozZjcV2+g80pEE4wuR6OXosWGz5GKx1NVDe5+D4QNMRfHZQuZllozuP+KPo4P5mMV5msvR/fkc',
        '40SoIo2uRiJLRcaDecrBJ0rFIguE5is1inmmuRyz0xIqm18FcY7nTDfzczwHF1aK74Y4LLEYZXnG15KXiksFwVfRZVAJ/N3T8+WY',
        '5edczlOoICp13qUPU6F0QMIXRpbbVEq6uydWRS51lOkxdpILkQWzXOt8Ndon5dTMdTSDD+gl2BnZlfiVj8Lvn0i+GjMNswYwbKbm',
        'uVyNygLeEcO5xizlGucNVBHFIluMwuEToq9U+d2T7588nbW1PX86j+bxmF0sIbxZx6GWCxkVPVnIW6AJLeIoDYzyRyuRJKmjQplf',
        'BCo6x9agzUkIfTUKDw5A4b7nCbiN5kJCc/FSpNYPG08TmeKaPYayhvj//v5+fHDgbKLzSGmsKHIlKD7A6JIn0EpejJ4OSYnSGG/f',
        'jH8NRJbA1vtDMvsK6raOuf/d0Or7cK8Ki61BVDmTCaFEnLM4jZSaeEXwmBXBKgmeeBRT7qvEuKhxsoB02fXLYMb1BeeZ68OB9VW2',
        'iIpgn61mwWPD1jK2I4yX+/UeoBh600NRP88EmwmoUPA0CSyOkJsUUsDNrkC5J6ZsC6Qc7i33my2ccxgOq1LDYGoVpak3fbHMhcIq',
        '/isrM1ZqAfePNC8lK0qhoKp4iVcp2CcyFxq7AAy+fI7hrCF7jelVnog5XEgbKFPQB7Qu+QJRJL98BgEF2QqvP5Z8BY2Eh3vN+d1h',
        'xJaSzycerFTKlPlxLvmIQvKEAtKHsbxGMzpj+BfkpTbwoTjMkEApZlat+lqMJHlqyue60ttbrnOcMSov3TNDb5ExvZWr4wRgwRYt',
        'K9ZvEI9BugieUGAGl2lD06EigK6AuiHokwCrIoAMmy0CE8Q16AxZoYkzUF/m2aJ3xoLnRcqr8/3SOlS9Ys/xvA0bz/LkijYZOtKB',
        'jDCJrbhe5snEW3DtOR77uEXa5imyoqyQlDljY6DWIiwz75m+KvjEUzyS8dJjWbTC08dmO5LDBJzMkXGRP2K+zFOoZuK95XBTSf/+',
        '+fd/eOw8Skssvb5mcDq4xc1Nf8dZCZDOvupSXi1UOVsJvSE+rbBG64d7lmlHJW2t0wSdpDXjaG2dflidkzrCI0LAgJVQKrM568FN',
        'e8c6lp6Z+BHJBJooQ5FAEVgs5pVaHtw8/DiplfQJUcezOE+4pQJ0ghBR11FcX06bJjvPQRRbYLLIuRUXrTyKpzwGKp2QwCzKkvYM',
        'iT6Z2CM8uCHO59wVsWdc5L3GtE0N402NGoghudYnlQokR2/0yPtkMi7OjVDBylvZVbm6zAB5vLdzh3iO9MhXYgY37ey+3uxwJjdx',
        'IXiu2fwGJRkxbRFwMCRdpYrX0yYBtPRnRENon8zLND0x2kn4PCpTPfL++ff/8qy0JFJPNxs1ZgXOck3iqBNrMezUUs4sShacYG6N',
        '3/AOShfe9OWXz8qs+vK52sGRtxNeUS88+KrQVz3CW/Ig8v6+N31exp0cCKgpIULYi2G7TZZQILb26WKs+9jPfNsyydM6k/zQeNgm',
        'H2h2/t3TDPsfVzzeNoD7CiJ0E8r2UG57/13D+rBn0baYCF0btm+cTg3guHVjs89XmFpnW3vfhnN8LQp7O2zIL92J2yrZjUrflI6R',
        'RmCAH0UKU23Mycx9oCzPTCE+8aoCfYgCvZO3iZuEiai+tEWlogTekWZzqlardsYu45grVcv5nIrbbrJGgRCf7Qem8DVl0jusZlEc',
        'G9ffkr7/rd2TKFuQWuzmP6MP7e9+GcRCxk2JZvaWXAu5eevbkGRr8dat3VzMo64vkFwV8GTAcVfLtit0iZldsqR+mTV9o+1Tuk6u',
        'CU425DG9IbkZ8umX/yR7H+5huIXiVQJcQHOB3voWshamWyRBW4MzluSpd134/BRmufuyP5ku6O7rjgFRaOhuXTjd/A6zsp+NN9rh',
        'UBvvsM75Rwzhglh8qBPKM4SNE+97b4OADlSx4ooa4xfLSC5MI4dAxXbJ1MiBH7RFF5mMx0zvnh5terUly1dT3OZQ2H6KAzcr9poo',
        'iRY2WADz6ksqtHVgaRpwuP6+jd41g+XB9PjLZ0JwZIis30YDGRRLI1Mfc1ZQ1xnXzsm4rvpnjFW7hUfNAdYt1fQU5NZDzctqUP9y',
        'Lziqu5Yapt6Zh5rtV+4cT1V1ybmpCjlUsRSFnn4zmKMwNoX/YIddQ5pzKPKX46O3J69eskk/eZqeZFzRvTh++yOIqG+LlZyf6PwM',
        'BQaat5rgl7evT948/+no2FC5FwVRIU6KaMGVuShw6Y+f/+VoIzndW52sFd5b+PLo9cZ1CQ6g2ytpTG3W0OVx9NdXx+9e/fwTHdsc',
        'serbqBluXf8+uKlJ3+PkRUjnODGK+UBrRTJiZt5M7bK4eoyj7KT2pE9XXGX5yENfwnfnEQLHM7TCoaVbOKm3UZYOZVkk0XaeiUNp',
        'dbGZsj6zWyWTXmoDvv9ABI2/fDsQCVyGMmIp0TfmcWmui1APHaUGcP549SohIntz2CzkKh4oZ+WxliJbDBQ1QxkKKfaM+T4bMbUT',
        'Sm6qj8He+4eHU8//sLfYXfMZxA6Ta/+hP/IfRqti7O/6hzRONQ2nNFyYoUfDj2VOD57v4eH+4x/G/s37+ANE7IppIm+wUtgyP7Ox',
        'YfWBrm192lhyqL468MBHYPpglIQmgn+mKnPC/CiFIZn5GfjsD2yQn9EhqwqIzurbesTfwVuf2WtYKlmAfvs+8SNEfFFdg07Qdi3G',
        'Rp5vB34FC/5OGKF6zpIXdJ87IK0rrt8hVSE/tqMc7CRfoUgY0Jl32f7BcLhD/Frnj2eDQiS77AweTGUYT2olVCr3TTrakCNbVbkp',
        'MWm9rTbVhdDxEgBdfUmocNrepJoitrcwsPOUPmb17Y55MctRnqJ0pZrXsPUA3joKKB4nHikaByCFVvNndvLMTBk7VAcjY9SHNNaw',
        'dpjWKI6k6ff0I6FrLgeuZ3yEaQbGJLbqhk3MzRb79Il4hjp/nV9w+SJSpPpmmcwv4Pw2zsK5WekYrHC8/N5HYjUoQuo1TubSeIs5',
        'aAjMMx1IZ5fQXL7/eT74uMPuIcCCR8bV185D1YVPZBmX//HuTwShJE+Y8myBGuiZfVpFRUekKquR/OTjDSIS7H0gKa+BewZbDKpV',
        'o7IZJdXoZlxxWnuV7JkxrOw4dVyudVVDVIQrjWaMAW25Q//omswhapRlqcxba2b2h6ZSoAAIKQL82N9lPIyJej0pzKRoT5ZmsmxP',
        'JmYS4bPm3YsdOJM9xaCjSbjmXToaChOAvLdVhfbjJt3AmkYGMIcyS5mGrmg3zjGKHdvj9VsjFBiqe4nqRM66zvSteW92wtNcZAN6',
        'PzI2/k3FrL3wqb5mdDZpB2d+8ReKPEUY5oaobLI7W4O4uU89NnVOLtGIDvz7NjDsNfj7LajyAXEDmDqK4qUTHMLE63sR0ipAcHhG',
        'VYEIK3xZh1/l8LInPBU6FnsNeihX/jlln4xfsB+Bjy+xQw0k86TC/4FfXSLD66pCDjDvvK7KFbwm3djVqBEHdjNyc4fYLVqwwkf1',
        'BG4OueiR27qlIe7yL3sLbPmykXvSI7YVTJt7pck5Rw4Y1DXkLn1JNh9B4HBv/nz8Dmuo0QDuQLPI26ZZBQThtQIWBLkUC5GByl60',
        'Yf6a+X8NqMh9R4WtP7IF7w0sWAVyiO4tc2wvHayW4Sk6E5Nit5GfrnHUqujeaVgVBTtML+n7FZn6SMpcDnz033Ch+sz03xoqCCng',
        '2Ixqz1ODOjENXOsZGD51KkuDxqdOAWlA+dSpE9nNeq/qVKf1zM3ORr99m190Q05Lt2Bqxdo60LS8JcqsS2hoV0tbWb1GcxZGCXmz',
        '+9G74xDrQGrjwU7XEGs71Btdt7eq6qXebrcKhGLCMZaxL8g7CggtYPs75nBgVVfPpo5r5eXfJxH87+cBW0gb0I8j3QJHUuxGW25X',
        'sCnDfcQANedpLo1M6d/85qO1/UqNuDX1xM7Ycc3G62CZo3MMaC8OjQJLlqQm3+0neMtroXAearo80ePKeGt5qcBxn0O6RY0QV+YE',
        '8YzMaZ1wXeaR5idMN3mBbLJrElLbO9eIuaY9M8UbChH28CFY1HUrHu7J0PRBXwuw2zPZ+7pAjk1Wq/lDXLSItT27Ik3WIt1rZNou',
        'y++SWIUjm7H3unNjLQDaEOK1L60/ELT+8oFciI679iDz8zYfSkV8tt2FZo4LwVVyxWn3JuArr5pt85RZy1Mq6hbkt1ea9xeo9/ML',
        'cse5kKuBf5fwri678Ozehz3r+vI6zb48er1u0Yd/23v27d5uOylVVeeev9NKx1h49O7I/3+Uho32nOwLJ7YpsHWccdP1jfvOpOzH',
        'AfobGteV7LVoN5u35NmEkltwL2KKbqC52XED6O207mhmZXpGpVTtlZtcBK+pyXhefVQhT1Hu3w+p0pmrvvmwaD4X8fLLZwX3oILe',
        'cbO7Ld6Ak7+xi7Zx9n/SSL+ROXyAhxEQrhJje8dsbEBKJ9hsN3u1LhqGsHOenjfH7BQ2ps67pkoP7Ex5Z36X1e/E/G6EvNlY9tzu',
        '0CQE7Pbf7BTI0MLH3+S6xM7l1k/YxuxIFHSb9W/ALe1mfLyF24YJfdK7K5e2PG0X7DMyKQyMrAZt4DXQaHzQWGcrwlF9dBfg6hKb',
        'VFtfziYuNNULNhln26XPnXryusQ0TXllZ0olzbcm8/eNVby3GnWj25sd8ujDvfojhPtppPNV419jFlqL',
    ],
    'templates/core/user_confirm_delete.html': [
        'eNp9U0tu2zAQ3ecUAwFGNqE/+QCFo7go2n276jagxFHEhhRVztCxa+RAQY/QXXKxjmTZTuq2C1Ii+d5832xGgCvGxhBkhSYc1+xd',
        'BqPHk80IXNAG7Oxd0527i8KF8h7YskO5+hiaykaPEZwGSm0bkciGBhR8eXniGOCTproIOhrhio8t/Y2tMjTinbvL3NgllE4T3WSt',
        'ugSjKocr+JaIbbVWA1KVsmHMFicArxmleAGqtQkPijwUIRqMapoB8drhTeb1Sj1Yw/X86nzarq5he5hNp6PrHTpqYxPNZ5fy3js4',
        'dqGKYNbAUrMhEGjV1YB9izaWWqfXkkiPNrq5E7Qv1Hm2yO0OVVgorMKVHL1mKZ7iaAXqUFATK0tM7s3XFzue2LnIFv/qQD6pL/ak',
        '9hVnli2+huTwh1qGRLCM2vqu/D3X9oZOE1tnSTOmmE/aYzMVqSuoHqQSzmSL55+w2UAijONua7RHeHyE51/w/q/svhg+MUq3vHZO',
        'kkBmBF122QMSg3l5qmxj2S4R5iBSK4NvGc+AkKDF6G2fJAFK4MKpLXGI9ntCMNiBtq8STTik9vJE49cBVSF68Mh1MCK3QJztG/c/',
        '3cGdbtU5eFaX+64DiJxLitUth3vsh2X3kBeJWULkdSsapFR4e3BUcAOyBmkcq4KjjM9WBvA52bNDl/LJ1u4hglxDHbG6ySSUFB2c',
        'liHivOvIrTSTTyWoI78hsbMNKkLJ0ei4zhYfmkbUIfb1vlCTrlLDMOzEOPwMnz+G+zdEoGz4',
    ],
    'templates/core/user_form.html': [
        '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',
        'XMoa2TLqk42G012g8ZOwsPYTyV9kREZ9',
    ],
    'templates/core/users.html': [
        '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',
    ],
}

# Fichiers du payload qui REMPLACENT des fichiers existants (sauvegardés avant)
# Les autres sont créés s'ils n'existent pas.

# --------------------------------------------------------------------------- #
#  Dictionnaire de traduction arabe -> français (mots / phrases entiers)
#  (apostrophes typographiques ’ pour ne jamais casser une chaîne JS/Python)
# --------------------------------------------------------------------------- #
TRANSLATIONS = {
    # --- pages d'erreur / divers
    'ليس لديك صلاحية للوصول إلى هذه الصفحة': 'Vous n’avez pas l’autorisation d’accéder à cette page',
    'ليس لديك صلاحية': 'Accès refusé',
    'يرجى الاتصال بمدير النظام إن كنت تعتقد أن هذا خطأ': 'Veuillez contacter l’administrateur si vous pensez qu’il s’agit d’une erreur',
    'العودة إلى لوحة التحكم': 'Retour au tableau de bord',
    'حدث خطأ': 'Une erreur est survenue',
    'عذرًا، حدث خطأ غير متوقع أثناء تحميل الصفحة': 'Désolé, une erreur inattendue s’est produite lors du chargement de la page',
    'الصفحة غير موجودة': 'Page introuvable',
    'الصفحة التي تبحث عنها غير متاحة': 'La page que vous recherchez n’est pas disponible',
    'هذا هو المحتوى الفعلي للصفحة': 'Voici le contenu de la page',
    'عرض التقارير هنا': 'Affichage des rapports ici',
    'مرحبًا بك في لوحة التحكم': 'Bienvenue dans le tableau de bord',
    'محتوى الصفحة قيد التطوير': 'Contenu de la page en cours de développement',
    'أدخل كود السائل من قاعدة SQL Server (مثل: GASOIL، DIESEL)': 'Saisissez le code du fluide de la base SQL Server (ex. : GASOIL, DIESEL)',
    'لا توجد بيانات صالحة للرسم البياني': 'Aucune donnée valide pour le graphique',
    'chargيل الديناميكي': 'chargement dynamique',
    'الحقول غير موجودة': 'Champs introuvables',
    '\u064eAction': 'Action',
    'العربية': 'Arabe',
    # --- feature_picker.js
    'فتح نافذة اختيار الخاصية': 'Ouverture de la fenêtre de choix de la caractéristique',
    'زر أو قائمة الخواص غير موجودة في الصفحة': 'Bouton ou liste des caractéristiques introuvable dans la page',
    # --- base.html (messages console)
    'العناصر': 'Éléments',
    'عناصر الشريط غير موجودة': 'éléments du panneau introuvables',
    'تبديل الشريط - الحالة الحالية': 'Basculement du panneau - état actuel',
    'ظاهر': 'visible',
    'مخفي': 'masqué',
    'تم إخفاء الشريط': 'Panneau masqué',
    'تم إظهار الشريط': 'Panneau affiché',
    'تم الضغط على زر التبديل': 'Clic sur le bouton de bascule',
    'تم إغلاق الشريط عبر زر': 'Panneau fermé via le bouton',
    # --- lookup_pages.html
    'اختيار الصفحة': 'Choisir une page',
    'إغلاق': 'Fermer',
    'ابحث عن صفحة (الاسم، الرابط...)': 'Rechercher une page (nom, lien…)',
    'الاسم (FR)': 'Nom (FR)',
    'الاسم (AR)': 'Nom (AR)',
    'اسم الرابط': 'Nom du lien',
    'الإجراءات': 'Actions',
    'إلغاء': 'Annuler',
    'إعادة تهيئة': 'Réinitialiser',
    'موافق': 'Valider',
    'لا توجد نتائج': 'Aucun résultat',
    'اختيار': 'Choisir',
    'خطأ في جلب البيانات': 'Erreur de chargement des données',
    'تم اختيار الصفحة': 'Page sélectionnée',
    'يرجى اختيار صفحة من القائمة': 'Veuillez choisir une page dans la liste',
    # --- accounts / urls
    'معلومات إضافية': 'Informations complémentaires',
    'إدارة المستخدمين': 'Gestion des utilisateurs',
    'الهاتف': 'Téléphone',
    'العنوان': 'Adresse',
    'مستخدم': 'Utilisateur',
    'المستخدمون': 'Utilisateurs',
    'إدارة منصة شركة البترول الوطنية': 'Administration de la plateforme Pétro Dashboard - SITEP',
    'منصة البترول': 'Plateforme Pétro',
    'مرحباً بك في النظام': 'Bienvenue dans le système',
    # --- core/models.py
    'الاسم': 'Nom',
    'البريد الإلكتروني': 'E-mail',
    'اللوجو': 'Logo',
    'معلومات الشركة': 'Informations de la société',
    'الترتيب': 'Ordre',
    'مفعّل': 'Actif',
    'صفحة': 'Page',
    'الصفحات': 'Pages',
    'المستخدم': 'Utilisateur',
    'الصفحة': 'Page',
    'العرض': 'Consultation',
    'الإضافة': 'Ajout',
    'التعديل': 'Modification',
    'الحذف': 'Suppression',
    'مصفوفة الصلاحيات': 'Matrice des permissions',
    'مصفوفات الصلاحيات': 'Matrices des permissions',
    'مثال': 'Exemple',
    'كود السائل (مثل: GASOIL, DIESEL) كما هو في قاعدة بيانات SQL Server': 'Code du fluide (ex. : GASOIL, DIESEL) tel qu’il figure dans la base SQL Server',
    'لا يوجد سجل للكود': 'Aucun enregistrement pour le code',
    'في جدول': 'dans la table',
    'خطأ في الاتصال بقاعدة': 'Erreur de connexion à la base',
    'أو استعلام': 'ou de requête',
    'ارتفاع السائل في الخزان (بالسنتيمتر)': 'Hauteur du fluide dans le réservoir (en centimètres)',
    'الحجم المقابل للارتفاع (باللترات)': 'Volume correspondant à la hauteur (en litres)',
    'خطأ في حساب الاستهلاك لـ': 'Erreur de calcul de la consommation pour',
    'عدد المرات التي ظهر فيها المقالان معًا': 'Nombre de fois où les deux articles apparaissent ensemble',
    'نسبة الدعم (support_count / total_movements_ref * 100)': 'Taux de support (support_count / total_movements_ref * 100)',
    'الثقة (support_count / total_movements_related * 100)': 'Confiance (support_count / total_movements_related * 100)',
    'نسبة الرفع (>1 = ارتباط إيجابي)': 'Lift (>1 = corrélation positive)',
    'متوسط الفاصل الزمني بالساعات بين الحركتين': 'Intervalle moyen en heures entre les deux mouvements',
    'المقال المرتبط قبل المرجعي': 'Article lié avant l’article de référence',
    'المقال المرتبط بعد المرجعي': 'Article lié après l’article de référence',
    'متزامن (نفس الطلبية)': 'Simultané (même commande)',
    'مختلط': 'Mixte',
    'تاريخ بداية فترة التحليل': 'Date de début de la période d’analyse',
    'تاريخ نهاية فترة التحليل': 'Date de fin de la période d’analyse',
    'آخر تاريخ حركة تم تحليلها': 'Date du dernier mouvement analysé',
    'عالية (≥70%)': 'Élevée (≥70%)',
    'متوسطة (40-70%)': 'Moyenne (40-70%)',
    'ضعيفة (<40%)': 'Faible (<40%)',
    'تم التحقق من الارتباط يدويًا': 'Corrélation vérifiée manuellement',
    'في الانتظار': 'En attente',
    'قيد المعالجة': 'En cours de traitement',
    'مكتمل': 'Terminé',
    'فشل': 'Échec',
    'جزئي': 'Partiel',
    'من تاريخ': 'Date de début',
    'إلى تاريخ': 'Date de fin',
    'آخر تاريخ حركة تم معالجته في التحليل السابق': 'Date du dernier mouvement traité lors de l’analyse précédente',
}

# Pour le menu latéral (base.html) : bloc ajouté après « Utilisateurs »
SIDEBAR_BLOCK = '''
                {% if request.user.is_staff or request.user.is_superuser %}
                <!-- Administration ''' + MARK + ''' -->
                <a class="nav-link dropdown-toggle" data-bs-toggle="collapse" href="#adminSubMenu" role="button" aria-expanded="false">
                    <i class="bi bi-shield-check"></i> <span>Administration</span>
                </a>
                <div class="collapse" id="adminSubMenu">
                    <nav class="nav flex-column">
                        <a class="nav-link" href="{% url 'users:sessions' %}"><i class="bi bi-activity"></i> Sessions et connexions</a>
                    </nav>
                </div>
                {% endif %}'''

URL_BLOCK = '''
    # ''' + MARK + ''' Administration : sessions et connexions (réservé aux administrateurs)
    path('sessions/', session_views.sessions_page, name='sessions'),
    path('api/sessions/', session_views.api_sessions, name='api_sessions'),
    path('api/sessions/<int:pk>/kick/', session_views.api_kick_session, name='api_kick_session'),
    path('api/sessions/user/<int:user_id>/kick/', session_views.api_kick_user, name='api_kick_user'),
    path('api/sessions/user/<int:user_id>/block/', session_views.api_toggle_block, name='api_toggle_block'),
    path('api/sessions/kick-others/', session_views.api_kick_others, name='api_kick_others'),
'''

SETTINGS_BLOCK = '''

# =============================================================================
# ''' + MARK + ''' Suivi des sessions utilisateurs (écran Administration)
# =============================================================================
USER_ONLINE_SECONDS = 300            # actif depuis moins de 5 min  => « En ligne »
USER_TRACKING_TRUST_PROXY = False    # True si le serveur est derrière un proxy (X-Forwarded-For)
'''

ENTER_SNIPPET = '''
<script>
/* ''' + MARK + ''' enter-filter : la touche Entrée lance le filtrage (comme le bouton « Filtrer ») */
(function () {
  if (window.__petroEnterFilter) return;
  window.__petroEnterFilter = true;
  var SKIP_TYPES = ['button', 'submit', 'reset', 'checkbox', 'radio', 'file', 'range', 'color'];
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Enter' || e.shiftKey || e.ctrlKey || e.altKey || e.metaKey || e.isComposing) return;
    var t = e.target;
    if (!t || !t.tagName || !t.closest) return;
    var tag = t.tagName;
    if (tag === 'TEXTAREA' || tag === 'BUTTON' || tag === 'A') return;
    if (tag === 'INPUT' && SKIP_TYPES.indexOf((t.type || '').toLowerCase()) !== -1) return;
    var btn = null;
__ENTER_RULES__
    if (btn && !btn.disabled) { e.preventDefault(); btn.click(); }
  }, true);
})();
</script>
'''

ENTER_RULES_ARTICLES = '''    if (t.closest('#advancedFiltersForm')) { btn = document.getElementById('applyFiltersBtn'); }
    else if (/^stats(NatStock|ValArt|ClasseCout|CentreCout|DateMin|DateMax)$/.test(t.id || '')) {
      var row = t.closest('.row');
      btn = row ? row.querySelector('button[onclick^="loadStats"]') : null;
    }'''
ENTER_RULES_RECHERCHE = '''    if (t.closest('#searchForm')) { btn = document.getElementById('searchButton'); }'''


# --------------------------------------------------------------------------- #
#  Utilitaires
# --------------------------------------------------------------------------- #
ROOT = os.getcwd()
DRY = False
LOG = []
STATE = {'backup_dir': None, 'created': [], 'modified': [], 'migrations_created': [],
         'prev_migration': None}


def say(msg=''):
    print(msg)


def decode_payload(rel):
    return zlib.decompress(base64.b64decode(''.join(PAYLOAD[rel]))).decode('utf-8')


def path_of(rel):
    return os.path.join(ROOT, *rel.split('/'))


def read(rel):
    with open(path_of(rel), encoding='utf-8', newline='') as f:
        return f.read()


def backup(rel):
    """Sauvegarde le fichier (une seule fois par exécution)."""
    if DRY or rel in STATE['modified']:
        return
    src = path_of(rel)
    if os.path.exists(src):
        dst = os.path.join(STATE['backup_dir'], *rel.split('/'))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    STATE['modified'].append(rel)


def write(rel, content, label):
    dst = path_of(rel)
    existed = os.path.exists(dst)
    if existed and read(rel) == content:
        say(f'   = {rel}  (déjà à jour)')
        return False
    say(f'   {"~" if existed else "+"} {rel}  ({label})')
    if DRY:
        return True
    if existed:
        backup(rel)
    else:
        STATE['created'].append(rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, 'w', encoding='utf-8', newline='') as f:
        f.write(content)
    return True


def nl(text, like):
    """Adapte les fins de ligne de `text` à celles de `like`."""
    return text.replace('\r\n', '\n').replace('\n', '\r\n') if '\r\n' in like else text.replace('\r\n', '\n')


# --------------------------------------------------------------------------- #
#  1) Fichiers nouveaux / remplacés
# --------------------------------------------------------------------------- #
def step_payload():
    say('\n[1/6] Nouveaux fichiers et écrans refaits (utilisateurs, permissions, sessions)')
    for rel in PAYLOAD:
        content = decode_payload(rel)
        write(rel, content, 'remplacé' if os.path.exists(path_of(rel)) else 'nouveau')


# --------------------------------------------------------------------------- #
#  2) Patches ciblés
# --------------------------------------------------------------------------- #
def patch(rel, fn, label):
    p = path_of(rel)
    if not os.path.exists(p):
        say(f'   ! {rel} introuvable — ignoré')
        return
    old = read(rel)
    new = fn(old)
    if new is None:
        say(f'   ! {rel}  : point d’ancrage introuvable, modification NON appliquée ({label})')
    elif new == old:
        say(f'   = {rel}  (déjà à jour : {label})')
    else:
        write(rel, new, label)


def p_settings(txt):
    if MARK in txt:
        return txt
    anchor = re.search(r"^(?P<i>[ \t]*)['\"]django\.contrib\.messages\.middleware\.MessageMiddleware['\"],?[^\n]*\n", txt, re.M)
    if not anchor:
        return None
    eol = '\r\n' if '\r\n' in txt else '\n'
    ins = f"{anchor.group('i')}'accounts.middleware.UserActivityMiddleware',  # {MARK}{eol}"
    txt = txt[:anchor.end()] + ins + txt[anchor.end():]
    if 'SESSION_ENGINE' in txt and 'db' not in re.search(r"SESSION_ENGINE\s*=\s*['\"]([^'\"]+)", txt).group(1):
        say('   ! SESSION_ENGINE n’est pas « db » : l’expulsion d’un utilisateur supprime la session Django, '
            'vérifiez que votre moteur de session le permet.')
    return txt.rstrip('\r\n') + nl(SETTINGS_BLOCK, txt)


def p_accounts_models(txt):
    if 'models_sessions' in txt:
        return txt
    eol = '\r\n' if '\r\n' in txt else '\n'
    return txt.rstrip() + eol + eol + f'# {MARK} suivi des sessions{eol}from .models_sessions import UserSession  # noqa: E402,F401{eol}'


def p_users_urls(txt):
    if MARK in txt:
        return txt
    if 'session_views' not in txt:
        m = re.search(r'^from \. import views[^\n]*\n', txt, re.M)
        if not m:
            return None
        eol = '\r\n' if '\r\n' in txt else '\n'
        txt = txt[:m.end()] + 'from . import session_views  # ' + MARK + eol + txt[m.end():]
    m = re.search(r'urlpatterns\s*=\s*\[[^\n]*\n', txt)
    if not m:
        return None
    return txt[:m.end()] + nl(URL_BLOCK, txt) + txt[m.end():]


def p_base_sidebar(txt):
    if MARK in txt and 'adminSubMenu' in txt:
        return txt
    m = re.search(r'<div class="collapse" id="usersSubMenu">.*?</nav>\s*</div>', txt, re.S)
    if not m:
        return None
    return txt[:m.end()] + nl(SIDEBAR_BLOCK, txt) + txt[m.end():]


def enter_patcher(rules):
    def fn(txt):
        if 'enter-filter' in txt:
            return txt
        idx = txt.rfind('{% endblock %}')
        if idx == -1:
            return None
        snippet = nl(ENTER_SNIPPET.replace('__ENTER_RULES__', rules), txt)
        return txt[:idx] + snippet.lstrip('\r\n') + '\n' + txt[idx:]
    return fn


def step_patches():
    say('\n[2/6] Modifications ciblées (middleware, routes, menu latéral, touche Entrée)')
    patch('petro_dashboard/settings.py', p_settings, 'middleware de suivi des sessions')
    patch('accounts/models.py', p_accounts_models, 'import du modèle UserSession')
    patch('apps/users/urls.py', p_users_urls, 'routes /users/sessions/')
    patch('templates/base.html', p_base_sidebar, 'menu latéral : Administration')
    patch('apps/articles/templates/articles/articles.html', enter_patcher(ENTER_RULES_ARTICLES),
          'touche Entrée = Filtrer')
    patch('apps/articles/templates/articles/recherche.html', enter_patcher(ENTER_RULES_RECHERCHE),
          'touche Entrée = Rechercher')


# --------------------------------------------------------------------------- #
#  3) Traduction arabe -> français
# --------------------------------------------------------------------------- #
AR = re.compile(r'[\u0600-\u06FF]')
_KEYS = sorted(TRANSLATIONS, key=len, reverse=True)
_DICT_RE = re.compile(r'(?<![\u0600-\u06FF])(?:' + '|'.join(re.escape(k) for k in _KEYS) + r')(?![\u0600-\u06FF])')
_COMMENT_RE = re.compile(
    r'(<!--.*?-->|\{#.*?#\}|\{% comment %\}.*?\{% endcomment %\}|/\*.*?\*/|(?m:^[ \t]*//[^\n]*$))', re.S)
_LANG_AR_RE = re.compile(r"\{%\s*if LANGUAGE_CODE == 'ar'\s*%\}((?:(?!\{%\s*if ).)*?)\{%\s*else\s*%\}(.*?)\{%\s*endif\s*%\}", re.S)


def _tr(s):
    return _DICT_RE.sub(lambda m: TRANSLATIONS[m.group(0)], s)


def _tr_code_part(line, marker_re):
    """Traduit la partie code d'une ligne, laisse le commentaire de fin de ligne intact."""
    m = marker_re(line)
    if m is None:
        return _tr(line)
    return _tr(line[:m]) + line[m:]


def _js_comment_start(line):
    """Position d'un commentaire « // ... » de fin de ligne (hors chaîne), sinon None."""
    q = None
    i = 0
    while i < len(line):
        c = line[i]
        if q:
            if c == '\\':
                i += 2
                continue
            if c == q:
                q = None
        elif c in '\'"`':
            q = c
        elif c == '/' and line[i:i + 2] == '//' and (i == 0 or line[i - 1].isspace()):
            return i
        i += 1
    return None


def _py_comment_start(line):
    """Position d'un commentaire « # ... » de fin de ligne (hors chaîne), sinon None."""
    q = None
    i = 0
    while i < len(line):
        c = line[i]
        if q:
            if c == '\\':
                i += 2
                continue
            if c == q:
                q = None
        elif c in '\'"':
            q = c
        elif c == '#':
            return i
        i += 1
    return None


def translate_web(text):
    # {% if LANGUAGE_CODE == 'ar' %}arabe{% else %}français{% endif %}  ->  français
    text = _LANG_AR_RE.sub(lambda m: m.group(2) if AR.search(m.group(1)) else m.group(0), text)
    parts = _COMMENT_RE.split(text)
    for i in range(0, len(parts), 2):          # indices pairs = hors commentaires
        if AR.search(parts[i]):
            parts[i] = ''.join(_tr_code_part(l, _js_comment_start) if AR.search(l) else l
                               for l in parts[i].splitlines(keepends=True))
    return ''.join(parts)


def _docstring_lines(text):
    """Numéros de lignes (1-based) occupées par des docstrings / chaînes isolées."""
    import ast
    skip = set()
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return skip
    for n in ast.walk(tree):
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str):
            skip.update(range(n.lineno, (getattr(n, 'end_lineno', None) or n.lineno) + 1))
    return skip


def translate_py(text):
    skip = _docstring_lines(text)
    out = []
    for no, line in enumerate(text.splitlines(keepends=True), 1):
        if AR.search(line) and no not in skip and not line.lstrip().startswith('#'):
            line = _tr_code_part(line, _py_comment_start)
        out.append(line)
    return ''.join(out)


WEB_SKIP = ('vendor', 'oldarticles', 'user_create_view.html', '_backup', '_upgrade_backup', 'petro_upgrade', 'staticfiles', 'node_modules', '.git')
WEB_ROOTS = ['templates', 'apps', 'static']
PY_FILES = ['accounts/admin.py', 'accounts/apps.py', 'accounts/models.py', 'core/models.py', 'petro_dashboard/urls.py']


def iter_web_files():
    for root in WEB_ROOTS:
        base = path_of(root)
        for dp, dn, fn in os.walk(base):
            dn[:] = [d for d in dn if d not in WEB_SKIP]
            for f in fn:
                if f.endswith(('.html', '.js')) and not any(s in f for s in WEB_SKIP):
                    yield os.path.relpath(os.path.join(dp, f), ROOT).replace(os.sep, '/')


def leftover(rel, web):
    try:
        t = read(rel)
    except Exception:
        return []
    if web:
        t = _COMMENT_RE.sub('', _LANG_AR_RE.sub(lambda m: m.group(2), t))
        res = []
        for l in t.splitlines():
            m = _js_comment_start(l) if AR.search(l) else None
            code = l if m is None else l[:m]
            if AR.search(code):
                res.append(l.strip()[:110])
        return res
    import ast
    try:
        tree = ast.parse(t)
    except SyntaxError:
        return []
    docs = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)) and n.body \
                and isinstance(n.body[0], ast.Expr) and isinstance(getattr(n.body[0], 'value', None), ast.Constant):
            docs.add(id(n.body[0].value))
    return [f'ligne {n.lineno}: {n.value.strip()[:90]!r}' for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and AR.search(n.value) and id(n) not in docs]


def step_translate():
    say('\n[3/6] Traduction des textes arabes en français')
    changed = 0
    web = list(iter_web_files())
    for rel in web:
        old = read(rel)
        if not AR.search(old):
            continue
        new = translate_web(old)
        if new != old:
            write(rel, new, 'traduit'); changed += 1
    for rel in PY_FILES:
        if not os.path.exists(path_of(rel)):
            continue
        old = read(rel)
        if AR.search(old):
            new = translate_py(old)
            if new != old:
                write(rel, new, 'traduit'); changed += 1
    say(f'   -> {changed} fichier(s) traduit(s)')
    rest = []
    for rel in web:
        rest += [(rel, l) for l in leftover(rel, True)]
    for rel in PY_FILES:
        if os.path.exists(path_of(rel)):
            rest += [(rel, l) for l in leftover(rel, False)]
    if rest and not DRY:
        say(f'   ! {len(rest)} ligne(s) contiennent encore de l’arabe (hors commentaires) :')
        for rel, l in rest[:25]:
            say(f'       {rel}: {l}')
    elif not rest:
        say('   ✓ plus aucun texte arabe visible dans les écrans')


# --------------------------------------------------------------------------- #
#  4) Migration (application accounts uniquement) + vérification
# --------------------------------------------------------------------------- #
def manage(*args):
    cmd = [sys.executable, 'manage.py'] + list(args)
    say('   $ ' + ' '.join(cmd))
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
    out = ((r.stdout or '') + (r.stderr or '')).strip().splitlines()
    if r.returncode == 0:
        keep = re.compile(r'Migrations for|^\s*[+~-]?\s*(accounts[./]|0\d{3}_)|Applying|Operations to perform|Running migrations|No changes|OK$|issues?\b|^\s*[-+]\s+(Create|Alter)')
        shown = [l for l in out if keep.search(l) and 'W042' not in l and 'DEBUG' not in l]
        for l in shown[-10:]:
            say('     ' + l.strip())
    else:
        for l in out[-25:]:
            say('     ' + l)
    return r.returncode == 0


def accounts_migrations():
    return set(os.path.basename(p) for p in glob.glob(path_of('accounts/migrations/0*.py')))


def step_migrate(no_migrate):
    say('\n[4/6] Base de données : table de suivi des sessions (application « accounts »)')
    if DRY:
        say('   (simulation) makemigrations accounts + migrate accounts'); return
    if no_migrate:
        say('   --no-migrate : à faire manuellement :\n'
            '       python manage.py makemigrations accounts -n user_session_tracking\n'
            '       python manage.py migrate accounts')
        return
    before = accounts_migrations()
    STATE['prev_migration'] = sorted(before)[-1][:-3] if before else None
    if not manage('makemigrations', 'accounts', '-n', 'user_session_tracking'):
        say('   ! makemigrations a échoué — exécutez-le manuellement (voir message ci-dessus).'); return
    for f in sorted(accounts_migrations() - before):
        STATE['migrations_created'].append('accounts/migrations/' + f)
        say(f'   + accounts/migrations/{f}')
    if not manage('migrate', 'accounts'):
        say('   ! migrate a échoué — exécutez : python manage.py migrate accounts')


def step_check():
    say('\n[5/6] Vérification Django (manage.py check)')
    if DRY:
        say('   (simulation)'); return
    if manage('check'):
        say('   ✓ aucun problème détecté')
    else:
        say('   ! manage.py check signale des problèmes — consultez les messages ci-dessus.')


# --------------------------------------------------------------------------- #
#  Sauvegarde / rollback
# --------------------------------------------------------------------------- #
def save_manifest():
    if DRY:
        return
    if not (STATE['created'] or STATE['modified'] or STATE['migrations_created']):
        shutil.rmtree(STATE['backup_dir'], ignore_errors=True)
        STATE['backup_dir'] = None
        return
    with open(os.path.join(STATE['backup_dir'], 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump({'created': STATE['created'] + STATE['migrations_created'],
                   'modified': STATE['modified'], 'prev_migration': STATE['prev_migration']},
                  f, indent=2, ensure_ascii=False)


def _prune_empty_dirs(d):
    """Supprime les dossiers devenus vides (en ignorant __pycache__)."""
    while d.startswith(ROOT) and d != ROOT:
        cache = os.path.join(d, '__pycache__')
        if os.path.isdir(cache):
            shutil.rmtree(cache, ignore_errors=True)
        try:
            os.rmdir(d)
        except OSError:
            break
        d = os.path.dirname(d)


def rollback():
    dirs = sorted(d for d in glob.glob(os.path.join(ROOT, BACKUP_ROOT, '*' + BACKUP_SUFFIX)) if os.path.isdir(d))
    if not dirs:
        say('Aucune sauvegarde trouvée.'); return 1
    d = dirs[-1]
    mf = os.path.join(d, 'manifest.json')
    if not os.path.exists(mf):
        say('manifest.json manquant dans ' + d); return 1
    man = json.load(open(mf, encoding='utf-8'))
    say(f'Rollback depuis {os.path.relpath(d, ROOT)}')
    if any(c.startswith('accounts/migrations/') for c in man['created']) and man.get('prev_migration'):
        say('   Annulation de la migration en base :')
        manage('migrate', 'accounts', man['prev_migration'])
    for rel in man['created']:
        p = path_of(rel)
        if os.path.exists(p):
            os.remove(p); say('   - ' + rel)
        _prune_empty_dirs(os.path.dirname(p))
    for rel in man['modified']:
        src = os.path.join(d, *rel.split('/'))
        if os.path.exists(src):
            shutil.copy2(src, path_of(rel)); say('   < ' + rel)
    say('Rollback terminé. Redémarrez le serveur.')
    return 0


def extract(dest):
    for rel in PAYLOAD:
        out = os.path.join(dest, *rel.split('/'))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, 'w', encoding='utf-8', newline='') as f:
            f.write(decode_payload(rel))
    say(f'{len(PAYLOAD)} fichiers extraits dans {dest}')


def main():
    global DRY, ROOT
    ap = argparse.ArgumentParser(description='Évolutions Administration & Utilisateurs pour Petro_dashboard')
    ap.add_argument('--dry-run', action='store_true', help='affiche ce qui serait fait, sans rien modifier')
    ap.add_argument('--rollback', action='store_true', help='annule la dernière application du script')
    ap.add_argument('--extract', metavar='DIR', help='extrait les fichiers embarqués dans DIR')
    ap.add_argument('--no-migrate', action='store_true', help='ne lance pas makemigrations/migrate')
    ap.add_argument('--project', metavar='DIR', help='racine du projet (défaut : dossier courant)')
    a = ap.parse_args()
    for stream in (sys.stdout, sys.stderr):          # consoles Windows (cp1252)
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass
    if a.project:
        ROOT = os.path.abspath(a.project)
    if a.extract:
        extract(a.extract); return 0
    if not os.path.exists(path_of('manage.py')):
        say('Erreur : manage.py introuvable. Lancez le script depuis la racine du projet (ou utilisez --project).')
        return 2
    if a.rollback:
        return rollback()
    DRY = a.dry_run
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    STATE['backup_dir'] = os.path.join(ROOT, BACKUP_ROOT, stamp + BACKUP_SUFFIX)
    say('=' * 72)
    say(' Petro_dashboard — Évolutions Administration & Utilisateurs' + ('  [SIMULATION]' if DRY else ''))
    say('=' * 72)
    if not DRY:
        os.makedirs(STATE['backup_dir'], exist_ok=True)
    step_payload()
    step_patches()
    step_translate()
    step_migrate(a.no_migrate)
    step_check()
    save_manifest()
    say('\n[6/6] Terminé.')
    if not DRY and STATE['backup_dir'] is None:
        say('   Aucune modification : le projet est déjà à jour.')
    if not DRY and STATE['backup_dir']:
        say(f'   Sauvegarde : {os.path.relpath(STATE["backup_dir"], ROOT)}   (annuler : python {os.path.basename(__file__)} --rollback)')
        say('\n   Redémarrez maintenant le serveur (python manage.py runserver, ou le service Windows NSSM).')
        say('   Écran administrateur : /users/sessions/   (menu : Administration > Sessions et connexions)')
        say('   Remarque : les libellés des modèles de « core » ont été traduits ; pour que Django les enregistre,')
        say('   vous pouvez (facultatif) exécuter : python manage.py makemigrations core && python manage.py migrate core')
    return 0


if __name__ == '__main__':
    sys.exit(main())
