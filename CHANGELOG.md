# ELECTRA CODE — Changelog / سجل التغييرات

Newest first. Every version the app has had, and what changed in it, in English
and in Arabic. The app reads this file itself, so this screen works with no
internet connection.

الأحدث الأول. كل نسخة نزلت واللي اتغير فيها، بالإنجليزي والعربي. البرنامج بيقرا
الملف ده بنفسه، فالشاشة شغالة من غير نت.

## 0.8.13

- en: An exception or an alternative printed after a condition's primary sentence is part of that condition. A clause that matches only the primary phrase is not paired with it: the row stays unrated and names the exception that stopped the match.
- ar: أي استثناء أو بديل مطبوع بعد الجملة الأساسية للشرط بقى جزء من الشرط. البند اللي بيتطابق مع الجملة الأساسية بس مبقاش يتقابل معاه: السطر بيفضل مش متقارن وبيسمّي الاستثناء اللي منع المطابقة.
- en: When both codes print the same exception, it travels with the pair and is shown as part of what they matched on. On the OSHA pair, both codes' "insulated wire or busbars at not over 300 volts are not considered live parts" is now carried with the (a)=A pair.
- ar: لما الكودين يطبعوا نفس الاستثناء، بيتنقل مع المطابقة وبيتعرض كجزء من اللي اتطابقوا عليه. على زوج OSHA، جملة «الأسلاك أو البارات المعزولة عند ٣٠٠ فولت أو أقل مش بتتحسب أجزاء حية» بقت بتتنقل مع مطابقة (a)=A.
- en: A condition that could not be paired at all is listed on the row, with its text, instead of being dropped: no row looks fully compared when part of it was not.
- ar: أي شرط ماقدرش يتطابق خالص بيتسجل على السطر بنصه بدل ما يتشال: مفيش سطر بيبان متقارن بالكامل وهو مش كده.
- en: A band that only partly overlaps now says which part both cover ("bands overlap at 0-150 V only") instead of implying the whole band agrees.
- ar: النطاق اللي بيتقاطع جزئياً بقى بيقول الجزء المشترك («النطاقين بيتقاطعوا عند ٠-١٥٠ فولت بس») بدل ما يوحي إن النطاق كله متفق.

## 0.8.12

- en: Two codes' conditions are matched on what they describe, not on the words they use: which side is live and which is grounded or clear, both sides, the operator between, any voltage or current band each states, and the nouns that name the equipment. The same condition written in another code's own words pairs up; two conditions that genuinely differ do not.
- ar: شروط الكودين بقت بتتقابل على اللي بوصفه مش على كلماتها: أنهي ناحية حية وأنهي مؤرضة أو فاضية، الناحيتين، الفني في النص، وأي نطاق جهد أو تيار بيقولوه، والأسماء اللي بتسمّي المعدة. نفس الشرط بكلام كود تاني بيتطابق، والشرطين المختلفين فعلاً مبيتطابقوش.
- en: Every match shows what it was matched on, in words a person can check: "one side against the other", "grounded parts opposite", "the same voltage band", and the nouns both used. A pairing can be read and argued with instead of taken on trust.
- ar: كل مطابقة بتورّي اتطابقت على إيه بكلام يتقرا: «ناحية مقابل الناحية التانية»، «أجزاء مؤرضة في المقابل»، «نفس نطاق الجهد»، والكلمات المشتركة. تقدر تراجع المطابقة وتختلف معاها بدل ما تاخدها على الثقة.
- en: Nothing is matched on silence. When the configuration or the band does not agree, or a clause never says which situation it is in, the row stays unrated and the screen names the part it could not match instead of picking a cell.
- ar: مفيش مطابقة على السكوت. لما الحالة أو النطاق ميتفقوش، أو البند مبيقولش هو في أنهي حالة، السطر بيفضل مش متقارن والشاشة بتسمّي الجزء اللي مش قادرة تطابقه بدل ما تختار خلية.
- en: Values a clause was told to read from a table now appear in the row itself, each with its voltage band, its condition and its unit, so the number is there without opening the table block. The block stays for the notes and the citations.
- ar: القيم اللي البند اتقاله يقراها من جدول بقت بتظهر في السطر نفسه، كل واحدة بنطاق الجهد والشرط والوحدة، فالرقم موجود من غير ما تفتح بلوك الجدول. والبلوك فضل للحواشي والمراجع.
- en: Measured on the OSHA pair: the six like conditions across Table K-1 and Table S-1 still pair ((a)=A, (b)=B, (c)=C) and still agree in feet. A paraphrase of the same condition in other words now matches, and a genuinely different band or a different side does not. What it still cannot do: a condition that describes a situation none of the table's conditions names stays unrated, a clause that never says its configuration is given no column, and tables whose columns print no condition line are read for rows and notes but not compared condition by condition.
- ar: بالقياس على زوج OSHA: الست شروط المتشابهة بين Table K-1 وTable S-1 لسه بتتطابق ((a)=A و(b)=B و(c)=C) ولسه متطابقة بالقدم. وإعادة صياغة نفس الشرط بكلام تاني بقت تتطابق، والنطاق المختلف فعلاً أو الناحية المختلفة مبيتطابقوش. واللي لسه مش قادر عليه: شرط بيوصف حالة مفيش شرط في الجدول بيسميها بيفضل مش متقارن، والبند اللي مبيقولش حالته مفيش عمود بيتختار له، والجداول اللي أعمدةها مفيهاش سطر شروط بتتقري صفوفها وحواشيها بس مش بتتقارن شرط بشرط.

## 0.8.11

- en: A clause that says "not less than indicated in Table K-1" now shows the numbers that apply to it, beside it: the table's own rows, the conditions printed over its columns, the unit each cell was printed in, and the table's notes kept with it. The rows carried are the ones the clause's own scope covers.
- ar: البند اللي بيقول «مش أقل من اللي في جدول K-1» بقى بيورّي الأرقام اللي تخصه جنبه: صفوف الجدول نفسه، والشروط المطبوعة فوق الأعمدة، ووحدة كل خلية زي ما اطبعت، وحواشي الجدول معاه. والصفوف اللي بتتنقل هي اللي نطاق البند نفسه بيغطيها.
- en: Two codes' tables are compared only where the row and the condition are the same. A condition is paired by the words of its own definition, never by its letter, and a condition counts as stated only when every word of its definition is in the clause.
- ar: جدولين الكودين بيتقارنوا بس لما الصف والشرط يبقوا نفس الحاجة. والشرط بيتطابق بكلام تعريفه مش بحرفه، والشرط بيتحسب مذكور بس لما كل كلمة في تعريفه تبقى موجودة في البند.
- en: Where the comparison cannot be made, the row says so instead of guessing: a clause that states no voltage carries every row of its table and says the rows came from the table; a row whose tables agree but whose clauses never say which condition applies stays "nothing to compare", and the screen says why.
- ar: اللي مش ممكن يتقارن، السطر بيقول كده بدل ما يخمّن: البند اللي مبيقولش جهد بينقل كل صفوف جدوله وبيقول إن الصفوف جاية من الجدول؛ والسطر اللي جدوليه متطابقين بس مفيش بند فيهم بيقول تحت أنهي شرط بيفضل «مفيش حاجة تتقارن»، والشاشة بتقول السبب.
- en: A unit conversion is never a value: it is marked as a units note under the table and never appears in a clause's body. A caption with no table under it is text, so the library no longer holds two tables with the same number.
- ar: تحويل الوحدة عمره ما بتبقى قيمة: بيتعلّم كحاشية وحدات تحت الجدول وعمره ما بيظهر في جسم بند. والعنوان اللي مفيش تحته جدول بقى نص، فالمكتبة مبقاش فيها جدولين بنفس الرقم.
- en: Measured on the OSHA pair: 1926.403(i)(1)(i) against 1910.303(g)(1)(i), the six like conditions across Table K-1 and Table S-1 state the same distances in feet (3/3/3 ft at 0-150 V, 3/3½/4 ft against 3.0/3.5/4.0 ft at 151-600 V). What it still cannot do: a clause that paraphrases a condition reads as no condition stated, table cells are not yet carried into rows for tables that print no condition line, and page numbers are mine.
- ar: بالقياس على زوج OSHA: 1926.403(i)(1)(i) مع 1910.303(g)(1)(i)، الست شروط المتشابهة بين Table K-1 وTable S-1 بتقول نفس المسافات بالقدم (٣/٣/٣ قدم عند ٠-١٥٠ فولت، و٣/٣½/٤ قدم مقابل ٣.٠/٣.٥/٤.٠ قدم عند ١٥١-٦٠٠ فولت). اللي لسه مش قادر عليه: البند اللي بيعيد صياغة الشرط بيتقري كإنه مذكرش شرط، وخلايا الجداول لسه مش بتتنقل للسطور في الجداول اللي مفيهاش سطر شروط، وأرقام الصفحات بتاعتي.

## 0.8.10

- en: Both codes are named at the top of the comparison and each side is switched from there, so a different pair is one click away without leaving the screen.
- ar: الكودين بقوا مكتوبين فوق في المقارنة وكل ناحية بتتبدل من هناك، فتقدر تجيب زوج تاني بضغطة من غير ما تسيب الشاشة.
- en: Every row is filed under the aspects it speaks to: distances and dimensions, values and numbers, scope and application, definitions, protection and coordination, tables. A row can sit in more than one, and a length puts a row in dimensions on its own while any other stated quantity puts it in values.
- ar: كل سطر بيتصنّف تحت الجوانب اللي بيتكلم فيها: مسافات وأبعاد، قيم وأرقام، نطاق التطبيق، تعريفات، حماية وتنسيق، جداول. والسطر ممكن يكون في أكتر من جانب، والطول لوحده بيحطه في الأبعاد وأي كمية تانية بتحطه في القيم.
- en: A facet strip under the two codes shows, for each aspect, how many of its rows differ and how many rows it holds, and narrows the screen to that aspect.
- ar: شريط جوانب تحت الكودين بيقول لكل جانب كام سطر بيختلف وكام سطر فيه، وبيقلّل الشاشة على الجانب ده.
- en: A row with nothing comparable on one side is never counted as agreement in any aspect, and the counts are computed from the rows themselves, so a facet can never claim more than the rows show.
- ar: السطر اللي مفيش فيه حاجة تتقارن على ناحية عمره ما بيتحسب اتفاق في أي جانب، والأرقام محسوبة من السطور نفسها، فالجانب عمره ما بيدّعي أكتر من اللي السطور بتقوله.
- en: Limits: a row is still one work area, so it mixes several clauses and often lands in four or five aspects at once. The broad aspects look crowded until rows get finer. Tables was one row on the OSHA pair.
- ar: الحدود: السطر لسه على مستوى المجال، فبيخلط بنود كتير وبيقع في أربع أو خمس جوانب مرة واحدة، والجوانب الواسعة هتبان مليانة لحد ما السطور تبقى أدق. جانب الجداول كان سطر واحد على زوج OSHA.

## 0.8.9

- en: The parser reads the numbering real codes use: a number on its own line, a number followed by a long sentence instead of a short title, and sub-items in letters, numbers and roman numerals. The two OSHA sections that produced zero clauses now produce 51 and 126.
- ar: القارئ بقى يفهم الترقيم اللي الكودات الحقيقية بتستخدمه: رقم لوحده في سطر، أو رقم وراه جملة طويلة مش عنوان قصير، وبنود فرعية بحروف وأرقام وأرقام رومانية. البندين بتوع OSHA اللي ماكانوش بيدّوا ولا بند بقوا ٥١ و١٢٦ بند.
- en: Tables are findings of their own: caption, rows and footnotes stay with the table instead of being poured into the clause above it, and the table cites back to its own page. Table K-1 and Table S-1 now exist as tables.
- ar: الجداول بقت بنود لوحدها: عنوانها وصفوفها وحواشيها بتفضل معاها بدل ما تتكب في البند اللي فوقها، والجدول بيرجع لصفحته. Table K-1 وTable S-1 بقوا موجودين كجداول.
- en: Text that cannot be attributed to a numbered block is its own unplaced block with its page, so the clause above it keeps its real body.
- ar: أي نص مينفعش ينتسب لبند مرقّم بقى بلوك لوحده مش متصنّف وبصفحته، فالبند اللي فوقه بيفضل بجسمه الحقيقي.
- en: A unit conversion or a note is never read as a requirement value: "one foot = 0.3048m" no longer appears as a clearance.
- ar: تحويل وحدة أو حاشية عمره ما يتقرا كقيمة مطلوبة: "one foot = 0.3048m" مبقاش يظهر كمسافة.
- en: A row where one code states numbers and the other states none is marked "nothing to compare" instead of "they agree", and a document that could not be read as a code is named on the comparison screen instead of "nothing to line up".
- ar: السطر اللي كود فيه بيقول أرقام والتاني مبيقولش بقى مكتوب فيه "مفيش حاجة تتقارن" بدل "متفقين"، والمستند اللي مقريش ككود بيتسمى في شاشة المقارنة بدل "مفيش حاجة تتصف".
- en: Measured on two real OSHA sections: 1926.403(i)(1)(i) and 1910.303(g)(1)(i) now meet in one row as possible matches, both tables exist, and every citation resolves to its clause, page and printed page. What is still coarse: one row per work area mixes several clauses, table cells are not yet carried into the row as values, and one table caption is duplicated.
- ar: بالقياس على بندين OSHA حقيقيين: 1926.403(i)(1)(i) و1910.303(g)(1)(i) بقوا في سطر واحد كمطابقة محتملة، والجدولين موجودين، وكل مرجع بيرجع لبنده وصفحته ورقم الصفحة المطبوع. اللي لسه خشن: السطر بيتجمع على مستوى المجال فبيخلط بنود كتير، وخلايا الجداول لسه مش بتتنقل للسطر كقيم، وعنوان جدول واحد مكرر.

## 0.8.8

- en: Pick ten files or one: they all go into a queue and are indexed one after another, with a row for each file instead of one progress line for the lot.
- ar: اختار عشر ملفات أو ملف واحد: كلهم بيدخلوا طابور وبيتفهروس واحد ورا التاني، وكل ملف ليه سطره بدل سطر تقدّم واحد للكل.
- en: Every row has a real progress bar: which stage it is in (reading the pages, indexing the clauses), pages read of the total, clauses written, and OCR pages. A stage with nothing countable shows a moving bar instead of a made-up percentage.
- ar: كل سطر فيه شريط تقدّم حقيقي: هو في أنهي مرحلة (بيقرا الصفحات، بيفهرس البنود)، وكام صفحة من الإجمالي، وكام بند اتكتب، وكام صفحة OCR. والمرحلة اللي مفيهاش عدّ بتعرض شريط متحرك بدل نسبة مزيفة.
- en: Indexing runs outside the request, so the app stays usable: search, open a clause and run a comparison while files are still indexing, and a clause is searchable as soon as its batch is committed.
- ar: الفهرسة بقت برة الطلب، فالبرنامج يفضل شغال: ابحث وافتح بند واعمل مقارنة والملفات لسه بتتفهرس، والبند بيبقى قابل للبحث أول ما دفعته تتكتب.
- en: A file that fails does not stop the queue: its row says why, in your language, and has its own retry that re-runs that file alone.
- ar: الملف اللي بيفشل مبيقفش الطابور: سطره بيقول السبب بلغتك، وفيه زرار "حاول تاني" بيعيد الملف ده لوحده.
- en: The queue lives in the program, not the page, so a refresh during a long index shows the same rows and the same progress instead of looking dead.
- ar: الطابور عايش في البرنامج مش في الصفحة، فلو عملت تحديث للصفحة وهو بيفهرس هتلاقي نفس السطور ونفس التقدّم، مش شاشة ميتة.
- en: Measured on ten files of sixty pages each: 1.82s through the queue against 2.04s for the old one-request-per-file path, and the screen stays usable throughout.
- ar: بالقياس على عشر ملفات، كل واحد ٦٠ صفحة: ١.٨٢ ثانية بالطابور مقابل ٢.٠٤ ثانية للطريقة القديمة (طلب لكل ملف)، والشاشة بتفضل شغالة طول الوقت.

## 0.8.7

- en: The library now opens in WAL mode with a 30-second wait, set in the one place every connection is created, so a write that finds the library busy waits its turn instead of failing after five seconds with "database is locked".
- ar: المكتبة بقت بتفتح بنظام WAL وباستنى ٣٠ ثانية، ومظبوطة في المكان الوحيد اللي كل اتصال بيتعمل فيه، فأي كتابة تلاقي المكتبة مشغولة تستنى دورها بدل ما تفشل بعد ٥ ثواني بـ "database is locked".
- en: One writer at a time inside the program: threads queue before they write, so the app's own requests cannot collide with each other.
- ar: كاتب واحد بس في المرة جوه البرنامج: الخيوط بتصطف قبل ما تكتب، فطلبات البرنامج نفسها مش بتتصادم مع بعض.
- en: An upload commits every few pages instead of holding one transaction for the whole document, so the library stays writable and searchable while a 900-page code indexes. A document appears at once with status "indexing" and becomes "indexed" at the end; a failure leaves it marked instead of looking complete, and re-uploading the same file indexes it again instead of calling it a duplicate.
- ar: الرفع بقى بيكتب كل كام صفحة بدل ما يمسك معاملة واحدة للمستند كله، فالمكتبة تفضل قابلة للكتابة والبحث وهو بيفهرس كود ٩٠٠ صفحة. المستند بيظهر على طول بحالة "بيفهرس" وبيبقى "متفهرس" في الآخر؛ ولو فشل بيفضل متعلّم مش شكله كامل، ولو رفعت نفس الملف تاني بيفهرسه من جديد بدل ما يقولك مكرر.
- en: One copy of the program at a time: a second copy says plainly, in Arabic and English, that the program is already running, opens the window that has it, and never opens a second writer on the same library.
- ar: نسخة واحدة من البرنامج في المرة: النسخة التانية بتقول بالعربي والإنجليزي إن البرنامج شغال بالفعل، وتفتحلك الشاشة اللي فيها البرنامج، وعمرها ما بتفتح كاتب تاني على نفس المكتبة.
- en: If the library is still busy, the upload says so in your language with the wait and what to do next, and never shows you a raw OperationalError.
- ar: لو المكتبة فضلت مشغولة، الرفع بيقولك بلغتك مدة الانتظار واللي تعمله بعده، وعمره ما بيوريك OperationalError خام.

## 0.8.6

- en: A one-sided row no longer claims the other code is silent. It reads "No matching indexed clause found" and names the code whose library has no match, because that is all the search established: the index found no matching clause, not that the requirement is absent from the code.
- ar: السطر اللي من ناحية واحدة مبقاش يقول إن الكود التاني ساكت. بقى مكتوب فيه "مفيش بند مطابق في المكتبة" وبيسمّي الكود اللي مكتبته مفيهاش مطابق، لأن ده كل اللي البحث أثبته: الفهرس ملقاش بند مطابق، مش إن الطلب مش موجود في الكود.
- en: Rows where both codes have clauses now say "Possible matches, verify scope and exceptions at the cited pages", because sharing a taxonomy row makes a pairing a candidate, not a settled one.
- ar: السطور اللي الكودين فيهم عندهم بنود بقت تقول "مطابقة محتملة — راجع النطاق والاستثناءات في الصفحات المذكورة"، لأن مشاركة السطر في الخريطة بتخلي المطابقة مرشحة، مش محسومة.
- en: Values and citations are unchanged: every value exactly as the code printed it, no conversion, no inference.
- ar: القيم والمراجع زي ما هي: كل قيمة زي ما الكود طبعها، من غير تحويل ومن غير استنتاج.
- en: A clause the taxonomy could not place is still listed under "Not compared" with its citation, and a new test proves it never turns into a one-sided row that reads like a missing requirement.
- ar: البند اللي الخريطة معرفتش تصنفه لسه بيتسجل تحت "مش داخل المقارنة" بمرجعه، وفيه اختبار جديد بيثبت إنه مستحيل يتحول لسطر من ناحية واحدة يتقري كأن الطلب ناقص.
- en: This corrects 0.8.5, which worded a one-sided row as the other code not covering the requirement. The engine never established that, and the same test run already had an unplaced clause and coarse grouping.
- ar: ده تصحيح لـ 0.8.5، اللي كان بيكتب السطر من ناحية واحدة كأن الكود التاني مش مغطي الطلب. المحرك عمره ما أثبت ده، ونفس التشغيل كان فيه بند مش متصنف وتجميع خشن.

## 0.8.5

- en: The comparison is now an alignment, not a search. Every clause is filed under its work area and, where the map supports it, its subtopic; two codes meet in a row because they answer the same requirement, not because they share a word.
- ar: المقارنة بقت صفّ حقيقي مش بحث. كل بند بيتصنف تحت مجاله، وتحت موضوعه لو الخريطة تدعم ده؛ والكودين بيتقابلوا في سطر واحد لأنهم بيجاوبوا على نفس الطلب، مش لأن في كلمة مشتركة.
- en: Each row says what both codes require with its own citation and page, where they differ with the value and the unit each code states, and where one code has a clause and no matching clause was found in the other, as a one-sided row rather than an omission.
- ar: كل سطر بيقول اللي بيقوله الكودين، كل واحد بمرجعه وصفحته، وفين بيختلفوا بالقيمة والوحدة اللي كل كود قالها، وفين في كود عنده بند ومفيش بند مطابق في مكتبة التاني — كسطر من ناحية واحدة باين، مش سكوت.
- en: Values are compared inside their unit family, so 900 mm against 1.0 m is a real difference and both are shown as the codes wrote them. A clause that names no area is listed as not compared instead of being paired with something that only looks similar.
- ar: القيم بتتقارن جوه عيلة الوحدة، فـ 900 مم قصاد 1.0 م فرق حقيقي والاتنين بيتعرضوا زي ما الكود كتبهم. وأي بند مش متصنف بيتسجل "مش داخل المقارنة" بدل ما يتقارن بحاجة شبهه بالشكل.
- en: With fewer than two codes the screen says a comparison needs a second code and offers the upload, instead of showing an empty table.
- ar: لو في كود واحد بس، الشاشة بتقول إن المقارنة محتاجة كود تاني وبتديك الرفع، بدل ما تعرض جدول فاضي.

## 0.8.4

- en: The live check now reads version.json out of the repository itself (the GitHub API) before the raw file. GitHub's raw file can keep handing back the previous version for minutes after a publish, even to a request carrying a fresh timestamp, so a screen that had just checked could look stale; the API answer cannot. If the API is unreachable or rate limited, the check falls back to the raw file.
- ar: الفحص بقى بيقرا version.json من الريبو نفسه (عن طريق GitHub API) قبل الملف الخام. الملف الخام عند جيتهب ممكن يفضل يدي النسخة القديمة دقايق بعد النشر، حتى لو الطلب عليه توقيت جديد، فكان ممكن تشوف شاشة لسه فاحصة وتفتكرها قديمة؛ إجابة الـ API مش كده. ولو الـ API مش متاح أو وصل لحد الطلبات، بيرجع للملف الخام.

## 0.8.3

- en: A new screen, «Open on your phone»: one switch that opens the app on your own Wi-Fi, so it opens on your phone with the library as it is. It shows the address to type and a QR code the phone camera can read, and the code is drawn inside the app, so it works with no internet.
- ar: شاشة جديدة «افتح على الموبايل»: مفتاح واحد بيفتح البرنامج على الواي فاي بتاعك، فيفتح على موبايلك ومكتبتك زي ما هي. بتوريك العنوان اللي تكتبه وكود QR تقراه كاميرا الموبايل، والكود بيترسم جوه البرنامج، فشغال من غير نت.
- en: The switch is off every time the program starts, and turning it off closes the door at once. While it is on, anyone on the same Wi-Fi can open the app and read the library, and the screen says so before you turn it on.
- ar: المفتاح مقفول كل ما البرنامج يفتح، ولما تقفله الباب بيتقفل في نفس اللحظة. وطول ما هو مفتوح، أي حد على نفس الواي فاي يقدر يفتح البرنامج ويقرا المكتبة، والشاشة بتقولك ده قبل ما تفتحه.
- en: Every address the machine answers on is listed, the Wi-Fi one first, and the screen explains what Windows will ask about the firewall the first time.
- ar: كل عنوان الجهاز بيجاوب عليه بيتعرض، وبتاع الواي فاي الأول، والشاشة بتشرح ويندوز هيسألك إيه على الفايروول أول مرة.

## 0.8.2

- en: Opening this screen, or pressing its "Check again" button, now asks the repository live every time, with a timestamped request that no cache can answer. The newest release appears at the top with its notes and the update button, without restarting the app.
- ar: فتح الشاشة دي، أو دوس "افحص تاني"، بقى بيسأل الريبو من جديد كل مرة، بطلب عليه توقيت محدش يقدر يرد عليه من الكاش. وآخر إصدار بيظهر فوق بلاحظاته وزرار التحديث، من غير ما تقفل البرنامج وتفتحه.
- en: A small line under the header says when the check ran, so a stale screen cannot pass for a live one. If the check fails, the screen still opens from the file inside the app, says the check did not come through, and offers a retry.
- ar: سطر صغير تحت العنوان بيقول آخر فحص كان الساعة كام، فمستحيل تشوف شاشة قديمة وتفتكرها جديدة. ولو الفحص ماجاش، الشاشة بتفتح من الملف اللي جوه البرنامج، وتقول إن الفحص ماجاش، وتديك زرار تحاول تاني.
- en: The update button downloads, installs and restarts by itself, and the app comes back on the new version with this screen open. No zip to download and no download page to open, ever again.
- ar: زرار التحديث بينزّل ويسطّب ويعيد التشغيل لوحده، والبرنامج بيرجع على النسخة الجديدة والشاشة دي مفتوحة. مفيش zip تنزّله ولا صفحة تحميل تفتحها تاني.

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
