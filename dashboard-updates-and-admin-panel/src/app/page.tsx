import { db } from "@/db";
import { sql } from "drizzle-orm";

export const dynamic = "force-dynamic";

const features = [
  {
    title: "/articles/ — touche Entrée = Filtrer",
    text: "Dans les champs de filtre, Entrée lance le filtrage (comme le bouton « Filtrer »). Appliqué aussi à l'onglet Statistiques de la fiche article et à /articles/recherche/.",
  },
  {
    title: "Écran administrateur « Sessions et connexions »",
    text: "Utilisateurs En ligne / Inactif / Hors ligne (dernière activité), adresse IP, n° de session, navigateur, dernière page, durée. Actions : déconnecter une session ou toutes les sessions, bloquer / débloquer un compte, historique. Rafraîchissement automatique.",
  },
  {
    title: "Menu latéral",
    text: "Nouvelle entrée « Administration > Sessions et connexions », visible uniquement pour les administrateurs (is_staff / is_superuser).",
  },
  {
    title: "Interfaces Utilisateurs modernisées",
    text: "Liste (présence, rôle, dernière connexion), formulaire création / modification, confirmation de suppression et matrice des permissions à enregistrement automatique.",
  },
  {
    title: "Tout en français",
    text: "Les textes encore en arabe (écrans, libellés des modèles, messages, pages d'erreur, console JS) sont traduits en français.",
  },
];

const steps = [
  "Copiez apply_petro_admin_upgrade.py à la racine du projet Petro_dashboard (là où se trouve manage.py).",
  "Simulation (facultatif) : python apply_petro_admin_upgrade.py --dry-run",
  "Application : python apply_petro_admin_upgrade.py  (ou double-clic sur apply_petro_admin_upgrade.bat sous Windows)",
  "Redémarrez le serveur Django / le service Windows NSSM, puis ouvrez /users/sessions/ avec un compte administrateur.",
  "Annulation si besoin : python apply_petro_admin_upgrade.py --rollback",
];

export default async function HomePage() {
  await db.execute(sql`select 1`);

  return (
    <main className="min-h-screen px-6 py-12">
      <div className="mx-auto w-full max-w-3xl space-y-8">
        <section className="rounded-3xl bg-white p-10 shadow-[0_24px_60px_rgba(16,24,40,0.12)]">
          <p className="m-0 text-sm uppercase tracking-[0.08em] text-slate-600">Petro_dashboard · Django</p>
          <h1 className="mt-4 text-[clamp(1.8rem,4.5vw,2.8rem)] font-semibold leading-[1.1] text-slate-950">
            Script de mise à niveau « Administration &amp; Utilisateurs »
          </h1>
          <p className="mt-4 text-base text-slate-700">
            Un seul script Python applique toutes les évolutions demandées sur votre projet Django, avec sauvegarde
            automatique des fichiers modifiés et possibilité d&apos;annuler.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <a
              href="/apply_petro_admin_upgrade.py"
              download
              className="rounded-xl bg-slate-950 px-5 py-3 text-sm font-medium text-white no-underline hover:bg-slate-800"
            >
              Télécharger apply_petro_admin_upgrade.py
            </a>
            <a
              href="/apply_petro_admin_upgrade.bat"
              download
              className="rounded-xl border border-slate-300 px-5 py-3 text-sm font-medium text-slate-900 no-underline hover:bg-slate-100"
            >
              Lanceur Windows (.bat)
            </a>
          </div>
        </section>

        <section className="rounded-3xl bg-white p-8 shadow-[0_24px_60px_rgba(16,24,40,0.08)]">
          <h2 className="m-0 text-xl font-semibold text-slate-950">Ce que le script fait</h2>
          <ul className="mt-4 space-y-4 p-0">
            {features.map((f) => (
              <li key={f.title} className="list-none">
                <p className="m-0 font-medium text-slate-900">{f.title}</p>
                <p className="m-0 mt-1 text-sm text-slate-600">{f.text}</p>
              </li>
            ))}
          </ul>
        </section>

        <section className="rounded-3xl bg-white p-8 shadow-[0_24px_60px_rgba(16,24,40,0.08)]">
          <h2 className="m-0 text-xl font-semibold text-slate-950">Utilisation</h2>
          <ol className="mt-4 space-y-2 pl-5 text-sm text-slate-700">
            {steps.map((s) => (
              <li key={s}>{s}</li>
            ))}
          </ol>
          <p className="mt-4 text-sm text-slate-500">
            Une seule migration est créée, limitée à l&apos;application « accounts » (table de suivi des sessions).
            Aucune écriture sur SQL Server.
          </p>
        </section>
      </div>
    </main>
  );
}
