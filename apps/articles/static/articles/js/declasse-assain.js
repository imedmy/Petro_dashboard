/* =====================================================================================
   [ASSAIN-V2]  /articles/  -  onglet « Détails (Déclassé) »
   Un article = CODE ARTICLE + NATURE DU STOCK (NAT_STOCK) + POURCENTAGE (VAL_ART).
     * une ligne est « déclassée » si sa classe de coût est 029x  OU  si SA CLÉ (code+nature+%)
       figure dans une campagne d'assainissement avec la décision « Déclassé » ;
     * l'onglet affiche les données des campagnes (campagne, liste, résultat, emballage -> regroupement -> lieu)
       pour CETTE clé, puis (repliées) les autres lignes du même code article.
   Ce fichier est chargé APRÈS articles-table.js et remplace ses fonctions window.isArticleDeclasse /
   window.loadDeclasseHistory.
   ===================================================================================== */
(function () {
    'use strict';

    function cfg() { return window.PETRO_ASSAIN || {}; }
    function S(v) { return String(v == null ? '' : v).trim(); }
    function esc(v) {
        return S(v).replace(/[&<>"']/g, function (c) {
            return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
        });
    }
    function nf(n, d) {
        return Number(n || 0).toLocaleString('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d });
    }
    function fdate(iso) {
        if (!iso) return '—';
        var p = String(iso).slice(0, 10).split('-');
        return p.length === 3 ? p[2] + '/' + p[1] + '/' + p[0] : iso;
    }
    function keyOf(row) {
        return S(row.COD_ART).toUpperCase() + '|' + S(row.NAT_STOCK) + '|' + S(row.VAL_ART);
    }
    var VAL_PCT = { '1': '100 %', '2': '75 %', '3': '25 %', '4': '0 %' };

    window.PETRO_DECLASSE_KEYS = window.PETRO_DECLASSE_KEYS || {};
    window.petroDeclasseKey = keyOf;

    // ---- définition d'« article déclassé » (au niveau de la clé) ---------------------------------
    window.isArticleDeclasse = function (row) {
        if (!row) return false;
        if (S(row.CLASS_COUT).indexOf('029') === 0) return true;
        return !!window.PETRO_DECLASSE_KEYS[keyOf(row)];
    };

    function remark() {
        var dt = window.articlesApp && window.articlesApp.dataTable;
        if (!dt || !window.jQuery) return;
        dt.rows().every(function () {
            var node = this.node();
            if (node) window.jQuery(node).toggleClass('declasse-row', window.isArticleDeclasse(this.data()));
        });
    }

    (function loadKeys() {
        var c = cfg();
        if (!c.codesUrl || !window.fetch) return;
        fetch(c.codesUrl, { credentials: 'same-origin' })
            .then(function (r) { return r.ok ? r.json() : null; })
            .then(function (j) {
                if (!j) return;
                window.PETRO_DECLASSE_KEYS = j.keys || {};
                remark();
            })
            .catch(function () { /* silencieux */ });
    })();
    (function bindDraw(tries) {
        if (window.jQuery) {
            window.jQuery(document).on('draw.dt', '#articlesTable', remark);
        } else if (tries < 100) {
            setTimeout(function () { bindDraw(tries + 1); }, 50);
        }
    })(0);

    // ---- rendu -------------------------------------------------------------------------------------
    function item(icon, label, value, extra) {
        return '<div class="declasse-item"><div class="declasse-item-label"><i class="bi ' + icon + ' me-1"></i>' + label + '</div>' +
            '<div class="declasse-item-value" style="font-size:1rem">' + value + '</div>' +
            (extra ? '<small class="text-muted">' + extra + '</small>' : '') + '</div>';
    }
    function localisation(h) {
        var chain = h.localisation || [], html = '';
        if (chain.length) {
            html += chain.map(function (c, i) {
                return '<span class="badge ' + (i === 0 ? 'bg-info text-dark' : 'bg-primary') + '">' +
                    esc((c.type || (i === 0 ? 'Emballage' : 'Regroupement')) + ' ' + c.code) + '</span>';
            }).join(' <i class="bi bi-arrow-right text-muted"></i> ');
            var lieu = chain.map(function (c) { return c.lieu; }).filter(Boolean).pop();
            if (lieu) html += ' <i class="bi bi-arrow-right text-muted"></i> <span class="badge bg-success"><i class="bi bi-geo-alt me-1"></i>' + esc(lieu) + '</span>';
        } else if (h.emballage || h.regroupement) {
            html += '<span class="badge bg-info text-dark">' + esc((h.type_colis || 'Emballage') + ' ' + (h.emballage || '')) + '</span>';
            if (h.regroupement && h.regroupement !== h.emballage) {
                html += ' <i class="bi bi-arrow-right text-muted"></i> <span class="badge bg-primary">' +
                    esc((h.nature_regroupement || 'Regroupement') + ' ' + h.regroupement) + '</span>';
            }
        }
        return html;
    }
    var DEC = { DECLASSE: 'bg-danger', CONSERVE: 'bg-success', A_EXAMINER: 'bg-warning text-dark' };
    var ST = { BROUILLON: 'bg-secondary', LISTE_PRETE: 'bg-primary', EN_COURS: 'bg-warning text-dark', CLOTUREE: 'bg-success' };

    function campUrl(y) { return (cfg().campagneUrl || '#').replace('__Y__', y); }

    function card(h) {
        var c = h.campagne || {};
        var natTxt = esc(h.nature_stock || '—') + (h.nat_stock_code ? ' <small class="text-muted">(NAT ' + esc(h.nat_stock_code) + ')</small>' : '');
        var pctTxt = h.pct_valeur !== null && h.pct_valeur !== undefined ? nf(h.pct_valeur, 0) + ' %' : '—';
        var pctSub = h.val_art_code ? 'VAL_ART ' + esc(h.val_art_code) : '';
        return '<div class="declasse-camp">' +
            '<div class="declasse-camp-head">' +
            '<span class="badge bg-dark fs-6">' + esc(h.annee) + '</span> ' +
            '<a href="' + campUrl(h.annee) + '" class="fw-semibold text-decoration-none">' + esc(c.libelle || ('Campagne ' + h.annee)) + '</a> ' +
            '<span class="badge ' + (ST[c.statut] || 'bg-secondary') + '">' + esc(c.statut_label || '') + '</span> ' +
            '<span class="badge ' + (DEC[h.decision] || 'bg-secondary') + '">' + esc(h.decision_label) + '</span> ' +
            '<span class="badge bg-light text-dark border">' + esc(h.origine_label) + '</span>' +
            (h.avis_technique ? ' <span class="text-muted small">Avis technique : <strong>' + esc(h.avis_technique) + '</strong></span>' : '') +
            '</div>' +
            '<div class="small text-muted mt-1">' +
            '<i class="bi bi-calendar-event me-1"></i>Date d\'effet : <strong>' + fdate(c.date_effet) + '</strong>' + (c.date_effet_defaut ? ' <em>(par défaut)</em>' : '') +
            (c.date_cloture ? ' · clôturée le ' + fdate(c.date_cloture) : '') +
            ' · <i class="bi bi-list-check ms-1 me-1"></i>' + nf(c.nb_lignes, 0) + ' article(s) dans la campagne, valeur ' + nf(c.valeur_totale, 0) + ' TND' +
            (h.source ? ' · <i class="bi bi-file-earmark-excel ms-1 me-1"></i>' + esc(h.source) + (h.ligne_source ? ' (ligne ' + esc(h.ligne_source) + ')' : '') : '') +
            '</div>' +
            '<div class="declasse-grid mt-2">' +
            item('bi-diagram-2', 'Nature du stock', natTxt) +
            item('bi-percent', 'Valorisation', pctTxt, pctSub) +
            item('bi-tag', 'Classe de coût (fichier)', '<code>' + esc(h.classe_cout || '—') + '</code>', esc(h.service || '')) +
            item('bi-geo-alt', 'Emplacement', esc(h.emplacement || '—')) +
            item('bi-box-seam', 'Quantité', nf(h.qte, 2), esc(h.unite || '')) +
            item('bi-currency-exchange', 'PUMP (TND)', nf(h.pump, 3)) +
            item('bi-cash-coin', 'Valeur (TND)', nf(h.valeur, 3)) +
            item('bi-calendar-check', 'Dernier mouvement', fdate(h.date_dernier_mvt)) +
            item('bi-collection', 'Lot', esc(h.lot || '—'), h.verif ? 'Vérif. ' + esc(h.verif) : '') +
            '</div>' +
            (localisation(h) ? '<div class="mt-2 small"><i class="bi bi-pin-map me-1 text-muted"></i><strong>Conditionnement :</strong> ' + localisation(h) + '</div>' : '') +
            (h.observation ? '<div class="mt-1 small text-muted"><i class="bi bi-chat-left-text me-1"></i>' + esc(h.observation) + '</div>' : '') +
            '</div>';
    }

    function render(j, cur) {
        var rows = j.historique || [];
        var mine = rows.filter(function (r) { return r.meme_cle; });
        var others = rows.filter(function (r) { return !r.meme_cle; });
        var natLbl = cur.libelle_nature || (cur.NAT_STOCK != null ? 'NAT ' + cur.NAT_STOCK : '—');
        var html = '<h6 class="mb-2"><i class="bi bi-recycle text-success me-1"></i>Campagnes d\'assainissement' +
            ' <small class="text-muted fw-normal">— clé de l\'article :</small> ' +
            '<span class="badge bg-dark">' + esc(cur.COD_ART) + '</span> ' +
            '<span class="badge bg-info text-dark">' + esc(natLbl) + (cur.NAT_STOCK != null ? ' (' + esc(cur.NAT_STOCK) + ')' : '') + '</span> ' +
            '<span class="badge bg-warning text-dark">' + esc(VAL_PCT[S(cur.VAL_ART)] || S(cur.VAL_ART)) + '</span></h6>';

        if (!mine.length) {
            html += '<div class="alert alert-secondary small mb-2"><i class="bi bi-info-circle me-1"></i>' +
                'Cet article (code + nature + pourcentage) ne figure dans aucune campagne enregistrée.' +
                (cfg().indexUrl ? ' <a href="' + cfg().indexUrl + '">Charger les résultats des campagnes</a>.' : '') + '</div>';
        } else {
            var years = mine.filter(function (r) { return r.decision === 'DECLASSE'; }).map(function (r) { return r.annee; });
            if (years.length) {
                html += '<div class="mb-2 small">Déclassé lors de <strong>' + years.length + '</strong> campagne(s) : ' +
                    years.map(function (y) { return '<a class="badge bg-danger text-decoration-none" href="' + campUrl(y) + '">' + y + '</a>'; }).join(' ') + '</div>';
            }
            if (j.mouvements_depuis) {
                var su = (cfg().statsUrl || '/articles/statistiques/') + '?tab=mouvements&search=' + encodeURIComponent(j.cod_art) +
                    '&date_min=' + j.mouvements_depuis;
                html += '<div class="mb-2"><a class="btn btn-sm btn-outline-secondary" href="' + su + '"><i class="bi bi-arrow-left-right me-1"></i>' +
                    'Mouvements postérieurs à la campagne (depuis le ' + fdate(j.mouvements_depuis) + ')</a></div>';
            }
            html += mine.map(card).join('');
        }
        if (others.length) {
            html += '<details class="mt-3"><summary class="small fw-semibold text-secondary" style="cursor:pointer">' +
                '<i class="bi bi-layers me-1"></i>Autres lignes du même code article (autre nature / valorisation) : ' + others.length + '</summary>' +
                '<div class="table-responsive mt-2"><table class="table table-sm table-bordered small mb-0"><thead class="table-light"><tr>' +
                '<th>Campagne</th><th>Nature</th><th>% Val.</th><th>Qté</th><th>Décision</th><th>Emballage → Regroupement</th><th>Lot</th></tr></thead><tbody>' +
                others.map(function (h) {
                    return '<tr><td><a href="' + campUrl(h.annee) + '">' + esc(h.annee) + '</a></td><td>' + esc(h.nature_stock) +
                        (h.nat_stock_code ? ' (' + esc(h.nat_stock_code) + ')' : '') + '</td><td>' +
                        (h.pct_valeur !== null && h.pct_valeur !== undefined ? nf(h.pct_valeur, 0) + ' %' : '') + '</td><td class="text-end">' +
                        nf(h.qte, 2) + ' ' + esc(h.unite) + '</td><td><span class="badge ' + (DEC[h.decision] || 'bg-secondary') + '">' +
                        esc(h.decision_label) + '</span></td><td>' + (localisation(h) || '—') + '</td><td>' + esc(h.lot) + '</td></tr>';
                }).join('') + '</tbody></table></div></details>';
        }
        return html;
    }

    window.loadDeclasseHistory = function (codArt) {
        var c = cfg();
        var content = document.getElementById('declasseContent');
        if (!c.articleUrl || !content || !codArt) return;
        var cur = (window.articlesApp && window.articlesApp.currentArticle) || { COD_ART: codArt };
        var box = document.getElementById('declasseHistory');
        if (!box) {
            box = document.createElement('div');
            box.id = 'declasseHistory';
            box.className = 'mt-4';
            content.appendChild(box);
        }
        box.innerHTML = '<div class="text-muted small"><span class="spinner-border spinner-border-sm me-1"></span>Chargement de l\'historique d\'assainissement…</div>';
        var url = c.articleUrl.replace('__COD__', encodeURIComponent(codArt)) +
            '?nat=' + encodeURIComponent(S(cur.NAT_STOCK)) + '&val=' + encodeURIComponent(S(cur.VAL_ART));
        fetch(url, { credentials: 'same-origin' })
            .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
            .then(function (j) {
                var now = window.articlesApp && window.articlesApp.currentArticle;
                if (!now || keyOf(now) !== keyOf(cur)) return;          // l'utilisateur a changé de ligne entre-temps
                box.innerHTML = render(j, cur);
            })
            .catch(function (err) {
                box.innerHTML = '<div class="alert alert-warning py-2 small mb-0">Historique d\'assainissement indisponible (' +
                    esc(String((err && err.message) || err)) + ').</div>';
            });
    };
})();
