# ترقية Petro_dashboard — Statistiques & Historiques + Paramétrage

سكريبت واحد `apply_petro_upgrade.py` يطبّق كل التطويرات على مشروع Django الخاص بك.

## التشغيل

من جذر المشروع (حيث يوجد `manage.py`):

```bat
copy apply_petro_upgrade.py C:\...\Petro_dashboard\
cd C:\...\Petro_dashboard
python apply_petro_upgrade.py --dry-run     :: معاينة فقط، لا يكتب شيئاً
python apply_petro_upgrade.py               :: التطبيق الفعلي
```

ثم **أعد تشغيل الخادم / خدمة Windows**. لا توجد migrations ولا `collectstatic`.

| الأمر | الوظيفة |
|---|---|
| `--dry-run` | يعرض ما سيتغيّر دون كتابة |
| `--rollback` | يتراجع عن آخر تطبيق (من `_upgrade_backup/`) |
| `--extract DIR` | يستخرج الملفات المضمّنة بشكل مقروء |
| `--no-check` | لا يشغّل `manage.py check` بعد التطبيق |

كل ملف يتم تعديله يُنسخ احتياطياً في `_upgrade_backup/<التاريخ>/`، والسكريبت آمن لإعادة التشغيل (idempotent).

## ماذا يفعل؟

### 1) `/articles/statistiques/` ← «Statistiques & Historiques» (نظرة شاملة)
- نفس شكل تبويب Statistiques في `/articles/` لكن **بدون Code Article**.
- الفلاتر: Nature Stock، Valeur Article، Classe de coût، Centre de coût، الفترة، بحث حر (+ أزرار فترات سريعة).
- التبويبات: Achat · Consommation · Retours · Prestations · Mouvements · **Commandées (جديد)** · Résumé.
- **Commandées**: لكل (BC، مادة): الكمية المطلوبة / المستلمة / المتبقية، % الاستلام، الحالة (Non reçu / Partiel / Soldé)، المورد، المبلغ HT، آخر استلام. فلتر بالمورد وبحالة الاستلام + خيار تضمين الملغاة.
- مؤشرات KPI + رسم بياني شهري (كمية/قيمة) + ترتيب بالأعمدة + ترقيم صفحات + تصدير Excel كامل للفلاتر الحالية.
- روابط جاهزة من Paramétrage: `?tab=commandees&fournisseur=CODE` و `?tab=consommation&centre_cout=CODE`.

### لماذا أصبح أسرع؟
| قبل | بعد |
|---|---|
| جلب كل الأسطر ثم `data[start:start+length]` في Python | ترقيم داخل SQL Server (`OFFSET/FETCH`) |
| 2–3 استعلامات `COUNT(*)` إضافية | `COUNT(*) OVER()` في نفس الاستعلام |
| JOIN مع `centre` و`clascout` و`NatureStock` لكل سطر | جداول المراجع تُحمَّل مرة واحدة وتُخزَّن (cache 10 د) |
| `GROUP BY` على كامل `fiche_ebc` لإيجاد مركز التكلفة | بحث متأخر (late lookup) لأسطر الصفحة فقط |
| استعلام رسم بياني منفصل لكل تبويب | استعلام تجميعي واحد مخزَّن 5 دقائق لكل التبويبات |
| `LIKE '%x%'` على 3 أعمدة | بادئة (`x%`) لرقم السند/الكود، و«يحتوي» على التسمية فقط |
| مقارنة تواريخ `<= date_max` | `>= min AND < max+1` (قابلة للفهرسة وتشمل اليوم الأخير) |

> قاعدة SQL Server للقراءة فقط (المستخدم `Consulte`) لذلك **لا ينشئ السكريبت أي فهرس**. الملف
> `apps/articles/sql/optimisation_indexes.sql` اقتراحات اختيارية لمسؤول قاعدة البيانات (DBA).

### 2) Paramétrage — واجهات جديدة (قراءة فقط من ERP)
- **Centres de coût** — مع عدد الحركات (12 شهراً) وآخر حركة، وبطاقة تفصيلية: أعلى 10 مواد مستهلكة + الاستهلاك الشهري.
- **Classes de coût** — نفس الفكرة.
- **Fournisseurs** — عدد الطلبيات، آخر طلبية، مجموع TTC، وبطاقة: آخر 10 طلبيات + أعلى 10 مواد مطلوبة.
- ما أضفته من عندي: **Unités de mesure**، **Devises**، **Centres de responsabilité** + صفحة رئيسية `/parametrage/`.
- بحث، ترتيب، ترقيم، وتصدير Excel لكل مرجع. تُضاف الروابط تلقائياً في قائمة Paramétrage.

## الملفات
**جديدة:** `apps/articles/stats_general.py`, `apps/articles/views_stats.py`, `apps/parametrage/{views,urls,apps}.py`,
`apps/parametrage/templates/parametrage/{index,liste}.html`, `apps/articles/sql/optimisation_indexes.sql`
**مستبدلة:** `apps/articles/templates/articles/statistiques.html`
**معدّلة (بإضافات موسومة `[UPGRADE-STATS]`):** `apps/articles/urls.py`, `petro_dashboard/urls.py`, `templates/base.html`

## ملاحظات
- أسماء الجداول/الأعمدة مأخوذة من الكود الموجود في مستودعك (`Etat_b1..b4`, `LIGNECOM`, `COMMANDE`, `fourniss`, `centre`, `clascout`, `STOCK`, `fiche_ebc`).
  الأعمدة غير المؤكدة (مثل `centr_cout` و`val_art` في `Etat_b1`) يتم اختبارها تلقائياً ويُستعمل بديل مناسب.
- قيمة Consommation/Retours/Prestations مقدّرة بـ PUMP الحالي (علامة `~`)، وقيمة Achat هي القيمة الفعلية `valeur_tot`.
- لم أستطع الاتصال بقاعدة SQL Server الحقيقية أثناء الإعداد؛ اختُبر المنطق ببديل وهمي (عدد المعاملات، منع حقن الترتيب، العروض والقوالب).
  إن ظهر خطأ SQL على بياناتك فسيظهر نصه في أعلى الجدول — أرسله لي لأصلحه.
- الأمر القديم `api/statistiques/` المستخدم في `/articles/` لم يُمَسّ.
