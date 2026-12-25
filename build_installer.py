#!/usr/bin/env python3
"""Assemble apply_petro_stock_perm_upgrade.py (installer autonome) à partir des sources lisibles."""
import base64, os, sys, zlib, pprint
HERE = os.path.dirname(os.path.abspath(__file__))
GROUPS = {
 'stock': ['core/stock_ledger.py', 'core/management/commands/fill_stock_evolution.py', 'fill_stock_evolution.py',
           'apps/articles/stats_smart.py', 'apps/articles/templates/articles/_stats_smart_js.html',
           'apps/articles/sql/optimisation_indexes_stock.sql', 'schedule_fill_stock_evolution.bat'],
 'perm': ['core/permissions.py', 'core/context_processors.py', 'core/page_catalog.py', 'core/permissions_views.py',
          'core/management/commands/sync_pages.py', 'templates/core/permissions.html'],
}
payload = {}
for grp, files in GROUPS.items():
    for rel in files:
        raw = open(os.path.join(HERE, rel), 'rb').read()
        b = base64.b64encode(zlib.compress(raw, 9)).decode()
        payload[rel] = (grp, b)
lines = ['{']
for rel, (grp, b) in payload.items():
    lines.append('    %r: (%r, (' % (rel, grp))
    for i in range(0, len(b), 110):
        lines.append('        %r' % b[i:i+110])
    lines.append('    )),')
lines.append('}')
tpl = open(os.path.join(HERE, 'installer_template.py'), encoding='utf-8').read()
out = tpl.replace('__PAYLOAD__', '\n'.join(lines))
dest = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'apply_petro_stock_perm_upgrade.py')
open(dest, 'w', encoding='utf-8', newline='\n').write(out)
print('écrit', dest, len(out), 'octets,', len(payload), 'fichiers')
