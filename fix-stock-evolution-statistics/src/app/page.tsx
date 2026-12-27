export const dynamic = "force-static";

const files = [
  { path: "core/stock_ledger.py", action: "remplacé", href: "/downloads/petro_fix_v3/files/core/stock_ledger.py" },
  { path: "core/management/commands/fill_stock_evolution.py", action: "remplacé", href: "/downloads/petro_fix_v3/files/core/management/commands/fill_stock_evolution.py" },
  { path: "fill_stock_evolution.py", action: "remplacé", href: "/downloads/petro_fix_v3/files/fill_stock_evolution.py" },
  { path: "apps/articles/stats_smart.py", action: "remplacé", href: "/downloads/petro_fix_v3/files/apps/articles/stats_smart.py" },
  { path: "apps/articles/templates/articles/_stats_smart_js.html", action: "remplacé", href: "/downloads/petro_fix_v3/files/apps/articles/templates/articles/_stats_smart_js.html" },
  { path: "core/user_management.py", action: "nouveau", href: "/downloads/petro_fix_v3/files/core/user_management.py" },
  { path: "templates/core/user_form.html", action: "remplacé", href: "/downloads/petro_fix_v3/files/templates/core/user_form.html" },
  { path: "sql/stock_evolution_requetes.sql", action: "requêtes utiles", href: "/downloads/petro_fix_v3/sql/stock_evolution_requetes.sql" },
  { path: "README.md", action: "documentation", href: "/downloads/petro_fix_v3/README.md" },
];

const fixes = [
  {
    title: "fill_stock_evolution.py — IntegrityError 1062",
    cause:
      "MySQL (collation *_ci) considère « 332709115s » et « 332709115S » comme le même article ; Python les distinguait. Deux lignes avec la même clé primaire partaient dans le même bulk_create (et les mouvements étaient répartis entre les deux écritures).",
    fix: "Clé canonique d'article (sans accents, majuscules) pour tout le traitement, variantes conservées pour interroger SQL Server, reprise article par article en cas d'erreur, nouvelle option --diagnose.",
  },
  {
    title: "Stock reconstitué faux",
    cause:
      "Tri des mouvements du même jour sur la colonne technique comparée comme du texte (« 10 » < « 9 »), rapprochement ligne ↔ grand-livre fragile, deux lignes identiques recevaient le même solde.",
    fix: "Tri numérique (+ heure), mode d'inventaire « auto », rapprochement tolérant par N° de bon puis (date + quantité), chaque ligne du grand-livre attribuée une seule fois.",
  },
  {
    title: "num_bon dans stock_evolution / stock_evolution_workflow",
    cause: "Jointures SQL difficiles entre le grand-livre, la copie de diagnostic et les bons.",
    fix: "Colonnes num_bon, stock_before, val_art, nat_stock, seq + index (cod_art, num_bon) — migration générée automatiquement.",
  },
  {
    title: "Graphique : suivi journalier",
    cause: "Le graphique affichait seulement le solde de fin de mois.",
    fix: "Un point par jour (solde fin de journée, reporté sans mouvement), courbe en escalier, axe temporel, info-bulle avec nombre de mouvements et min/max du jour.",
  },
  {
    title: "Utilisateurs — NameError validate_password",
    cause: "Import manquant dans core/views.py et mot de passe fixe « TempPass123! ».",
    fix: "Import corrigé + vues réécrites : mot de passe saisi ou généré aléatoirement (affiché une fois), validations, unicité, réinitialisation, protections, journalisation.",
  },
];

const steps = [
  "Copier le dossier petro_fix_v3 à la racine du projet (à côté de manage.py) et arrêter le serveur",
  "python petro_fix_v3\\apply_fix_v3.py",
  "python manage.py migrate",
  "python fill_stock_evolution.py --diagnose   (facultatif)",
  "python fill_stock_evolution.py --full",
  "Redémarrer le serveur, puis Ctrl+F5 dans le navigateur",
];

export default function HomePage() {
  return (
    <main className="mx-auto max-w-5xl px-6 py-12">
      <header className="mb-10">
        <p className="text-sm font-medium uppercase tracking-[0.08em] text-slate-500">Pétro Dashboard</p>
        <h1 className="mt-2 text-4xl font-semibold text-slate-950">Correctifs v3 — stock, stock_evolution, utilisateurs</h1>
        <p className="mt-3 max-w-3xl text-slate-600">
          Package prêt à appliquer sur votre projet Django : un script idempotent qui sauvegarde chaque fichier modifié,
          remplace les modules concernés, patche models / views / settings et génère la migration.
        </p>
        <a
          href="/downloads/petro_fix_v3.zip"
          className="mt-6 inline-block rounded-xl bg-slate-900 px-5 py-3 text-sm font-semibold text-white hover:bg-slate-700"
        >
          Télécharger petro_fix_v3.zip
        </a>
      </header>

      <section className="mb-10 rounded-2xl bg-white p-6 shadow-sm">
        <h2 className="text-xl font-semibold">Installation</h2>
        <ol className="mt-4 list-decimal space-y-2 pl-6 text-slate-700">
          {steps.map((s) => (
            <li key={s}>
              <code className="rounded bg-slate-100 px-1.5 py-0.5 text-sm">{s}</code>
            </li>
          ))}
        </ol>
      </section>

      <section className="mb-10 grid gap-4 md:grid-cols-2">
        {fixes.map((f) => (
          <article key={f.title} className="rounded-2xl bg-white p-6 shadow-sm">
            <h3 className="text-lg font-semibold text-slate-900">{f.title}</h3>
            <p className="mt-3 text-sm text-slate-600">
              <span className="font-semibold text-rose-700">Cause : </span>
              {f.cause}
            </p>
            <p className="mt-2 text-sm text-slate-600">
              <span className="font-semibold text-emerald-700">Correction : </span>
              {f.fix}
            </p>
          </article>
        ))}
      </section>

      <section className="rounded-2xl bg-white p-6 shadow-sm">
        <h2 className="text-xl font-semibold">Fichiers du package</h2>
        <ul className="mt-4 divide-y divide-slate-100">
          {files.map((f) => (
            <li key={f.path} className="flex items-center justify-between gap-4 py-2 text-sm">
              <a href={f.href} className="font-mono text-slate-800 underline-offset-2 hover:underline">
                {f.path}
              </a>
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs text-slate-600">{f.action}</span>
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
