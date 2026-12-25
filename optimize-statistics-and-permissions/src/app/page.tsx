import Link from "next/link";

export const dynamic = "force-static";

const downloads = [
  {
    href: "/apply_petro_stock_perm_upgrade.py",
    title: "apply_petro_stock_perm_upgrade.py",
    desc: "السكريبت التنفيذي الوحيد (يحتوي كل الملفات). يُنسخ إلى جذر المشروع بجانب manage.py",
  },
  {
    href: "/README_UPGRADE_V2.md",
    title: "README_UPGRADE_V2.md",
    desc: "الشرح الكامل: الأخطاء التي وُجدت في fill_stock_evolution.py، المنهجية، الـ permissions",
  },
  {
    href: "/petro_upgrade_v2_sources.zip",
    title: "petro_upgrade_v2_sources.zip",
    desc: "الملفات المصدرية مقروءة (للمراجعة) — أو استعمل --extract",
  },
];

const steps = [
  ["python apply_petro_stock_perm_upgrade.py --dry-run", "معاينة بدون كتابة أي شيء"],
  ["python apply_petro_stock_perm_upgrade.py", "التطبيق (نسخ احتياطي في _upgrade_backup + migration + sync_pages)"],
  ["python fill_stock_evolution.py --audit", "فحص صحة المنهجية على بياناتك الحقيقية (لا يكتب شيئاً)"],
  ["python fill_stock_evolution.py --full", "أول بناء لجدول stock_evolution"],
  ["schedule_fill_stock_evolution.bat", "مهمة ليلية تحدّث المقالات المتغيّرة فقط (incremental)"],
  ["python apply_petro_stock_perm_upgrade.py --rollback", "التراجع عن الملفات عند الحاجة"],
];

const sections = [
  {
    title: "1) تبويب Statistiques — الذكاء مع أوامر SQL البطيئة",
    items: [
      "Cache في الخادم + stale-while-revalidate: النتيجة القديمة تظهر فوراً وتُحدَّث في الخلفية",
      "Single-flight: عشر طلبات متطابقة (تغيير سريع للسطر/التبويب) = استعلام SQL واحد",
      "Pool محدود (3 استعلامات ثقيلة كحد أقصى) فلا تتراكم الطلبات على SQL Server",
      "إذا تجاوز الحساب 4 ثوانٍ: ردّ 202 ثم polling مع عدّاد ورسالة، والواجهة تبقى قابلة للاستعمال",
      "تسخين مسبق (warm) بمجرد اختيار سطر في التبويب الأول، وإلغاء الطلبات القديمة في المتصفح",
      "Timeout لـ SQL + سجل logs/slow_sql.log + ملف فهارس مقترحة للـ DBA",
    ],
  },
  {
    title: "2) Stock reconstitué + chart من جدول stock_evolution",
    items: [
      "طريقة دفتر الأستاذ المعمول بها في SAP/Odoo: رصيد جارٍ لكل (مقال، val_art، nat_stock) مع stock_before و stock_after",
      "INV = نقطة ارتكاز، وبدون جرد: الرصيد الافتتاحي = المخزون الحالي − مجموع الحركات، فينطبق الرصيد الأخير على STOCK بالضبط",
      "أي فرق متبقٍ يُسجَّل في سطر DRIFT ولا يُخفى؛ الأنواع غير المعرّفة في naturebon تُعدّ وتُنبَّه",
      "العمود يعرض الرصيد بعد هذه الحركة بالذات (bon + date + qté) والـ chart يعرض رصيد نهاية كل شهر",
      "الحركات الجديدة: incremental ليلي + ensure_fresh للمقال المفتوح في الشاشة",
    ],
  },
  {
    title: "3) Permissions حسب module",
    items: [
      "جداول: core_module ← core_page ← core_permissionmatrix، مع 9 modules و43 واجهة حقيقية",
      "sync_pages يمحو محتوى core_page ويعوّضه بالواجهات الفعلية، ويحفظ ثم يعيد حقوق المستخدمين، ويمنح المدير كل الحقوق",
      "PermissionMiddleware يطبّق الحقوق في كل طلب: consultation / ajout / modification / suppression",
      "القائمة الجانبية تُبنى حسب الحقوق، وشاشة Permissions جديدة بمصفوفة لكل module",
      "فحص التغطية: 217 route كلها مرتبطة بواجهة (0 غير مغطاة)",
    ],
  },
];

export default function HomePage() {
  return (
    <main dir="rtl" className="mx-auto max-w-4xl px-5 py-10">
      <header className="rounded-3xl bg-slate-900 p-8 text-white shadow-lg">
        <p className="text-sm text-slate-300">Petro_dashboard · ترقية v2</p>
        <h1 className="mt-2 text-3xl font-bold leading-tight">
          Statistiques الذكية · Stock reconstitué · Permissions حسب module
        </h1>
        <p className="mt-3 text-slate-300">
          سكريبت تنفيذي واحد يطبّق كل التطويرات على مشروع Django الخاص بك، مع نسخ احتياطي ودعم dry-run و rollback.
        </p>
      </header>

      <section className="mt-6 grid gap-3 md:grid-cols-3">
        {downloads.map((d) => (
          <Link
            key={d.href}
            href={d.href}
            prefetch={false}
            className="rounded-2xl bg-white p-4 shadow transition hover:shadow-md"
          >
            <div dir="ltr" className="break-all text-left text-sm font-semibold text-blue-700">
              {d.title}
            </div>
            <p className="mt-2 text-sm text-slate-600">{d.desc}</p>
          </Link>
        ))}
      </section>

      <section className="mt-6 rounded-2xl bg-white p-6 shadow">
        <h2 className="text-xl font-semibold">طريقة التشغيل</h2>
        <ol className="mt-4 space-y-3">
          {steps.map(([cmd, desc], i) => (
            <li key={cmd} className="flex flex-col gap-1 md:flex-row md:items-center md:gap-4">
              <span className="text-sm text-slate-500">{i + 1}.</span>
              <code dir="ltr" className="rounded-lg bg-slate-900 px-3 py-1.5 text-left text-sm text-emerald-300">
                {cmd}
              </code>
              <span className="text-sm text-slate-600">{desc}</span>
            </li>
          ))}
        </ol>
        <p className="mt-4 text-sm text-slate-500">بعد التطبيق أعد تشغيل الخادم / خدمة Windows.</p>
      </section>

      {sections.map((s) => (
        <section key={s.title} className="mt-6 rounded-2xl bg-white p-6 shadow">
          <h2 className="text-xl font-semibold">{s.title}</h2>
          <ul className="mt-3 list-disc space-y-2 pr-5 text-slate-700">
            {s.items.map((it) => (
              <li key={it}>{it}</li>
            ))}
          </ul>
        </section>
      ))}

      <section className="mt-6 rounded-2xl border border-amber-300 bg-amber-50 p-6 text-amber-900">
        <h2 className="text-lg font-semibold">ملاحظات مهمة</h2>
        <ul className="mt-2 list-disc space-y-1 pr-5 text-sm">
          <li>
            اختُبر السكريبت على نسخة كاملة من مستودعك (SQLite بدل MySQL/SQL Server): migration، sync_pages، الـ middleware،
            القائمة، شاشة Permissions، الـ cache/202، بناء الدفتر، incremental، rollback.
          </li>
          <li>
            لم أستطع تنفيذ T-SQL على SQL Server الحقيقي، لذلك شغّل <code dir="ltr">--audit</code> أولاً: يقارن فرضيّتي الجرد
            (absolute / delta) ويعرض الأنواع غير المعرّفة في naturebon وأكبر الفروقات مع STOCK.
          </li>
          <li>
            الـ migration مكتوبة يدوياً وتضيف فقط ما يخص هذه الترقية (لا تلمس أي جدول آخر).
          </li>
        </ul>
      </section>
    </main>
  );
}
