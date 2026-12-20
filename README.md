# ELECTRA CODE

**Not open source.** This repository is published only as the owner's own update channel for the app. Copyright Mina K, all rights reserved; no licence is granted to use, copy, modify or distribute it. See [LICENSE](LICENSE).

## Open it in one click

**Windows:** double-click **`START-HERE-WINDOWS.bat`**.

**macOS or Linux:** double-click **`START-HERE-MAC-LINUX.command`**. If your
system will not run it, open Terminal in this folder and type
`bash START-HERE-MAC-LINUX.command`.

A black window opens, says what it is doing, and your browser opens on the app.
Leave the window open while you use it; close it to stop. Nothing is installed
except two Python libraries, and only the first time.

The very first time, if the window says Python is not installed, install it
once from <https://www.python.org/downloads/> and tick **"Add python.exe to
PATH"** on the first screen of the installer. Then double-click the same file
again. That is a one-time step.

# ELECTRA CODE — المرحلة الأولى

منصة محلية للكودات الكهربائية: ترفع ملفات الكود اللي عندك، وهي تفهرسها صفحة
صفحة، وتطلعلك البند برقمه وطبقته ورقم الصفحة المطبوع، ومعاها صورة الصفحة
الأصلية وعليها تعليم على الفقرة.

A local electrical-standards intelligence app. You supply the code documents
you own; it indexes them page by page and answers with the clause, the edition,
the printed page number, and the original page image with the paragraph
outlined.

---

## 1. الحقيقة اللي المشروع كله قايم عليها / The one rule

المنصة دي **مش بتنزّل كودات**. NEC و IEC و BS 7671 والكود المصري كلهم مدفوعين
ومحميين بحقوق نشر. اللي بتعمله إنه بيفهرس الملفات اللي **انت** عندك أو شركتك
مشتركة فيها، وكل إجابة بترجع لصفحتها في الملف ده.

كل نتيجة بتحمل: الملف، الإصدار، رقم البند، الصفحة المطبوعة، صفحة الـ PDF،
وصورة الصفحة. ولو السؤال مش موجود في الملفات اللي عندك، البرنامج بيقول:

> No verified requirement found in the currently available documents.

ومش بيألّف حاجة.

---

## 2. التشغيل / Run it

```bash
pip install pymupdf
python run.py
```

بيفتح المتصفح على `http://127.0.0.1:8765`. كل حاجة على جهازك، مفيش أي اتصال
بأي سيرفر بره.

Commands:

```bash
python run.py                      # start the app
python run.py index FILE.pdf --title "National Electrical Code" --code NEC --edition 2023
python run.py sample               # index the built-in test document
python run.py stats                # what is indexed
```

### على الموبايل / On a phone

```bash
python run.py serve --host 0.0.0.0
```

هيطلعلك عنوان زي `http://192.168.1.20:8765`، افتحه من الموبايل وانت على نفس
الشبكة. الواجهة بتتحول لوحدها على الموبايل: بار تحت بخمس تابات، والعارض
بيفتح ملء الشاشة.

### تحميله كتطبيق / Install it as an app

المنصة PWA كاملة: manifest وأيقونات وservice worker بيخلي الواجهة تفتح من غير
نت.

| | |
|---|---|
| على الكمبيوتر | افتح `http://127.0.0.1:8765` في Chrome أو Edge، هتلاقي زرار **Install app** في الشريط |
| على أندرويد | Chrome ← القايمة ← **Add to Home screen** |
| على آيفون/آيباد | Safari ← Share ← **Add to Home Screen** |

**ملاحظة أمانة:** التحميل الكامل (install) بيشتغل على `localhost` أو على HTTPS.
لو فتحت العنوان على الموبايل بـ `http` عادي، الصفحة شغالة تمام لكن الزرار
بيضيف اختصار على الشاشة بدل تطبيق مستقل. عشان تطبيق حقيقي على الموبايل
محتاج HTTPS، وده سهل لما تبقى المنصة على سيرفر.

**أي منصة / Any platform:** السيرفر بايثون عادي، بيشتغل على ويندوز وماك
ولينكس. مفيش أي مسار خاص بنظام، ولا مكتبة غير PyMuPDF.

---

## 3. اللي شغال فعلاً في المرحلة دي / What works now

| | |
|---|---|
| رفع ملف | PDF من المتصفح أو من سطر الأوامر، مع بيانات الإصدار والناشر |
| فهرسة | نص كل صفحة، مع إحداثيات كل سطر |
| البنود | بيتعرف على `Section 210.52`, `210.52(A)`, `5.2.1.1`, `مادة (12)`, `Table 310.16`, `Figure 4` |
| أرقام الصفحات | الصفحة المطبوعة (`70-51`) متخزنة منفصلة عن صفحة الـ PDF |
| بحث | نص كامل، إنجليزي وعربي، مع stemming إنجليزي |
| بحث برقم البند | `210.52` بيرجع البند وأبنائه |
| بحث بجدول | `Table 310.16` بيرجع الجدول نفسه |
| عارض | صورة الصفحة الأصلية وعليها مستطيل على الفقرة |
| مقارنة | عمود لكل ملف، وكل عمود بيوري اللي الملف ده بيقوله فعلاً |
| محفوظات | حفظ بند مع ملاحظة |
| مفيش تكرار | نفس الملف لو اترفع مرتين بيتعرف |

**مش شغال في المرحلة دي** (وده مقصود): OCR للملفات الممسوحة، استيراد
Word، تحديث الإصدارات من مواقع الناشرين، تسجيل دخول، سيرفر على الشبكة.

---

## 4. الإعدادات والتخزين / Where things live

| | |
|---|---|
| قاعدة البيانات | `data/electra.db` (SQLite واحد) |
| الملفات | `data/files/` |
| الإعدادات | مش محتاجة، كل حاجة في قاعدة البيانات |

تقدر تنسخ فولدر `data` كله على جهاز تاني وكل حاجة تفضل زي ما هي.

---

## 5. اللي اتجرب فعلاً / What was actually tested

**اتجرب:** 98 فحص في 3 ملفات، كلهم ناجحين، على مستند تجريبي مكتوب عندنا
(مش كود حقيقي):

- فهرسة: عدد الصفحات، الصفحة المطبوعة، صفحة من غير نص (scan) بتترصد، البنود
  والأبناء والجداول، إن رقم الصفحة مش بيدخل جوه نص البند، نفس الملف مرتين،
  وإحداثيات الفقرة.
- بحث: برقم البند، بالجدول، بكلمات، بـ stemming، سؤال مش موجود بيرجع صفر،
  البحث العربي بيتبني بالشكلين (مادة/ماده)، وتحديد البحث في ملف واحد.
- التطبيق: رفع، إحصائيات، بحث، فتح البند، صورة الصفحة، حفظ، مقارنة، حذف،
  رفض ملف مش PDF، وصفحات الواجهة.
- التطبيق على الموبايل: الـ manifest بيتبعت بنوعه الصح، أيقونات 192 و512
  وmaskable، الـ service worker من الجذر وبصلاحية `/`، ومش بيكاش الـ API،
  ونقطة الانكسار للموبايل موجودة في الـ CSS.

**لسه محتاج تجربة:** ملفات كود حقيقية (NEC/IEC/BS/مصري)، ملفات ممسوحة
محتاجة OCR، ملفات عربية فيها طبقة نص سليمة، والأداء على ملف 1000 صفحة.

---

## 6. المراحل الجاية / Next phases

| المرحلة | محتاجة إيه |
|---|---|
| 2 — بحث أذكى | إعادة ترتيب بالمعنى (embeddings) + ترجمة المصطلح |
| 3 — مقارنة أعمق | جدول مقارنة بين بنود محددة + شرح الفروق |
| 4 — مساعد | RAG فوق نفس الفهرس، وكل إجابة بقتباس وصفحة |
| 5 — مشاريع | كل مشروع بإصداراته ومتطلباته |
| 6 — تحديث | فحص مواقع الناشرين، ومقارنة الإصدارات |
| 7 — إدارة | مراجعة بشرية للبنود وصلاحيات |

كل مرحلة بتتبني فوق الفهرس ده، ومش هتشتغل غير لما يكون عندك الملفات.

## Opening it on a phone, with nothing to install

The platform is a program on your own computer, not a website someone else
runs. So there is no public address for it, and there should not be: the
library is your licensed material.

To open it on a phone over the same Wi-Fi:

    python run.py serve --host 0.0.0.0

The first lines it prints are the address for this machine and the address for
the network. Type the network one into the phone's browser, for example
`http://192.168.1.20:8765`. Nothing is installed on the phone; it is just a
browser tab, and the layout switches to the phone one by itself.

Two things to know:

* the computer has to stay on and running the command;
* Windows will ask once whether to allow Python through the firewall. Say yes
  for private networks, or the phone will not reach it.

If you want a link that works from anywhere, and not only at home, that needs
a tunnel in front of it, for example:

    cloudflared tunnel --url http://localhost:8765

That gives an `https://` address, which also unlocks the full app install. It
also means anyone holding the link can read the library, so it is a decision to
make deliberately, not a default.

## Electrical systems

The map of the discipline is in `electra/taxonomy.py`: **24 work areas in five
phases**, ordered the way a project actually runs.

| Phase | Areas |
|---|---|
| Basis of design | Load estimation, demand and diversity |
| Sources | MV intake and transformer substation · generator and transfer switching · UPS and central battery · power factor correction · solar PV |
| Distribution and protection | LV distribution and risers · cables, busduct and raceways · protection, discrimination and coordination · earthing and bonding · lightning protection |
| Building systems | Lighting · emergency lighting and escape signage · small power and sockets · HVAC electrical works · pumps (domestic, booster, transfer, fire) · fire alarm and detection · fire fighting supply and interface · lifts and escalators · control, BMS and lighting control · low current and ELV |
| Delivery | Drawings and shop drawings · BOQ and specifications · testing, commissioning and handover |

Twenty of those areas can hold a clause. The four delivery areas cannot, and
they say so instead of pretending to be systems.

Each area carries four things:

* its **sub-topics**, which are clickable and run a search;
* the **questions engineers actually ask** about it, which are clickable and ask
  ELECTRA AI inside that area;
* the **checks a technical office confirms** on a real project, shown under the
  clauses and labelled as what they are: prompts, not requirements;
* its **clauses**, with the document, edition and page.

The distinction is deliberate and it is the whole point. A question shape is not
a requirement. Anything that reads as a requirement in this app came out of a
document the engineer supplied, and carries the page it came from. The map only
decides where to look and what to ask.

Filing is done by `electra/systems.py`: a table of weighted terms, English and
Egyptian Arabic, where a specific phrase ("fire pump", "diesel engine") beats a
general word ("fire", "pump"), and a tie is broken in favour of the more
specific area ("down conductor" is lightning protection, not a cable). A clause
that names no area stays unfiled rather than being forced into one.

Change the map and every library re-files itself on the next start: the
taxonomy carries a `VERSION`, and the store re-examines every clause when it
changes.

## ELECTRA AI

`electra/assistant.py`. It answers from the indexed documents and nothing else.
It does not generate a paragraph of requirements; it retrieves the clauses that
match, says what kind of statement each one is (mandatory, recommendation,
informative note, definition, plain statement) using the words the code itself
uses, and shows each with its citation and its page.

If nothing in the library matches, the answer is one fixed sentence:

    No verified requirement found in the currently available documents.

That is the whole design. A refusal is a feature.

Every answer carries two visuals: the original page with the relevant lines
outlined, and a table generated from the extracted values (`electra/visual.py`).
The table is drawn as a PNG when Pillow is installed and as an SVG when it is
not, so the feature never depends on an extra install.

## Saved: stars, highlights, notes, screenshots

Four kinds, all in one place, all with the clause and page they came from:

* **star** — this clause matters for this project;
* **highlight** — the words you selected, kept as a quote;
* **note** — your own text, attached to the clause;
* **screenshot** — a crop of the page around the highlighted lines, saved as a
  PNG you can paste into a report.

A comparison can be saved too, so a design decision can be reopened with the
same question and the same documents.

## Comparison, four ways

Both codes are named at the top of the screen and each side is switched from
there, so a different pair is one click away. Under them a strip of aspects
(distances and dimensions, values and numbers, scope and application,
definitions, protection and coordination, tables) says how many of each
aspect's rows differ and narrows the screen to that aspect. A row can sit in
more than one aspect; a row with nothing comparable on one side is never
counted as agreement.

* **Columns** — one column per document, side by side.
* **Table** — the same thing as a compact grid.
* **Differences** — only the units where the documents state different numbers,
  plus the documents that say nothing at all.
* **Page images** — the original pages next to each other.

A clause that points at a table ("not less than indicated in Table K-1") now
carries the numbers that apply to it: the table is read as rows, conditions and
notes, the rows its own scope covers are shown beside the clause, and two codes'
tables are compared only where the row and the condition are the same. A
condition is paired by the words of its definition, never by its letter. Where
that cannot be settled the row says "nothing to compare" instead of guessing a
cell, and a unit conversion is marked as a units note, never read as a value.

The numbers are read straight out of each document by `extract_values`. They
are never converted, averaged, or interpreted: mm stays mm. A blank cell means
that document does not state a value in that unit, which is a finding, not a
gap to fill.

A document that says nothing about the question is listed as saying nothing.
That is deliberately not treated as "no requirement exists".

## A document with no video says so

Each requirement carries whatever video or external reference is attached to
its document. When there is none, the card says so instead of leaving a blank
that looks like a loading failure. Nothing is invented to fill it: a video has
to be supplied by you or the publisher.
