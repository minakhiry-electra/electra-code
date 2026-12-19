# ELECTRA CODE — Changelog / سجل التغييرات

Newest first. Every version the app has had, and what changed in it, in English
and in Arabic. The app reads this file itself, so this screen works with no
internet connection.

الأحدث الأول. كل نسخة نزلت واللي اتغير فيها، بالإنجليزي والعربي. البرنامج بيقرا
الملف ده بنفسه، فالشاشة شغالة من غير نت.

## 0.8.1

- en: A "What's new" screen inside the app: every version and what changed in it, readable offline, in both languages, with the version you are running marked.
- ar: شاشة "التحديثات" جوه البرنامج: كل نسخة واللي اتغير فيها، تتقرا من غير نت، بالعربي والإنجليزي، والنسخة اللي انت شغال عليها متعلّم عليها.
- en: When a newer version exists, the sidebar chip now opens this screen first, so you can read what changed before you press update.
- ar: لما يكون فيه نسخة أحدث، شريط الجانب بقى يفتح الشاشة دي الأول، فتقرا اللي اتغير قبل ما تدوس تحديث.

## 0.8.0

- en: The app updates itself. On launch it reads version.json from the project's repository, and when a newer version exists a chip appears in the sidebar; one press downloads it, unpacks it over the program and restarts.
- ar: البرنامج بقى بيحدّث نفسه. أول ما يفتح بيقرا version.json من ريبو المشروع، ولما يكون فيه نسخة أحدث بيظهر شريط في الجانب؛ دوسة واحدة بتنزّلها وتفكها فوق البرنامج وتعيد التشغيل.
- en: The project is published in a public repository, under an all-rights-reserved licence.
- ar: المشروع اتنشر على ريبو عام، بترخيص كل الحقوق محفوظة.

## 0.7.0

- en: The library moved out of the program folder to %USERPROFILE%\ElectraCode, so replacing the program can never touch your documents.
- ar: المكتبة اتنقلت بره فولدر البرنامج لـ %USERPROFILE%\ElectraCode، فتغيير البرنامج مستحيل يلمس مستنداتك.
- en: OCR, so scanned PDFs are read too.
- ar: OCR، فالملفات اللي عبارة عن سكان بتتقرا كمان.
- en: A report for each file in an upload, with a retry for the ones that failed.
- ar: تقرير لكل ملف في الرفع، وفيه إعادة محاولة للملفات اللي فشلت.
- en: Document metadata guessed from the file itself.
- ar: بيانات المستند بتتخم من الملف نفسه.

## 0.6.0

- en: A full Arabic interface, right to left, with bigger menus.
- ar: واجهة عربية كاملة من اليمين للشمال، وقوايم أكبر.
- en: Formatted clause text.
- ar: نص البند منسّق.
- en: A bilingual search bridge, with a labelled fallback when only part of the question matches.
- ar: جسر بحث بين اللغتين، وفيه بديل معلّم عليه لما جزء من السؤال بس هو اللي يتطابق.
- en: Speed work: WAL and a query cache cleared on every library write; about 1 ms per search on a 400-page library, and 400 pages indexed in 0.36 s.
- ar: شغل على السرعة: WAL وكاش للاستعلامات بيتفضى مع كل كتابة في المكتبة؛ حوالي 1 مللي ثانية للبحث على مكتبة 400 صفحة، و400 صفحة اتفهرست في 0.36 ثانية.
- en: Usage memory.
- ar: ذاكرة للاستخدام.

## 0.5.0

- en: Batch upload: many PDFs at once.
- ar: رفع بالجملة: كذا PDF مرة واحدة.

## 0.4.0 and earlier | وأقدم من 0.4.0

- en: The first local builds: search, the 24-area taxonomy, and the Windows and Mac launchers.
- ar: أول نسخ محلية: البحث، وتصنيف الـ 24 مجال، وملفات التشغيل على ويندوز وماك.
