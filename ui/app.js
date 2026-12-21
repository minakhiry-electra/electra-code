/* ELECTRA CODE — the local app. Vanilla JS, no build step, two languages. */
const state = {
  view: 'dashboard', query: '', results: [], documents: [], stats: {},
  systems: [], system: null, savedKind: '', answer: null, asking: false,
  compare: null, cmpMode: 'columns', cmpLeft: null, cmpRight: null,
  cmpAspect: null,
  lang: (localStorage.getItem('electra-lang') === 'ar') ? 'ar' : 'en',
};

const $ = (sel) => document.querySelector(sel);
const el = (tag, cls, html) => {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (html !== undefined) node.innerHTML = html;
  return node;
};
const esc = (text) => String(text == null ? '' : text)
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  .replace(/"/g, '&quot;');

/* --------------------------------------------------------------- language */
const STRINGS = {
  dashboard: ['Dashboard', 'الرئيسية'],
  dashboardLead: ['Everything indexed here came from a document you supplied. Every answer carries its document, edition, clause and page.',
    'كل حاجة هنا جاية من مستند انت اللي دخّلته. وكل إجابة معاها المستند والنسخة والكلاوز ورقم الصفحة.'],
  documents: ['Documents', 'المستندات'],
  indexedPdfs: ['indexed PDFs', 'ملفات PDF مفهرسة'],
  clauses: ['Clauses', 'الكلاوز'],
  clauseUnit: ['headings, tables, figures', 'عناوين وجداول وأشكال'],
  inASystem: ['In an area', 'داخل نظام'],
  filedBy: ['filed by electrical system', 'مصنّف حسب النظام'],
  saved: ['Saved', 'المحفوظات'],
  starsNotes: ['stars, highlights, notes', 'نجوم وهايلايت ونوت'],
  electricalSystems: ['Electrical systems', 'الأنظمة الكهربائية'],
  systemsEmpty: ['Areas fill in as soon as a document is indexed. Fire alarm, pumps, generators, lighting and the rest each get their own section.',
    'الأنظمة بتتعبى أول ما تفهرس مستند. الإنذار والمضخات والمولدات والإضاءة وكل حاجة ليها قسم لوحدها.'],
  library: ['Library', 'المكتبة'],
  noDocs: ['No documents yet. Upload a code PDF you own, and it becomes searchable in a few seconds.',
    'مفيش مستندات لسه. ارفع كود PDF تملكه وهيبقى قابل للبحث في ثواني.'],
  askBand: ['Ask ELECTRA AI — answers only from your own documents, with the page',
    'اسأل ELECTRA AI — بيجاوب من مستنداتك بس، ومعاه الصفحة'],
  systemsTitle: ['Electrical Systems', 'الأنظمة الكهربائية'],
  systemsLead: ['The work areas of a technical office, in the order a project runs. Clauses are filed under the areas they actually name; an area with no clauses yet is a work area the library does not cover, not an error.',
    'مناطق الشغل في المكتب الفني، بترتيب ما المشروع بيمشي. الكلاوز بتنزل في المنطقة اللي بتذكرها بالنص، والمنطقة اللي لسه مفيهاش كلاوز معناها إن المكتبة مش مغطياها، مش إن فيه خطأ.'],
  noClausesYet: ['no clauses indexed yet', 'مفيش كلاوز مفهرسة لسه'],
  workArea: ['work area · not a clause system', 'منطقة شغل · مش نظام كلاوز'],
  allSystems: ['← All systems', '→ كل الأنظمة'],
  coversTitle: ['What this area covers', 'المنطقة دي بتغطي إيه'],
  questionsTitle: ['Questions engineers ask here', 'أسئلة المهندسين هنا'],
  questionsHint: ['These are prompts, not requirements. Each one asks ELECTRA AI, which answers only from your documents.',
    'دي أسئلة للبحث مش اشتراطات. كل واحد بيسأل ELECTRA AI، واللي بيجاوب من مستنداتك بس.'],
  noClauseHere: ['No clause in this library belongs to this area yet. Upload the code that covers it, and the clauses file themselves.',
    'مفيش كلاوز في المكتبة تابعة للمنطقة دي لسه. ارفع الكود اللي بيغطيها والكلاوز هتنزل لوحدها.'],
  deliveryArea: ['This is a delivery area, not a system a clause can be filed under. It is here so the map of the work is complete.',
    'دي منطقة تسليم، مش نظام تنزل فيه كلاوز. موجودة عشان خريطة الشغل تبقى كاملة.'],
  askInside: ['Ask ELECTRA AI inside ', 'اسأل ELECTRA AI جوه '],
  checksTitle: ['What a technical office checks here', 'اللي المكتب الفني بيتأكد منه هنا'],
  checksHint: ['These are the questions an engineer confirms on a real project. They are not code requirements and they carry no clause: the requirement itself still has to come from a document, with its page.',
    'دي الأسئلة اللي المهندس بيتأكد منها في مشروع حقيقي. مش اشتراطات كود وملهاش كلاوز: الاشتراط نفسه لازم ييجي من مستند ورقم صفحة.'],
  searchTitle: ['Global Search', 'البحث الشامل'],
  searchLead: ['Ask in English or Arabic, or type a clause number such as 210.52. ', 'اسأل بالعربي أو الإنجليزي، أو اكتب رقم كلاوز زي 210.52. '],
  docsInScope: ['document(s) in scope', 'مستند في النطاق'],
  noDocsScope: ['no documents indexed yet', 'مفيش مستندات مفهرسة لسه'],
  searchEmpty: ['Type a requirement above and press Enter.', 'اكتب الاشتراط فوق ودوس Enter.'],
  searching: ['Searching…', 'بيدور…'],
  noHits: ['No verified requirement found in the currently available documents. Nothing is invented to fill the gap.',
    'مفيش اشتراط موثّق في المستندات المتاحة حالياً. ومفيش حاجة اتألفت عشان تتملى الفجوة.'],
  searchFailed: ['Search failed: ', 'البحث فشل: '],
  libraryTitle: ['Code Library', 'مكتبة الأكواد'],
  libraryLead: ['Each document keeps its own edition and status. A newer edition never overwrites an older one.',
    'كل مستند محتفظ بنسخته وحالته. النسخة الأحدث مش بتمسح الأقدم.'],
  libraryEmpty: ['Nothing here yet. Use “Upload code” to add a PDF.', 'مفيش حاجة هنا لسه. استخدم "Upload code" عشان تضيف PDF.'],
  remove: ['Remove', 'حذف'],
  removeConfirm: ['Remove this document and its index?', 'أحذف المستند ده وفهرسته؟'],
  columns: ['Columns', 'أعمدة'],
  table: ['Table', 'جدول'],
  differences: ['Differences', 'الفروق'],
  pages: ['Page images', 'صور الصفحات'],
  compareTitle: ['Comparison', 'المقارنة'],
  compareLead: ['Every document is asked the same question. A column that says nothing is shown as saying nothing — silence is a result, not a gap to fill.',
    'كل مستند بيتسأل نفس السؤال. والعمود اللي مبيقولش حاجة بيظهر إنه مبيقولش حاجة — السكوت نتيجة، مش فجوة تتملى.'],
  compareEmpty: ['Type a requirement above, then press Compare.', 'اكتب الاشتراط فوق وبعدين دوس Compare.'],
  comparing: ['Comparing…', 'بيقارن…'],
  compareFailed: ['Comparison failed: ', 'المقارنة فشلت: '],
  noDocsCompare: ['No documents to compare yet.', 'مفيش مستندات تتحاك عليها لسه.'],
  exportImage: ['Export as image', 'صدّرها صورة'],
  saveComparison: ['Save comparison', 'احفظ المقارنة'],
  notFoundInDoc: ['No verified requirement found for this question in this document.',
    'مفيش اشتراط موثّق للسؤال ده في المستند ده.'],
  addressed: ['document(s) address this', 'مستند بيجاوب على السؤال'],
  sayNothing: ['document(s) say nothing on it', 'مستند مبيقولش حاجة'],
  docCol: ['Document', 'المستند'],
  clauseCol: ['Clause', 'الكلاوز'],
  saysCol: ['What it says', 'بيقول إيه'],
  numbersCol: ['Numbers in it', 'الأرقام فيه'],
  pageCol: ['Page', 'الصفحة'],
  unitCol: ['Unit', 'الوحدة'],
  disagreeTitle: ['Where the numbers disagree', 'الأرقام اللي بتختلف'],
  noDiff: ['No numeric difference was found between the documents for this question. The numbers each document states are shown in the Table view.',
    'مفيش فرق رقمي بين المستندات في السؤال ده. الأرقام اللي كل مستند بيذكرها موجودة في عرض الجدول.'],
  diffHint: ['Each row is one unit of measure. A blank cell means that document does not state a value in that unit. Nothing is converted or averaged.',
    'كل صف وحدة قياس. الخانة الفاضية معناها إن المستند ده مش بيذكر رقم بالوحدة دي. ومفيش أي تحويل أو متوسطات.'],
  silentTitle: ['Documents that say nothing on it', 'مستندات مبيقولش حاجة'],
  silentHint: ['That is a finding in itself: this document does not answer the question as asked. It does not mean the requirement is absent from the code.',
    'دي نتيجة في حد ذاتها: المستند مش بيجاوب على السؤال بالشكل ده. مش معناها إن الاشتراط مش موجود في الكود.'],
  savedTitle: ['Saved References', 'المحفوظات'],
  savedLead: ['Stars, highlights, notes and screenshots, each with the clause and page it came from. Open any of them and you are back at the source.',
    'نجوم وهايلايت ونوت وسكرين شوت، كل واحد معاه الكلاوز والصفحة اللي جاي منها. افتح أي واحد وترجع للمصدر.'],
  savedEmpty: ['Nothing saved here yet. Open a result and press ★, or select words and press Highlight.',
    'مفيش محفوظات لسه. افتح نتيجة ودوس ★، أو ظلّل كلام ودوس Highlight.'],
  tabAll: ['All', 'الكل'],
  tabStar: ['Starred', 'النجوم'],
  tabHighlight: ['Highlights', 'الهايلايت'],
  tabNote: ['Notes', 'النوت'],
  tabScreenshot: ['Screenshots', 'السكرين شوت'],
  open: ['Open', 'افتح'],
  image: ['Image', 'الصورة'],
  readingLibrary: ['Reading the library…', 'بيقرا المكتبة…'],
  aiFailed: ['ELECTRA AI could not answer: ', 'ELECTRA AI معرفش يجاوب: '],
  requirementTable: ['Requirement table (image)', 'جدول الاشتراطات (صورة)'],
  checklistTable: ['Design checklist (image)', 'Checklist التصميم (صورة)'],
  checklistTitle: ['Design checklist', 'Checklist التصميم'],
  checklistHint: ['Built only from clauses that use mandatory language. Each line keeps its clause and page.',
    'مبني بس من الكلاوز اللي فيها لغة إلزامية. وكل سطر معاه كلاوزه وصفحته.'],
  docsUsed: ['Documents used', 'المستندات المستخدمة'],
  docsUsedHint: ['Every line above was taken from these documents. Nothing was generated from outside them.',
    'كل سطر فوق مأخوذ من المستندات دي. ومفيش حاجة اتولدت من براها.'],
  noVideo: ['No video or external reference attached to this document.', 'مفيش فيديو أو مرجع خارجي مرفق بالمستند ده.'],
  star: ['★ Star', '★ نجمة'],
  starred: ['★ Saved', '★ محفوظ'],
  noteBtn: ['Note', 'نوت'],
  screenshotBtn: ['Screenshot', 'سكرين شوت'],
  openPage: ['Open page', 'افتح الصفحة'],
  savedMark: ['Saved ✓', 'اتحفظ ✓'],
  failedMark: ['failed', 'فشل'],
  docLabel: ['Document', 'المستند'],
  codeLabel: ['Code', 'الكود'],
  clauseLabel: ['Clause', 'الكلاوز'],
  printedPage: ['Printed page', 'الصفحة المطبوعة'],
  notPrinted: ['not printed', 'مش مطبوعة'],
  pdfPage: ['PDF page', 'صفحة PDF'],
  publisher: ['Publisher', 'الناشر'],
  confidence: ['Confidence', 'درجة الثقة'],
  access: ['Access', 'الصلاحية'],
  source: ['Source', 'المصدر'],
  loading: ['loading…', 'بيحمّل…'],
  clauseFailed: ['Could not load this clause: ', 'مش قادر أحمّل الكلاوز: '],
  noteHeading: ['Note', 'نوت'],
  notePlaceholder: ['What is this clause for? The project, the decision, what to check on site…',
    'الكلاوز ده ليه إيه؟ المشروع، القرار، اللي تتأكد منه في الموقع…'],
  noteHint: ['Saved with its clause and page, so you can come back to it any time.', 'بيتحفظ مع كلاوزه وصفحته، فترجع له في أي وقت.'],
  saveNote: ['Save note', 'احفظ النوت'],
  ask: ['Ask', 'اسأل'],
  aiPlaceholder: ['e.g. clearance in front of a panelboard, or 210.52', 'مثال: مسافة الأمان قدام لوحة، أو 210.52'],
  aiSub: ['answers only from the documents in this library', 'بيجاوب من مستندات المكتبة دي بس'],
  aiIntro: ['Ask about a requirement, a clearance, a clause, an equipment rule. Every line of the answer is the code\'s own wording, with its page.',
    'اسأل عن اشتراط، مسافة، كلاوز، قاعدة معدة. كل سطر في الإجابة هو نص الكود نفسه، ومعاه صفحته.'],
  aiIntroHint: ['If nothing in the library covers the question, ELECTRA AI says so instead of guessing.',
    'ولو مفيش حاجة في المكتبة بتغطي السؤال، ELECTRA AI بيقول كده بدل ما يخمّن.'],
  refusalNote: ['Nothing was invented to fill the gap. Upload the code this requirement lives in, and the answer appears with its page.',
    'مفيش حاجة اتألفت عشان تتملى الفجوة. ارفع الكود اللي فيه الاشتراط ده، والإجابة هتظهر مع صفحتها.'],
  requirementWord: ['requirement', 'اشتراط'],
  requirementsWord: ['requirements', 'اشتراطات'],
  mandatoryWord: ['mandatory', 'إلزامي'],
  recommendationWord: ['recommendation', 'توصية'],
  notesWord: ['notes', 'ملاحظات'],
  levelMandatory: ['Mandatory requirement', 'اشتراط إلزامي'],
  levelRecommendation: ['Recommendation', 'توصية'],
  levelNote: ['Informative note', 'ملاحظة إعلامية'],
  levelDefinition: ['Definition', 'تعريف'],
  levelStatement: ['Statement', 'جملة'],
  olderEdition: ['older edition — latest indexed is ', 'نسخة أقدم — الأحدث المفهرسة '],
  unknownQuestion: ['Ask a question to get an answer.', 'اسأل سؤال عشان تاخد إجابة.'],
  langButton: ['عربي', 'English'],
  figureWord: ['Figure', 'شكل'],
  chooseFileFirst: ['Choose at least one PDF first.', 'اختار PDF واحد على الأقل الأول.'],
  indexedCount: ['Indexed', 'اتفهرس'],
  uploadResults: ['What happened', 'اللي حصل'],
  retryFailed: ['Retry the failed ones', 'حاول تاني في اللي فشل'],
  ocrDone: ['read by OCR from a scan', 'اتقرا بـ OCR لأنه سكان'],
  guessedNote: ['metadata read from the file', 'البيانات اتقرت من الملف'],
  duplicateNote: ['already in the library', 'موجود في المكتبة أصلاً'],
  uploadingFile: ['Indexing', 'بيفهرس'],
  uploadFailed: ['did not index', 'ماتفهرسش'],
  updateAvailable: ['Update available', 'فيه تحديث'],
  updateApplying: ['Updating…', 'بيحدّث…'],
  updateRestarting: ['Restarting the app…', 'بيعيد التشغيل…'],
  updateFailed: ['The update did not go through: ', 'التحديث ماجاش: '],
  updateCurrent: ['Up to date', 'آخر نسخة'],
  ocrMissing: ['Tesseract is not installed, so scanned PDFs cannot be read. It is a free install, and the app uses it automatically once it is there.',
    'Tesseract مش متسطب، فملفات السكان مش هتتقرا. تنزيله مجاني، والبرنامج بيستخدمه لوحده أول ما يتسطب.'],
  readyToIndex: ['file(s) ready — press Upload and index.', 'ملف جاهز — دوس Upload and index.'],
  localOnly: ['local only', 'محلي بس'],
  serverDown: ['server not reachable', 'السيرفر مش متاح'],
  iosInstall: ['On iPhone or iPad: tap Share, then "Add to Home Screen". The app then opens full screen with its own icon.',
    'على الآيفون أو الآيباد: دوس Share وبعدين Add to Home Screen. التطبيق هيفتح بعدها full screen بأيقونته.'],
  uploadTitle: ['Add a code document', 'إضافة مستند كود'],
  uploadHint: ['Upload PDFs you own or your company is licensed for. Select as many at once as you like, or drop them on this window. Nothing is downloaded for you, and nothing leaves this machine.',
    'ارفع ملفات PDF تملكها أو شركتك مرخّصة لها. اختار كذا ملف مرة واحدة، أو ارميهم على الشباك. مفيش حاجة بتتحمل من عندنا، ومفيش حاجة بتخرج من الجهاز.'],
  filesLabel: ['Files', 'الملفات'],
  titleLabel: ['Title', 'العنوان'],
  codeNameLabel: ['Code name', 'اسم الكود'],
  editionLabel: ['Edition', 'النسخة'],
  publisherLabel: ['Publisher', 'الناشر'],
  yearLabel: ['Year', 'السنة'],
  languageLabel: ['Language', 'اللغة'],
  sourceUrlLabel: ['Official source URL', 'رابط المصدر الرسمي'],
  accessLabel: ['Access', 'الصلاحية'],
  confidenceLabel: ['Confidence', 'درجة الثقة'],
  uploadGo: ['Upload and index', 'ارفع وافهرس'],
  searchPlaceholder: ['Search any electrical requirement, code clause, equipment dimension, or design parameter…',
    'ابحث عن أي اشتراط كهربائي، كلاوز، مقاس معدة، أو بارامتر تصميم…'],
  compareBtn: ['Compare', 'قارن'],
  uploadBtn: ['Upload code', 'ارفع كود'],
  installBtn: ['Install app', 'ثبّت التطبيق'],
  navDashboard: ['Dashboard', 'الرئيسية'],
  navSearch: ['Global Search', 'البحث الشامل'],
  navSystems: ['Electrical Systems', 'الأنظمة الكهربائية'],
  navLibrary: ['Code Library', 'مكتبة الأكواد'],
  navCompare: ['Comparison', 'المقارنة'],
  navAi: ['ELECTRA AI', 'ELECTRA AI'],
  navSaved: ['Saved References', 'المحفوظات'],
  mobHome: ['Home', 'الرئيسية'],
  mobSearch: ['Search', 'بحث'],
  mobSystems: ['Systems', 'الأنظمة'],
  mobAi: ['AI', 'AI'],
  mobSaved: ['Saved', 'محفوظ'],
  brandSub: ['Standards Intelligence', 'ذكاء المعايير'],
  starTip: ['Star this clause', 'نجمة على الكلاوز'],
  highlightBtn: ['Highlight', 'تظليل'],
  widenedNote: ['No clause matched every word, so these are the clauses that match some of them. Check the wording before you rely on it.',
    'مفيش كلاوز طابق كل الكلمات، فدي الكلاوز اللي طابقت بعضها. راجع النص قبل ما تعتمد عليه.'],
  resultsCount: ['result(s)', 'نتيجة'],
  usageTitle: ['What you work with most', 'اللي بتشتغل عليه أكتر'],
  usageHint: ['Built from the clauses you open and the questions you ask. Nothing leaves this machine.',
    'مبني من الكلاوز اللي بتفتحها والأسئلة اللي بتسألها. ومفيش حاجة بتخرج من الجهاز.'],
  openedTimes: ['opened', 'مرة فتح'],
  searchesTitle: ['What you keep searching for', 'اللي بتدور عليه كتير'],
  usageEmpty: ['Nothing here yet. It fills up as you work, and it is what makes the search smarter for you.',
    'مفيش حاجة هنا لسه. بيتملى وانت شغال، وهو اللي بيخلي البحث أذكى ليك.'],
  highlightTip: ['Highlight the selected words', 'ظلّل الكلام المحدد'],
  noteTip: ['Write a note', 'اكتب نوت'],
  shotTip: ['Save a screenshot of this page', 'احفظ سكرين شوت للصفحة'],
  close: ['Close', 'إغلاق'],
  switchLanguage: ['Switch language', 'غيّر اللغة'],
  navWhatsNew: ["What's new", 'التحديثات'],
  mobNew: ['New', 'جديد'],
  whatsNewTitle: ["What's new", 'التحديثات'],
  whatsNewLead: ['Every version of ELECTRA CODE and what changed in it. This list ships inside the app, so it reads with no internet.',
    'كل نسخة من ELECTRA CODE واللي اتغير فيها. اللستة دي جوه البرنامج، فبتتقرا من غير نت.'],
  whatsNewCurrent: ['you are on this version', 'انت على النسخة دي'],
  whatsNewAvailable: ['available now', 'متاحة دلوقتي'],
  whatsNewEmpty: ['The changelog file is missing from this copy of the app.',
    'ملف التحديثات مش موجود في النسخة دي.'],
  whatsNewNotes: ['What this update says', 'اللي بيقوله التحديث'],
  updateNow: ['Update to ', 'حدّث لـ '],
  whatsNewChecking: ['Checking the repository…', 'بيفحص الريبو…'],
  whatsNewChecked: ['Checked at', 'آخر فحص'],
  whatsNewCheckFailed: ['The check did not come through — the network may be down. What you see below is the copy that ships inside the app.',
    'الفحص ماجاش — يمكن النت واقف. اللي تحت ده النسخة اللي جوه البرنامج.'],
  whatsNewRecheck: ['Check again', 'افحص تاني'],
  whatsNewSelfUpdate: ['The update button downloads, installs and restarts the app by itself. You never need a zip or a download page again.',
    'زرار التحديث بينزّل ويسطّب ويعيد تشغيل البرنامج لوحده. مش هتحتاج تنزّل zip ولا تفتح صفحة تحميل تاني.'],
  navPhone: ['Open on your phone', 'افتح على الموبايل'],
  cmpLeadAligned: ['Every requirement in your library, lined up by system and topic: what both codes say, where they differ, and where one code has a clause and no matching indexed clause was found in the other. A one-sided row is about the index, not a claim that the other code is silent.',
    'كل بند في مكتبتك، مصفوف بالمجال والموضوع: اللي بيقوله الكودين، وفين بيختلفوا، وفين في بند في كود ومفيش بند مطابق في مكتبة التاني. السطر اللي من ناحية واحدة كلامه عن الفهرس، مش حكم إن الكود التاني ساكت.'],
  cmpNeedsTwo: ['A comparison needs two codes. Upload a second document and this screen fills itself.',
    'المقارنة محتاجة كودين. ارفع مستند تاني والشاشة دي هتتعبى لوحدها.'],
  cmpNeedsTwoBtn: ['Upload a code', 'ارفع كود'],
  cmpCounts: ['requirements lined up', 'بند متصف'],
  cmpCountDiffer: ['differ', 'مختلف'],
  cmpCountGap: ['no match found', 'مفيش مطابق'],
  cmpGapCell: ['No matching clause in this code\'s library', 'مفيش بند مطابق في مكتبة الكود ده'],
  cmpDiffer: ['they differ', 'بيختلفوا'],
  cmpSame: ['they agree', 'متفقين'],
  cmpUnrated: ['nothing to compare', 'مفيش حاجة تتقارن'],
  cmpUnratedNote: ['One code states numbers here and the other states none, so this row is not agreement. Read both citations before deciding.',
    'كود فيهم بيقول أرقام هنا والتاني مبيقولش، فالسطر ده مش اتفاق. اقرا المرجعين قبل ما تقرر.'],
  cmpUnreadTitle: ['This document was not read as a code', 'المستند ده مقريش ككود'],
  cmpUnreadHint: ['The indexer looked for numbered clauses (a number on its own line, a number followed by a sentence, lettered and roman sub-items) and for tables. It found none in these documents, so the comparison cannot be made from them. The text is still searchable.',
    'الفهرس دوّر على بنود مرقّمة (رقم لوحده، أو رقم وراه جملة، وبنود بحروف وأرقام رومانية) وعلى الجداول. ملقاش حاجة في المستندات دي، فالمقارنة مش ممكنة منها. النص لسه قابل للبحث.'],
  cmpGap: ['No matching indexed clause found', 'مفيش بند مطابق في المكتبة'],
  cmpPossible: ['Possible matches, verify scope and exceptions at the cited pages',
    'مطابقة محتملة — راجع النطاق والاستثناءات في الصفحات المذكورة'],
  cmpGapNote: ['A one-sided row means no matching indexed clause was found in that code\'s library. It does not mean the code is silent on the requirement: check the cited pages of the code that has the clause, and the clauses under Not compared.',
    'السطر اللي من ناحية واحدة معناه إن مفيش بند مطابق اتلقى في مكتبة الكود التاني. مش معناه إن الكود ساكت عن الطلب: راجع الصفحات المذكورة للكود اللي عنده البند، والبنود اللي تحت "مش داخل المقارنة".'],
  cmpPickLeft: ['Code on the left', 'الكود الشمال'],
  cmpPickRight: ['Code on the right', 'الكود اليمين'],
  cmpPickSame: ['Both sides are the same code', 'الناحيتين نفس الكود'],
  cmpAspectAll: ['Every row', 'كل السطور'],
  cmpAspectHint: ['The first number on an aspect is how many of its rows differ, the second how many rows it holds. A row can sit in more than one aspect, and a row with nothing comparable on one side is never counted as agreement.',
    'الرقم على كل جانب هو عدد السطور اللي بتختلف فيه. السطر ممكن يكون في أكتر من جانب، والسطر اللي مفيش فيه حاجة تتقارن عمره ما بيتحسب اتفاق.'],
  cmpTableTitle: ['What the table says for this clause', 'الجدول بيقول إيه على البند ده'],
  cmpTableVia: ['cited through', 'عن طريق'],
  cmpTableScopeTable: ['This clause states no voltage, so every row of the table is shown. The rows come from the table, not from the clause.',
    'البند ده مبيقولش جهد، فكل صفوف الجدول معروضة. الصفوف جاية من الجدول مش من البند.'],
  cmpTableCondition: ['Condition stated in this clause', 'الشرط مذكور في البند'],
  cmpTableConditionNone: ['This clause does not say which condition it is under, so every condition is shown and none is picked.',
    'البند مبيقولش تحت أنهي شرط، فكل الشروط معروضة ومفيش شرط متختار.'],
  cmpTableNotes: ['Notes to the table', 'حواشي الجدول'],
  cmpTableUnitsNote: ['units note', 'حاشية وحدات'],
  cmpTableUnread: ['The table could not be read, so no cell is claimed.', 'الجدول مقريش، فمفيش خلية بتتدّعى.'],
  cmpTableAgree: ['Like conditions agree', 'الشروط المتشابهة متطابقة'],
  cmpTableDiffer: ['Like conditions differ', 'الشروط المتشابهة مختلفة'],
  cmpTableCount: ['of', 'من'],
  cmpTableMatchedOn: ['matched on', 'اتطابق على'],
  cmpTableValuesFrom: ['from the table', 'من الجدول'],
  cmpWhyConfiguration: ['this clause never says which situation it is in, so no column of the table is picked.', 'البند مبيقولش هو في أنهي حالة، فمفيش عمود من الجدول بيتختار.'],
  cmpWhyRange: ['the two state different bands, so nothing is compared.', 'الاتنين بيقولوا نطاقين مختلفين، فمفيش مقارنة.'],
  cmpWhyOtherSide: ['one says the opposite side is grounded, the other says it is clear.', 'واحد بيقول الناحية التانية مؤرضة والتاني بيقول فاضية.'],
  cmpWhyNouns: ['nothing the two name matches, so no cell is paired.', 'مفيش حاجة متطابقة في اللي الاتنين بيسمّوه، فمفيش خلية بتتقابل.'],
  cmpWhyNoRow: ['the clause states a voltage the table has no row for.', 'البند بيقول جهد مفيش له صف في الجدول.'],
  cmpWhyException: ['this condition carries an exception printed after it, and the other side does not, so nothing is picked.', 'الشرط ده وراه استثناء مطبوع، والناحية التانية مفيهاش، فمفيش حاجة بتتختار.'],
  cmpWhyExceptionsDiffer: ['the two print different exceptions, so nothing is picked.', 'الاتنين مطبوع عندهم استثناءات مختلفة، فمفيش حاجة بتتختار.'],
  cmpTableUnpaired: ['Conditions that could not be paired', 'شروط ماقدرتش أطابقها'],
  cmpTableUnpairedReason: ['Part of this row was never compared, so the row is not called anything.', 'جزء من السطر ده ماتقارنش، فالسطر مش بيتحسب حاجة.'],
  cmpTableReason: ['The two tables agree condition by condition, but neither clause says which condition it applies under, so this row is not called agreement.',
    'الجدولين متطابقين شرط بشرط، بس مفيش بند فيهم بيقول تحت أنهي شرط، فالسطر ده مش بيتحسب اتفاق.'],
  cmpAspectOnRow: ['aspects', 'جوانب'],
  cmpRequirement: ['Requirement', 'البند'],
  cmpDifference: ['Difference', 'الفرق'],
  cmpValues: ['values as written', 'القيم زي ما مكتوبة'],
  cmpUnplacedTitle: ['Not compared', 'مش داخل المقارنة'],
  cmpUnplacedHint: ['These clauses named no system in the taxonomy, so they are listed here instead of being paired with something that only looks similar.',
    'البنود دي مش متصنفة تحت أي مجال، فبتتسجل هنا بدل ما تتقارن بحاجة شبهها بالشكل.'],
  cmpClauses: ['clauses', 'بند'],
  jobQueued: ['waiting its turn', 'مستني دوره'],
  jobReading: ['reading the pages', 'بيقرا الصفحات'],
  jobIndexing: ['indexing the clauses', 'بيفهرس البنود'],
  jobWorking: ['working', 'بيشتغل'],
  jobDone: ['indexed', 'اتفهرس'],
  jobFailed: ['failed', 'فشل'],
  jobRetry: ['Try this file again', 'حاول تاني للملف ده'],
  jobFailedWord: ['failed', 'فشل'],
  pagesWord: ['pages', 'صفحة'],
  clausesWord: ['clauses', 'بند'],
  queuedCount: ['In the queue:', 'في الطابور:'],
  queueRunning: ['Indexing now:', 'بيفهرس دلوقتي:'],
  cmpNoRows: ['Nothing to line up yet: the clauses in the library did not fall into a shared requirement.',
    'مفيش حاجة تتصف لسه: بنود المكتبة ماجتمعتش على بند مشترك.'],
  phoneTitle: ['Open on your phone', 'افتح على الموبايل'],
  phoneLead: ['The app runs on this computer, with your library on its disk. Turn this on and the same app opens on your phone, over your own Wi-Fi.',
    'البرنامج شغال على الجهاز ده، ومكتبتك على قرصه. لو فتحت ده، نفس البرنامج يفتح على موبايلك على نفس الواي فاي.'],
  phoneOffLine: ['It is open on this computer only.', 'مقفول على الجهاز ده لوحده.'],
  phoneOpen: ['Open it on my Wi-Fi', 'افتحه على الواي فاي'],
  phoneClose: ['Turn it off', 'اقفله'],
  phoneOpening: ['Opening…', 'بيفتح…'],
  phoneClosing: ['Closing…', 'بيقفل…'],
  phoneType: ['Type this address in the phone browser', 'اكتب العنوان ده في متصفح الموبايل'],
  phoneOrScan: ['or point the phone camera at the code', 'أو صوّبه بكاميرا الموبايل'],
  phoneAlso: ['Also reachable on this machine', 'وكمان على الجهاز ده'],
  phoneCopy: ['Copy', 'انسخ'],
  phoneCopied: ['Copied', 'اتنسخ'],
  phoneRisk: ['While this is on, anyone on the same Wi-Fi can open the app and read your library. Turn it off and it closes at once. It does not stay on when the program restarts: you would have to turn it on again.',
    'طول ما ده مفتوح، أي حد على نفس الواي فاي يقدر يفتح البرنامج ويقرا مكتبتك. اقفله وهيتقفل في نفس اللحظة. ومش هيفضل مفتوح لو البرنامج اتقفل واتفتح تاني: هتفتحه انت بنفسك.'],
  phoneFirewall: ['The first time, Windows asks whether to let Python through the firewall. Allow private networks only, not public ones.',
    'أول مرة، ويندوز هيسألك تسمح للـ Python تعدي الفايروول. اختار Private networks بس، مش Public.'],
  phoneNoNetwork: ['This computer is not on a network right now, so there is no address to give you. Join a Wi-Fi network first.',
    'الجهاز مش على شبكة دلوقتي، فمفيش عنوان أديهولك. اوصل على واي فاي الأول.'],
  phoneFailed: ['It could not open: ', 'مقدرش يفتح: '],
  phoneBusy: ['Working…', 'بيشتغل…'],
};

function t(key) {
  const entry = STRINGS[key];
  if (!entry) return key;
  return state.lang === 'ar' ? entry[1] : entry[0];
}

function applyLanguage() {
  const arabic = state.lang === 'ar';
  document.documentElement.lang = arabic ? 'ar' : 'en';
  document.documentElement.dir = arabic ? 'rtl' : 'ltr';
  document.querySelectorAll('[data-i18n]').forEach((node) => {
    const key = node.getAttribute('data-i18n');
    if (STRINGS[key]) node.textContent = t(key);
  });
  document.querySelectorAll('[data-i18n-placeholder]').forEach((node) => {
    const key = node.getAttribute('data-i18n-placeholder');
    if (STRINGS[key]) node.setAttribute('placeholder', t(key));
  });
  const toggle = $('#lang-toggle');
  if (toggle) toggle.textContent = t('langButton');
  localStorage.setItem('electra-lang', state.lang);
}

function toggleLanguage() {
  state.lang = state.lang === 'ar' ? 'en' : 'ar';
  applyLanguage();
  render();
  if (!$('#ai-panel').classList.contains('hidden') && state.answer) {
    renderAnswer(state.answer);
  }
}

/* the code's own words, with the mandatory verbs and the numbers picked out */
function fmtClause(text) {
  let out = esc(text || '');
  out = out.replace(/\b(shall not|shall|must|is required to|are required to)\b/gi,
    '<b class="kw">$1</b>');
  out = out.replace(/(يجب|ينبغي|يلتزم|يلزم)/g, '<b class="kw">$1</b>');
  out = out.replace(
    /(\d+(?:[.,]\d+)?)\s*(mm|cm|m|ft|in|kva|kw|kv|v|a|min|s|h|%|lux|db)(?![a-z])/gi,
    '<span class="num">$&</span>');
  return out;
}

const LEVEL_LABEL = {
  mandatory: 'levelMandatory', recommendation: 'levelRecommendation',
  note: 'levelNote', definition: 'levelDefinition', statement: 'levelStatement',
};
const LEVEL_CLASS = {
  mandatory: 'lvl-mandatory', recommendation: 'lvl-recommendation',
  note: 'lvl-note', definition: 'lvl-definition', statement: 'lvl-statement',
};
const levelText = (level) => t(LEVEL_LABEL[level] || 'levelStatement');

async function api(path, options) {
  const response = await fetch(path, options);
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(body.error || response.statusText);
    error.code = body.code || '';
    error.ar = body.error_ar || '';
    throw error;
  }
  return body;
}

function errorText(error) {
  if (state.lang === 'ar' && error && error.ar) return error.ar;
  return (error && error.message) || '';
}

/* ---------------------------------------------------------------- views */
function setView(name) {
  if (name === 'ai') { openAi(); return; }
  state.view = name;
  document.querySelectorAll('#nav button, #mobile-nav button').forEach((button) => {
    button.classList.toggle('on', button.dataset.view === name);
  });
  closeViewer();
  render();
}

function render() {
  const view = $('#view');
  view.innerHTML = '';
  if (state.view === 'dashboard') return renderDashboard(view);
  if (state.view === 'search') return renderSearch(view);
  if (state.view === 'systems') return renderSystems(view);
  if (state.view === 'system') return renderSystem(view);
  if (state.view === 'library') return renderLibrary(view);
  if (state.view === 'compare') return renderCompare(view);
  if (state.view === 'saved') return renderSaved(view);
  if (state.view === 'whatsnew') return renderWhatsNew(view);
  if (state.view === 'phone') return renderPhone(view);
}

async function renderDashboard(view) {
  const stats = await api('/api/stats');
  state.stats = stats;
  state.documents = stats.documents || [];
  view.append(el('h1', 'h1', t('dashboard')));
  view.append(el('p', 'sub', t('dashboardLead')));

  const cards = el('div', 'cards');
  const items = [
    [t('documents'), stats.document_count, t('indexedPdfs')],
    [t('clauses'), stats.clauses, t('clauseUnit')],
    [t('inASystem'), stats.systemed, t('filedBy')],
    [t('saved'), stats.saved, t('starsNotes')],
  ];
  items.forEach(([key, value, unit]) => {
    const card = el('div', 'card');
    card.append(el('div', 'k', key));
    card.append(el('div', 'v', value == null ? '0' : value));
    card.append(el('div', 'u', unit));
    cards.append(card);
  });
  view.append(cards);

  const ask = el('button', 'ask-band');
  ask.innerHTML = '<span class="ai-dot">✦</span> ' + esc(t('askBand'));
  ask.onclick = openAi;
  view.append(ask);

  view.append(el('div', 'section-title', t('electricalSystems')));
  const systems = (await api('/api/systems')).systems || [];
  state.systems = systems;
  const active = systems.filter((item) => item.clauses > 0);
  if (!active.length) {
    view.append(el('div', 'empty-state', t('systemsEmpty')));
  } else {
    const strip = el('div', 'sys-strip');
    active.slice(0, 10).forEach((item) => {
      const chip = el('button', 'sys-chip');
      chip.innerHTML = '<b>' + esc(item.name) + '</b><span>' + item.clauses + '</span>';
      chip.onclick = () => { state.system = item.key; setView('system'); };
      strip.append(chip);
    });
    view.append(strip);
  }

  try {
    const insights = await api('/api/insights');
    const used = insights.top_clauses || [];
    const asked = insights.top_searches || [];
    if (used.length || asked.length) {
      view.append(el('div', 'section-title', t('usageTitle')));
      view.append(el('p', 'hint', t('usageHint')));
      const list = el('div', 'usage-list');
      used.slice(0, 5).forEach((row) => {
        const line = el('button', 'usage-row');
        line.append(el('span', 'usage-count', row.opens + '×'));
        const text = el('div');
        text.append(el('div', 'doc-title',
          esc([row.code_name, row.edition].filter(Boolean).join(' ')) +
          ' · ' + esc(row.number || '')));
        text.append(el('div', 'doc-meta',
          esc(row.title || '') + (row.printed_label
            ? ' · ' + t('printedPage') + ' ' + esc(row.printed_label) : '')));
        line.append(text);
        line.onclick = () => openClause({ clause_id: row.clause_id });
        list.append(line);
      });
      view.append(list);
      if (asked.length) {
        view.append(el('div', 'section-title', t('searchesTitle')));
        const strip = el('div', 'sys-strip');
        asked.slice(0, 8).forEach((row) => {
          const chip = el('button', 'sys-chip');
          chip.innerHTML = '<b>' + esc(row.query) + '</b><span>' + row.times + '</span>';
          chip.onclick = () => {
            state.query = row.query;
            $('#q').value = row.query;
            setView('search');
          };
          strip.append(chip);
        });
        view.append(strip);
      }
    }
  } catch (error) { /* the dashboard still works without usage memory */ }

  view.append(el('div', 'section-title', t('library')));
  if (!state.documents.length) {
    view.append(el('div', 'empty-state', t('noDocs')));
    return;
  }
  state.documents.forEach((doc) => {
    const row = el('div', 'doc-row');
    const left = el('div');
    left.append(el('div', 'doc-title', esc(doc.title)));
    left.append(el('div', 'doc-meta',
      [doc.code_name, doc.edition, doc.publisher].filter(Boolean)
        .concat([doc.page_count + ' pages']).join(' · ')));
    row.append(left);
    row.append(el('span', 'badge ' + (doc.confidence || 'c').toLowerCase(),
      t('confidence') + ' ' + esc(doc.confidence || 'C')));
    view.append(row);
  });
}

/* --------------------------------------------------------------- systems */
async function renderSystems(view) {
  view.append(el('h1', 'h1', t('systemsTitle')));
  view.append(el('p', 'sub', t('systemsLead')));
  const payload = await api('/api/systems');
  state.systems = payload.systems || [];
  const phases = [];
  const byPhase = {};
  state.systems.forEach((area) => {
    if (!byPhase[area.phase]) { byPhase[area.phase] = []; phases.push(area); }
    byPhase[area.phase].push(area);
  });
  phases.forEach((first) => {
    const group = byPhase[first.phase];
    view.append(el('div', 'section-title', esc(first.phase_name)));
    const grid = el('div', 'sys-grid');
    group.forEach((item) => {
      const card = el('button', 'sys-card' + (item.clauses ? '' : ' quiet'));
      card.append(el('div', 'sys-name', esc(item.name)));
      card.append(el('div', 'sys-ar', esc(item.name_ar || '')));
      card.append(el('div', 'sys-count', item.clauses
        ? item.clauses + ' · ' + item.documents
        : (item.fileable ? t('noClausesYet') : t('workArea'))));
      card.onclick = () => { state.system = item.key; setView('system'); };
      grid.append(card);
    });
    view.append(grid);
  });
}

async function renderSystem(view) {
  const key = state.system;
  const payload = await api('/api/system/' + encodeURIComponent(key));
  const back = el('button', 'ghost small', t('allSystems'));
  back.onclick = () => setView('systems');
  view.append(back);
  view.append(el('h1', 'h1', esc(payload.name || key)));
  view.append(el('p', 'sub',
    (payload.name_ar ? payload.name_ar + ' · ' : '') +
    (payload.phase_name ? payload.phase_name + ' · ' : '') +
    payload.clauses.length));

  if ((payload.subtopics || []).length) {
    view.append(el('div', 'section-title', t('coversTitle')));
    const strip = el('div', 'sys-strip');
    payload.subtopics.forEach((topic) => {
      const chip = el('button', 'sys-chip');
      chip.innerHTML = '<b>' + esc(topic) + '</b>';
      chip.onclick = () => { state.query = topic; $('#q').value = topic; setView('search'); };
      strip.append(chip);
    });
    view.append(strip);
  }

  if ((payload.questions || []).length) {
    view.append(el('div', 'section-title', t('questionsTitle')));
    view.append(el('p', 'hint', t('questionsHint')));
    const list = el('div', 'q-list');
    payload.questions.forEach((question) => {
      const button = el('button', 'q-chip', esc(question));
      button.onclick = () => openAi(question, key);
      list.append(button);
    });
    view.append(list);
  }

  if (!payload.clauses.length) {
    view.append(el('div', 'empty-state',
      payload.fileable ? t('noClauseHere') : t('deliveryArea')));
  } else {
    const ask = el('button', 'ask-band');
    ask.innerHTML = '<span class="ai-dot">✦</span> ' + esc(t('askInside')) +
      esc(payload.name);
    ask.onclick = () => openAi('', key);
    view.append(ask);
    payload.clauses.forEach((row) => {
      const card = el('div', 'result');
      const top = el('div', 'top');
      top.append(el('span', 'lvl ' + (LEVEL_CLASS[row.level] || 'lvl-statement'),
        esc(levelText(row.level))));
      top.append(el('span', 'pg', esc(row.number || '')));
      card.append(top);
      if (row.title) card.append(el('div', 'doc-title', esc(row.title)));
      card.append(el('div', 'snip', fmtClause((row.body || row.page_text || '').slice(0, 320))));
      const foot = el('div', 'foot');
      foot.append(el('span', 'chip', esc(row.citation)));
      card.append(foot);
      card.onclick = () => openClause(row);
      view.append(card);
    });
  }

  if ((payload.checks || []).length) {
    const box = el('div', 'checklist');
    box.append(el('div', 'section-title', t('checksTitle')));
    box.append(el('p', 'hint', t('checksHint')));
    payload.checks.forEach((check, index) => {
      const line = el('div', 'check-line');
      line.append(el('span', 'check-no', String(index + 1)));
      line.append(el('div', '', esc(check)));
      box.append(line);
    });
    view.append(box);
  }
}

/* ---------------------------------------------------------------- search */
function resultCard(hit) {
  const card = el('div', 'result');
  const top = el('div', 'top');
  const label = hit.kind === 'table' ? t('table') : hit.kind === 'figure' ? t('figureWord') : '';
  top.append(el('span', 'code',
    esc([hit.code_name || hit.document_title, hit.edition].filter(Boolean).join(' ')) +
    (hit.number ? '<span class="no">' + esc((label ? label + ' ' : '') + hit.number) + '</span>' : '')));
  top.append(el('span', 'pg',
    (hit.printed_label ? t('printedPage') + ' ' + esc(hit.printed_label) + ' · ' : '') +
    t('pdfPage') + ' ' + (Number(hit.pdf_index) + 1)));
  card.append(top);
  if (hit.title) card.append(el('div', 'doc-title', esc(hit.title)));
  const snippet = esc(hit.snippet || '').replace(/\[\[/g, '<mark>').replace(/\]\]/g, '</mark>');
  card.append(el('div', 'snip', snippet));
  const foot = el('div', 'foot');
  foot.append(el('span', 'chip', esc(hit.citation)));
  if (hit.publisher) foot.append(el('span', 'chip', esc(hit.publisher)));
  card.append(foot);
  card.onclick = () => openClause(hit);
  return card;
}

async function renderSearch(view) {
  view.append(el('h1', 'h1', t('searchTitle')));
  const scope = state.documents.length
    ? state.documents.length + ' ' + t('docsInScope')
    : t('noDocsScope');
  view.append(el('p', 'sub', t('searchLead') + scope + '.'));
  if (!state.query) {
    view.append(el('div', 'empty-state', t('searchEmpty')));
    return;
  }
  const box = el('div', 'loading', t('searching'));
  view.append(box);
  try {
    const result = await api('/api/search?widen=1&q=' +
      encodeURIComponent(state.query));
    box.remove();
    if (!result.hits.length) {
      view.append(el('div', 'empty-state', t('noHits')));
      return;
    }
    if (result.mode === 'widened') {
      view.append(el('div', 'scope-note', t('widenedNote')));
    }
    view.append(el('p', 'sub', result.hits.length + ' ' + t('resultsCount')));
    result.hits.forEach((hit) => view.append(resultCard(hit)));
  } catch (error) {
    box.textContent = t('searchFailed') + error.message;
  }
}

async function renderLibrary(view) {
  const payload = await api('/api/documents');
  state.documents = payload.documents || [];
  view.append(el('h1', 'h1', t('libraryTitle')));
  view.append(el('p', 'sub', t('libraryLead')));
  if (!state.documents.length) {
    view.append(el('div', 'empty-state', t('libraryEmpty')));
    return;
  }
  state.documents.forEach((doc) => {
    const row = el('div', 'doc-row');
    const left = el('div');
    left.append(el('div', 'doc-title', esc(doc.title)));
    left.append(el('div', 'doc-meta',
      [doc.code_name, doc.edition, doc.year, doc.publisher].filter(Boolean).join(' · ')));
    left.append(el('div', 'doc-meta',
      doc.page_count + ' pages · ' + esc(doc.added_at) +
      ' · sha256 ' + esc((doc.file_sha256 || '').slice(0, 12))));
    row.append(left);
    row.append(el('span', 'badge ' + (doc.confidence || 'c').toLowerCase(),
      t('confidence') + ' ' + esc(doc.confidence || 'C')));
    const remove = el('button', 'ghost small', t('remove'));
    remove.onclick = async () => {
      if (!confirm(t('removeConfirm'))) return;
      await api('/api/documents/' + doc.id, { method: 'POST' });
      render();
    };
    row.append(remove);
    view.append(row);
  });
}

/* ------------------------------------------------------------ comparison */
const CMP_MODES = [
  ['columns', 'columns'], ['table', 'table'],
  ['differences', 'differences'], ['pages', 'pages'],
];

function docLabel(document) {
  return [document.code_name || document.title, document.edition]
    .filter(Boolean).join(' ');
}

function cmpPick(documents, chosen, labelKey, onchange) {
  const wrap = el('label', 'cmp-pick');
  wrap.append(el('span', 'cmp-pick-label', esc(t(labelKey))));
  const select = document.createElement('select');
  select.className = 'cmp-pick-select';
  documents.forEach((code) => {
    const option = document.createElement('option');
    option.value = code.id;
    option.textContent = docLabel(code);
    if (String(code.id) === String(chosen)) option.selected = true;
    select.append(option);
  });
  select.onchange = () => onchange(select.value);
  wrap.append(select);
  return wrap;
}

function cmpStatusText(status) {
  if (status === 'differ') return t('cmpDiffer');
  if (status === 'gap') return t('cmpGap');
  if (status === 'unrated') return t('cmpUnrated');
  return t('cmpSame');
}

function cmpMissingNames(row, result) {
  return (row.missing || []).map((id) => {
    const document = (result.documents || []).find(
      (item) => String(item.id) === String(id)) || {};
    return docLabel(document) || '?';
  }).filter(Boolean).join(' · ');
}

function cmpRowNote(row, result) {
  const note = el('div', 'cmp-note');
  if (row.status === 'gap') {
    const names = cmpMissingNames(row, result);
    note.textContent = t('cmpGapNote') + (names ? ' (' + names + ')' : '');
  } else if (row.status === 'unrated' && row.table_reason ===
             'tables_conditions_unpaired') {
    note.textContent = t('cmpTableUnpairedReason');
  } else if (row.status === 'unrated' && row.table_reason) {
    note.textContent = t('cmpTableReason');
  } else if (row.status === 'unrated') {
    note.textContent = t('cmpUnratedNote');
  } else {
    note.textContent = t('cmpPossible');
  }
  return note;
}

function cmpStatusClass(status) {
  if (status === 'differ') return 'warn';
  if (status === 'gap' || status === 'unrated') return 'dim';
  return 'teal';
}

function cmpCell(item) {
  const block = el('div', 'cmp-block');
  const top = el('div', 'req-top');
  top.append(el('span', 'lvl ' + (LEVEL_CLASS[item.level] || 'lvl-statement'),
    esc(levelText(item.level))));
  top.append(el('span', 'req-no', esc(item.number || '')));
  block.append(top);
  if (item.title) block.append(el('div', 'doc-title', esc(item.title)));
  block.append(el('div', 'snip', fmtClause(item.snippet)));
  block.append(el('div', 'pg', esc(item.citation)));
  if (item.topic) block.append(el('div', 'cmp-topic', esc(item.topic)));
  if ((item.values || []).length) {
    const row = el('div', 'cmp-nums');
    item.values.slice(0, 6).forEach((value) => {
      row.append(el('span', 'chip teal', esc(value.raw)));
    });
    block.append(row);
  }
  if ((item.table_values || []).length) {
    const from = el('div', 'cmp-fromtable');
    from.append(el('span', 'hint', esc(t('cmpTableValuesFrom'))));
    item.table_values.slice(0, 8).forEach((value) => {
      const chip = el('span', 'chip teal',
        esc((value.row || '') + ' · ' + (value.condition || '') + ' ' +
          (value.value || '') + ' ' + (value.unit || '')).trim());
      chip.title = value.table + ' · ' + value.citation;
      from.append(chip);
    });
    block.append(from);
  }
  (item.tables || []).forEach((lookup) => block.append(cmpTableBlock(lookup)));
  block.onclick = () => openClause(item);
  return block;
}

const CMP_BASIS_AR = {
  'both sides': 'الناحيتين',
  'one side against the other': 'ناحية مقابل الناحية التانية',
  'nothing live or grounded opposite': 'مفيش حاجة حية أو مؤرضة في المقابل',
  'grounded parts opposite': 'أجزاء مؤرضة في المقابل',
  'guarded or insulated': 'محمية أو معزولة',
  'operator between': 'الفني في النص',
  'the same voltage band': 'نفس نطاق الجهد',
};

function basisText(line) {
  if (state.lang !== 'ar') return line;
  if (CMP_BASIS_AR[line]) return CMP_BASIS_AR[line];
  if (line.indexOf('shares ') === 0) return 'كلمات مشتركة: ' + line.slice(7);
  return line;
}

function cmpTableBlock(lookup) {
  const wrap = el('div', 'cmp-tableblock');
  const head = el('div', 'cmp-tablehead');
  head.append(el('span', 'cmp-tablename', esc(lookup.table || '')));
  if (lookup.citation) head.append(el('span', 'pg', esc(lookup.citation)));
  wrap.append(head);
  if (lookup.via) {
    wrap.append(el('div', 'hint', esc(t('cmpTableVia') + ' ' + lookup.via)));
  }
  if (!lookup.resolved) {
    wrap.append(el('div', 'hint', esc(t('cmpTableUnread'))));
    return wrap;
  }
  if (lookup.scope_from === 'table') {
    wrap.append(el('div', 'hint', esc(t('cmpTableScopeTable'))));
  }
  if (lookup.condition) {
    wrap.append(el('div', 'hint', esc(t('cmpTableCondition') + ' ' +
      (lookup.conditions || []).filter((condition) =>
        condition.label === lookup.condition)
        .map((condition) => condition.label).join('') || '')));
  } else {
    wrap.append(el('div', 'hint', esc(t('cmpTableConditionNone'))));
    const why = {
      configuration_not_stated: 'cmpWhyConfiguration',
      range_differs: 'cmpWhyRange',
      other_side_differs: 'cmpWhyOtherSide',
      no_shared_nouns: 'cmpWhyNouns',
      no_row_for_that_voltage: 'cmpWhyNoRow',
      note_states_an_exception: 'cmpWhyException',
      exceptions_differ: 'cmpWhyExceptionsDiffer',
    }[lookup.condition_reason];
    if (why) wrap.append(el('div', 'hint', esc(t(why))));
  }
  if ((lookup.condition_basis || []).length) {
    wrap.append(el('div', 'hint', esc(t('cmpTableMatchedOn') + ': ' +
      lookup.condition_basis.map(basisText).join(' · '))));
  }
  const rows = el('div', 'cmp-tablerows');
  (lookup.rows || []).forEach((row) => {
    const line = el('div', 'cmp-tablerow');
    line.append(el('span', 'req-no', esc(row.label)));
    const cells = el('span', 'cmp-tablecells');
    (row.cells || []).forEach((cell) => {
      const label = (cell.condition || '') + ' ' + (cell.raw || '') +
        (cell.unit ? ' ' + cell.unit : '');
      const chip = el('span', 'chip', esc(label.trim()));
      if (cell.footnote) chip.append(el('sup', null, esc(cell.footnote)));
      cells.append(chip);
    });
    line.append(cells);
    rows.append(line);
  });
  wrap.append(rows);
  const notes = (lookup.notes || []);
  if (notes.length) {
    const box = el('div', 'cmp-tablenotes');
    box.append(el('div', 'hint', esc(t('cmpTableNotes'))));
    notes.forEach((note) => {
      const isUnits = (lookup.conversions || []).some((entry) =>
        entry.number === note.number);
      const line = el('div', 'cmp-tablenote' + (isUnits ? ' units' : ''));
      line.append(el('span', 'req-no', esc(note.number)));
      line.append(el('span', null, esc(note.text)));
      if (isUnits) line.append(el('span', 'chip', esc(t('cmpTableUnitsNote'))));
      box.append(line);
    });
    wrap.append(box);
  }
  return wrap;
}

function cmpRowHead(row, result) {
  const head = el('div', 'cmp-row-head');
  const arabic = state.lang === 'ar';
  head.append(el('span', 'cmp-area',
    esc(arabic ? (row.area_name_ar || row.area_name) : row.area_name)));
  if (row.topic) head.append(el('span', 'cmp-sub', esc(row.topic)));
  let label = cmpStatusText(row.status);
  if (row.status === 'gap') {
    const names = cmpMissingNames(row, result);
    if (names) label += ' · ' + names;
  }
  head.append(el('span', 'chip ' + cmpStatusClass(row.status), esc(label)));
  return head;
}

async function renderCompare(view) {
  view.append(el('h1', 'h1', t('compareTitle')));
  view.append(el('p', 'sub', esc(t('cmpLeadAligned'))));
  const box = el('div', 'loading', t('comparing'));
  view.append(box);
  const picked = [];
  if (state.cmpLeft) picked.push('left=' + encodeURIComponent(state.cmpLeft));
  if (state.cmpRight) picked.push('right=' + encodeURIComponent(state.cmpRight));
  let result;
  try {
    result = await api('/api/align' + (picked.length ? '?' + picked.join('&') : ''));
  } catch (error) {
    box.textContent = t('compareFailed') + error.message;
    return;
  }
  box.remove();
  state.compare = result;

  if (result.needs_two) {
    const empty = el('div', 'empty-state');
    empty.append(el('p', null, esc(t('cmpNeedsTwo'))));
    const upload = el('button', 'primary', esc(t('cmpNeedsTwoBtn')));
    upload.onclick = () => $('#modal').classList.remove('hidden');
    empty.append(upload);
    view.append(empty);
    return;
  }

  const counts = result.counts || {};
  const bar = el('div', 'cmp-toolbar');
  CMP_MODES.forEach(([key, labelKey]) => {
    const tab = el('button', 'tab' + (state.cmpMode === key ? ' on' : ''),
      t(labelKey));
    tab.onclick = () => { state.cmpMode = key; render(); };
    bar.append(tab);
  });
  bar.append(el('div', 'cmp-spacer'));
  const summary = el('span', 'cmp-counts');
  summary.innerHTML = '<b>' + (counts.rows || 0) + '</b> ' +
    esc(t('cmpCounts')) + ' · <b>' + (counts.differ || 0) + '</b> ' +
    esc(t('cmpCountDiffer')) + ' · <b>' + (counts.gaps || 0) + '</b> ' +
    esc(t('cmpCountGap'));
  bar.append(summary);
  view.append(bar);

  const library = result.library || result.documents || [];
  const selected = result.selected || (result.documents || []).map((d) => d.id);
  if (library.length > 1) {
    const picks = el('div', 'cmp-picks');
    picks.append(cmpPick(library, selected[0], 'cmpPickLeft', (value) => {
      state.cmpLeft = value;
      state.cmpAspect = null;
      render();
    }));
    picks.append(cmpPick(library, selected[1], 'cmpPickRight', (value) => {
      state.cmpRight = value;
      state.cmpAspect = null;
      render();
    }));
    view.append(picks);
    if (String(selected[0]) === String(selected[1])) {
      view.append(el('p', 'hint', esc(t('cmpPickSame'))));
    }
  }

  const facets = result.aspects || [];
  if (facets.length && (result.rows || []).length) {
    const strip = el('div', 'cmp-facets');
    const every = el('button', 'chip facet' + (state.cmpAspect ? '' : ' on'),
      esc(t('cmpAspectAll')) + ' <b>' + (counts.rows || 0) + '</b>');
    every.onclick = () => { state.cmpAspect = null; render(); };
    strip.append(every);
    facets.forEach((aspect) => {
      if (!aspect.rows) return;
      const label = state.lang === 'ar'
        ? (aspect.name_ar || aspect.name) : aspect.name;
      const chip = el('button', 'chip facet' +
        (state.cmpAspect === aspect.key ? ' on' : ''),
        esc(label) + ' <b>' + aspect.differ + '</b>/' + aspect.rows);
      chip.onclick = () => {
        state.cmpAspect = state.cmpAspect === aspect.key ? null : aspect.key;
        render();
      };
      strip.append(chip);
    });
    view.append(strip);
    view.append(el('p', 'hint', esc(t('cmpAspectHint'))));
  }

  if ((result.unread_documents || []).length) {
    const box = el('div', 'empty-state');
    box.append(el('div', 'section-title', esc(t('cmpUnreadTitle'))));
    (result.unread_documents || []).forEach((item) => {
      box.append(el('p', null, esc(item.code + ' · ' + item.pages + ' ' +
        t('pagesWord') + ' · ' + item.clauses + ' ' + t('clausesWord'))));
    });
    box.append(el('p', 'hint', esc(t('cmpUnreadHint'))));
    view.append(box);
  }
  if ((result.rows || []).some((row) => (row.tables || []).length)) {
    const totals = {agree: 0, differ: 0};
    (result.rows || []).forEach((row) => {
      (row.tables || []).forEach((finding) => {
        if (finding.agree) totals.agree += 1; else totals.differ += 1;
      });
    });
    if (totals.agree || totals.differ) {
      const line = el('p', 'hint cmp-tableline');
      line.innerHTML = esc(t('cmpTableAgree')) + ': <b>' + totals.agree +
        '</b> · ' + esc(t('cmpTableDiffer')) + ': <b>' + totals.differ + '</b>';
      view.append(line);
      const pairs = [];
      (result.rows || []).forEach((row) => {
        (row.tables || []).forEach((finding) => {
          if ((finding.matched_on || []).length) {
            pairs.push(finding.row + ' · ' + finding.conditions[0] + '=' +
              finding.conditions[1] + ' · ' +
              finding.matched_on.map(basisText).join(', '));
          }
        });
      });
      if (pairs.length) {
        const basisLine = el('p', 'hint cmp-tablebasis',
          esc(t('cmpTableMatchedOn') + ': ' + pairs.slice(0, 6).join(' | ')));
        view.append(basisLine);
      }
    }
  }

  const shown = state.cmpAspect
    ? Object.assign({}, result, {
      rows: (result.rows || []).filter((row) =>
        (row.aspects || []).indexOf(state.cmpAspect) >= 0),
    })
    : result;
  if (!(shown.rows || []).length) {
    view.append(el('div', 'empty-state', esc(t('cmpNoRows'))));
  } else if (state.cmpMode === 'table') {
    renderCompareTable(view, shown);
  } else if (state.cmpMode === 'differences') {
    renderCompareDiff(view, shown);
  } else if (state.cmpMode === 'pages') {
    renderComparePages(view, shown);
  } else {
    renderCompareColumns(view, shown);
  }
  renderUnplaced(view, result);
}

function renderUnplaced(view, result) {
  const groups = (result.unplaced || []).filter((group) => group.count);
  if (!groups.length) return;
  view.append(el('div', 'section-title', esc(t('cmpUnplacedTitle'))));
  view.append(el('p', 'hint', esc(t('cmpUnplacedHint'))));
  const list = el('div', 'cmp-unplaced');
  groups.forEach((group) => {
    const card = el('div', 'cl-item');
    const head = el('div', 'cl-head');
    head.append(el('span', 'cl-ver', esc(group.code)));
    head.append(el('span', 'cl-badge', group.count + ' ' + t('cmpClauses')));
    card.append(head);
    group.samples.forEach((sample) => {
      const line = el('div', 'cmp-unplaced-row');
      line.append(el('span', 'req-no', esc(sample.number || '')));
      line.append(el('span', 'snip', esc(sample.snippet)));
      line.append(el('span', 'pg', esc(sample.citation)));
      line.onclick = () => openClause({ clause_id: sample.clause_id,
        page_id: sample.page_id, citation: sample.citation,
        number: sample.number, snippet: sample.snippet });
      card.append(line);
    });
    list.append(card);
  });
  view.append(list);
}

function cmpUnpaired(row) {
  const items = row.table_unpaired || [];
  if (!items.length) return null;
  const box = el('div', 'cmp-unpaired-tables');
  box.append(el('div', 'hint', esc(t('cmpTableUnpaired'))));
  items.forEach((item) => {
    const line = el('div', 'cmp-unpaired-condition');
    line.append(el('span', 'req-no', esc(item.table + ' ' + item.condition)));
    line.append(el('span', 'snip', esc(item.text || '')));
    box.append(line);
  });
  return box;
}

function renderCompareColumns(view, result) {
  result.rows.forEach((row) => {
    const wrap = el('div', 'cmp-row');
    wrap.append(cmpRowHead(row, result));
    wrap.append(cmpRowNote(row, result));
    const unpaired = cmpUnpaired(row);
    if (unpaired) wrap.append(unpaired);
    const grid = el('div', 'compare');
    result.documents.forEach((document) => {
      const col = el('div', 'col');
      const head = el('header');
      head.append(el('div', 't', esc(docLabel(document))));
      col.append(head);
      const body = el('div', 'body');
      const items = row.cells[document.id] || [];
      if (!items.length) {
        body.append(el('div', 'empty', esc(t('cmpGapCell'))));
      } else {
        items.forEach((item) => body.append(cmpCell(item)));
      }
      col.append(body);
      grid.append(col);
    });
    wrap.append(grid);
    view.append(wrap);
  });
}

function renderCompareTable(view, result) {
  const table = el('table', 'cmp-table');
  const head = el('thead');
  const headRow = el('tr');
  headRow.append(el('th', '', esc(t('cmpRequirement'))));
  result.documents.forEach((document) => {
    headRow.append(el('th', '', esc(docLabel(document))));
  });
  headRow.append(el('th', '', esc(t('cmpDifference'))));
  head.append(headRow);
  table.append(head);
  const body = el('tbody');
  result.rows.forEach((row) => {
    const line = el('tr', row.status === 'differ' ? 'diff-row' : '');
    const label = el('td');
    label.innerHTML = '<b>' + esc(state.lang === 'ar'
      ? (row.area_name_ar || row.area_name) : row.area_name) + '</b>' +
      (row.topic ? '<div class="cmp-sub">' + esc(row.topic) + '</div>' : '');
    label.append(cmpRowNote(row, result));
    line.append(label);
    result.documents.forEach((document) => {
      const cell = el('td');
      const items = row.cells[document.id] || [];
      if (!items.length) {
        cell.textContent = t('cmpGapCell');
      } else {
        items.forEach((item) => {
          const piece = el('div', 'cmp-cell-line');
          piece.innerHTML = '<span class="req-no">' + esc(item.number) +
            '</span> ' + fmtClause(item.snippet);
          piece.onclick = () => openClause(item);
          cell.append(piece);
          cell.append(el('div', 'pg', esc(item.citation)));
        });
      }
      line.append(cell);
    });
    const diff = el('td');
    if (row.status === 'gap') {
      const names = cmpMissingNames(row, result);
      diff.textContent = t('cmpGap') + (names ? ' · ' + names : '');
    } else if (!row.differences.length) {
      diff.textContent = t('cmpSame');
    } else {
      row.differences.forEach((entry) => {
        const piece = el('div', 'cmp-diff-line');
        piece.textContent = entry.family + ': ' +
          Object.keys(entry.values).map((id) => {
            const document = result.documents.find(
              (item) => String(item.id) === String(id)) || {};
            return (document.code_name || '?') + ' ' +
              entry.values[id].join(', ');
          }).join('  ·  ');
        diff.append(piece);
      });
    }
    line.append(diff);
    body.append(line);
  });
  table.append(body);
  view.append(table);
}

function renderCompareDiff(view, result) {
  const rows = result.rows.filter((row) => row.status !== 'same');
  view.append(el('div', 'section-title', esc(t('disagreeTitle'))));
  if (!rows.length) {
    view.append(el('div', 'empty-state', esc(t('noDiff'))));
    return;
  }
  view.append(el('p', 'hint', esc(t('diffHint'))));
  const table = el('table', 'cmp-table');
  const head = el('thead');
  const headRow = el('tr');
  headRow.append(el('th', '', esc(t('cmpRequirement'))));
  result.documents.forEach((document) => {
    headRow.append(el('th', '', esc(docLabel(document))));
  });
  head.append(headRow);
  table.append(head);
  const body = el('tbody');
  rows.forEach((row) => {
    const line = el('tr', row.status === 'differ' ? 'diff-row' : '');
    const label = el('td');
    label.innerHTML = '<b>' + esc(state.lang === 'ar'
      ? (row.area_name_ar || row.area_name) : row.area_name) + '</b>' +
      (row.topic ? '<div class="cmp-sub">' + esc(row.topic) + '</div>' : '');
    label.append(cmpRowNote(row, result));
    line.append(label);
    result.documents.forEach((document) => {
      const cell = el('td');
      const items = row.cells[document.id] || [];
      if (!items.length) {
        cell.textContent = t('cmpGapCell');
      } else {
        const values = [];
        items.forEach((item) => {
          (item.values || []).forEach((value) => values.push(value.raw));
          const ref = el('div', 'pg');
          ref.textContent = item.number + ' · ' + item.citation;
          ref.onclick = () => openClause(item);
          cell.append(el('div', 'cmp-values', esc(values.join(' · '))));
          cell.append(ref);
        });
      }
      line.append(cell);
    });
    body.append(line);
  });
  table.append(body);
  view.append(table);
}

function renderComparePages(view, result) {
  result.rows.forEach((row) => {
    const wrap = el('div', 'cmp-row');
    wrap.append(cmpRowHead(row, result));
    wrap.append(cmpRowNote(row, result));
    const grid = el('div', 'compare');
    result.documents.forEach((document) => {
      const col = el('div', 'col');
      const head = el('header');
      head.append(el('div', 't', esc(docLabel(document))));
      col.append(head);
      const body = el('div', 'body');
      const items = row.cells[document.id] || [];
      if (!items.length) {
        body.append(el('div', 'empty', esc(t('cmpGapCell'))));
      } else {
        items.forEach((item) => {
          body.append(el('div', 'pg mono', esc(item.citation)));
          const thumb = el('div', 'thumb');
          const image = el('img');
          image.loading = 'lazy';
          image.src = '/api/page/' + item.page_id + '/image' +
            (item.clause_id ? '?clause=' + item.clause_id : '');
          image.onclick = () => openClause(item);
          thumb.append(image);
          body.append(thumb);
        });
      }
      col.append(body);
      grid.append(col);
    });
    wrap.append(grid);
    view.append(wrap);
  });
}

/* ----------------------------------------------------------------- saved */
const SAVED_TABS = [
  ['', 'tabAll'], ['star', 'tabStar'], ['highlight', 'tabHighlight'],
  ['note', 'tabNote'], ['screenshot', 'tabScreenshot'],
];

async function renderSaved(view) {
  const query = state.savedKind ? '?kind=' + encodeURIComponent(state.savedKind) : '';
  const payload = await api('/api/saved' + query);
  view.append(el('h1', 'h1', t('savedTitle')));
  view.append(el('p', 'sub', t('savedLead')));
  const tabs = el('div', 'tabs');
  SAVED_TABS.forEach(([key, labelKey]) => {
    const tab = el('button', 'tab' + (key === state.savedKind ? ' on' : ''), t(labelKey));
    tab.onclick = () => { state.savedKind = key; render(); };
    tabs.append(tab);
  });
  view.append(tabs);
  if (!payload.saved.length) {
    view.append(el('div', 'empty-state', t('savedEmpty')));
    return;
  }
  payload.saved.forEach((item) => {
    const row = el('div', 'saved-row');
    row.append(el('span', 'lvl lvl-' + (item.kind === 'note' ? 'note' : 'statement'),
      esc(item.kind)));
    const left = el('div', 'saved-main');
    left.append(el('div', 'doc-title',
      esc([item.code_name, item.edition].filter(Boolean).join(' ')) +
      (item.number ? ' · ' + esc(item.number) : '')));
    if (item.quote) left.append(el('div', 'snip quoted', '“' + esc(item.quote) + '”'));
    if (item.note) left.append(el('div', 'note-text', esc(item.note)));
    left.append(el('div', 'doc-meta',
      [item.title || item.clause_title || item.document_title,
       item.printed_label ? t('printedPage') + ' ' + item.printed_label : '',
       esc(item.created_at)].filter(Boolean).join(' · ')));
    row.append(left);
    const actions = el('div', 'saved-actions');
    if (item.kind === 'screenshot' && item.image_path) {
      const shot = el('a', 'ghost small', t('image'));
      shot.href = '/api/saved/' + item.id + '/image';
      shot.target = '_blank';
      actions.append(shot);
    }
    if (item.clause_id) {
      const open = el('button', 'ghost small', t('open'));
      open.onclick = () => openClause({ clause_id: item.clause_id });
      actions.append(open);
    }
    const remove = el('button', 'ghost small', '✕');
    remove.onclick = async () => {
      await api('/api/saved/' + item.id + '/delete', { method: 'POST' });
      render();
    };
    actions.append(remove);
    row.append(actions);
    view.append(row);
  });
}

/* ------------------------------------------------------------ ELECTRA AI */
function openAi(question, system) {
  $('#ai-panel').classList.remove('hidden');
  document.querySelector('.shell').classList.add('with-ai');
  document.querySelectorAll('#nav button, #mobile-nav button').forEach((button) => {
    button.classList.toggle('on', button.dataset.view === 'ai');
  });
  if (question) {
    $('#ai-input').value = question;
    ask(question, system);
  } else if (!$('#ai-input').value && state.query) {
    $('#ai-input').value = state.query;
  }
  $('#ai-input').focus();
}

function closeAi() {
  $('#ai-panel').classList.add('hidden');
  document.querySelector('.shell').classList.remove('with-ai');
  document.querySelectorAll('#nav button, #mobile-nav button').forEach((button) => {
    button.classList.toggle('on', button.dataset.view === state.view);
  });
}

async function ask(question, system) {
  const body = $('#ai-body');
  body.innerHTML = '';
  const box = el('div', 'loading', t('readingLibrary'));
  body.append(box);
  state.asking = true;
  try {
    const answer = await api('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: question, system: system || null }),
    });
    state.answer = answer;
    box.remove();
    renderAnswer(answer);
  } catch (error) {
    box.textContent = t('aiFailed') + error.message;
  } finally {
    state.asking = false;
  }
}

function renderAnswer(answer) {
  const body = $('#ai-body');
  body.append(el('div', 'ai-question', esc(answer.question)));

  if (!answer.found) {
    const refusal = el('div', 'refusal');
    refusal.innerHTML = '<div class="refusal-title">' +
      esc(state.lang === 'ar' ? t('noHits').split('.')[0] : answer.message) +
      '</div><div class="hint">' + esc(t('refusalNote')) + '</div>';
    body.append(refusal);
    return;
  }

  const counts = answer.counts || {};
  const chips = el('div', 'count-chips');
  const pairs = [['total', 'requirementsWord'], ['mandatory', 'mandatoryWord'],
    ['recommendation', 'recommendationWord'], ['note', 'notesWord']];
  pairs.forEach(([key, labelKey]) => {
    if (!counts[key]) return;
    const chip = el('span', 'chip');
    chip.textContent = counts[key] + ' ' + t(labelKey);
    chips.append(chip);
  });
  if (answer.system) {
    const chip = el('span', 'chip teal');
    chip.textContent = answer.system.name;
    chips.append(chip);
  }
  body.append(chips);

  if (answer.scope_note) body.append(el('div', 'scope-note', esc(answer.scope_note)));

  const tableBar = el('div', 'ai-tools');
  const tableLink = el('a', 'ghost small', t('requirementTable'));
  tableLink.href = answer.table_url;
  tableLink.target = '_blank';
  tableBar.append(tableLink);
  if ((answer.checklist || []).length) {
    const checklistLink = el('a', 'ghost small', t('checklistTable'));
    checklistLink.href = answer.checklist_url;
    checklistLink.target = '_blank';
    tableBar.append(checklistLink);
  }
  body.append(tableBar);

  (answer.requirements || []).forEach((item) => body.append(requirementCard(item)));

  if ((answer.checklist || []).length) {
    const box = el('div', 'checklist');
    box.append(el('div', 'section-title', t('checklistTitle')));
    box.append(el('p', 'hint', t('checklistHint')));
    answer.checklist.forEach((entry, index) => {
      const line = el('div', 'check-line');
      line.append(el('span', 'check-no', String(index + 1)));
      const text = el('div');
      text.append(el('div', '', fmtClause(entry.text)));
      text.append(el('div', 'doc-meta', esc(entry.citation)));
      line.append(text);
      box.append(line);
    });
    body.append(box);
  }

  const docs = answer.documents || [];
  if (docs.length) {
    const box = el('div', 'ai-docs');
    box.append(el('div', 'section-title', t('docsUsed')));
    docs.forEach((doc) => {
      const line = el('div', 'doc-meta');
      line.textContent = [doc.code_name || doc.title, doc.edition, doc.publisher]
        .filter(Boolean).join(' · ') + ' · ' + t('confidence') + ' ' +
        (doc.confidence || 'C');
      box.append(line);
    });
    box.append(el('p', 'hint', t('docsUsedHint')));
    body.append(box);
  }
}

function requirementCard(item) {
  const card = el('div', 'req');
  const top = el('div', 'req-top');
  top.append(el('span', 'lvl ' + (LEVEL_CLASS[item.level] || 'lvl-statement'),
    esc(levelText(item.level))));
  top.append(el('span', 'req-no', esc(item.number || '')));
  if (item.older_edition) {
    top.append(el('span', 'chip warn', t('olderEdition') + esc(item.latest_edition)));
  }
  card.append(top);
  if (item.title) card.append(el('div', 'doc-title', esc(item.title)));
  card.append(el('div', 'req-text', fmtClause(item.text)));
  card.append(el('div', 'req-cite', esc(item.citation)));

  if (item.page_id) {
    const frame = el('div', 'req-page');
    const image = el('img');
    image.loading = 'lazy';
    image.src = item.image_url;
    image.onclick = () => openClause(item);
    frame.append(image);
    card.append(frame);
  }

  if ((item.media || []).length) {
    const media = el('div', 'req-media');
    item.media.forEach((entry) => {
      const link = el('a', 'chip teal', esc(entry.title || entry.kind));
      link.href = entry.url;
      link.target = '_blank';
      media.append(link);
    });
    card.append(media);
  } else {
    card.append(el('div', 'doc-meta faint', t('noVideo')));
  }

  const actions = el('div', 'req-actions');
  const star = el('button', 'ghost small', item.saved ? t('starred') : t('star'));
  star.onclick = () => saveItem({ kind: 'star', clause_id: item.clause_id,
    page_id: item.page_id, title: item.number + ' ' + (item.title || '') }, star);
  actions.append(star);

  const note = el('button', 'ghost small', t('noteBtn'));
  note.onclick = async () => {
    const text = await noteDialog(item.number + ' ' + (item.title || ''), '');
    if (text === null) return;
    await saveItem({ kind: 'note', clause_id: item.clause_id, page_id: item.page_id,
      note: text, title: item.number + ' ' + (item.title || '') }, note);
  };
  actions.append(note);

  const shot = el('button', 'ghost small', t('screenshotBtn'));
  shot.onclick = () => saveItem({ kind: 'screenshot', clause_id: item.clause_id,
    page_id: item.page_id, title: item.number + ' ' + (item.title || '') }, shot);
  actions.append(shot);

  const open = el('button', 'ghost small', t('openPage'));
  open.onclick = () => openClause(item);
  actions.append(open);

  card.append(actions);
  return card;
}

async function saveItem(payload, button) {
  try {
    const result = await api('/api/save', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (button) {
      button.textContent = t('savedMark');
      button.classList.add('saved');
    }
    if (payload.kind === 'screenshot' && result.image) {
      window.open(result.image, '_blank');
    }
  } catch (error) {
    if (button) button.textContent = t('failedMark');
  }
}

/* --------------------------------------------------------------- viewer */
let openClauseId = null;
let openPageId = null;
let openItem = null;

async function openClause(hit) {
  const panel = $('#viewer');
  panel.classList.remove('hidden');
  document.querySelector('.shell').classList.add('with-viewer');
  openClauseId = hit.clause_id || null;
  openPageId = hit.page_id || null;
  openItem = hit;
  $('#v-cite').textContent = hit.citation || t('loading');
  $('#v-title').textContent = hit.title || '';
  $('#v-text').innerHTML = '';
  $('#v-meta').innerHTML = '';
  $('#v-page').removeAttribute('src');

  if (!openClauseId) {
    if (openPageId) $('#v-page').src = '/api/page/' + openPageId + '/image';
    return;
  }
  try {
    const clause = await api('/api/clause/' + openClauseId);
    openPageId = clause.page_id;
    openItem = clause;
    $('#v-cite').textContent = clause.citation || hit.citation || '';
    $('#v-title').textContent = clause.title || '';
    $('#v-text').innerHTML = fmtClause(clause.body || clause.page_text || '');
    const meta = $('#v-meta');
    const rows = [
      [t('docLabel'), clause.document_title],
      [t('codeLabel'), [clause.code_name, clause.edition, clause.year].filter(Boolean).join(' ')],
      [t('clauseLabel'), clause.number],
      [t('printedPage'), clause.printed_label || t('notPrinted')],
      [t('pdfPage'), Number(clause.pdf_index) + 1],
      [t('publisher'), clause.publisher],
      [t('confidence'), clause.confidence],
      [t('access'), clause.access_rights],
    ];
    rows.forEach(([key, value]) => {
      if (!value) return;
      const line = el('div');
      line.innerHTML = '<b>' + esc(key) + ':</b> ' + esc(value);
      meta.append(line);
    });
    if (clause.source_url) {
      const line = el('div');
      line.innerHTML = '<b>' + esc(t('source')) + ':</b> <a href="' +
        esc(clause.source_url) + '" target="_blank" rel="noopener" class="link">' +
        esc(clause.source_url) + '</a>';
      meta.append(line);
    }
    $('#v-page').src = '/api/page/' + clause.page_id + '/image?clause=' + clause.id;
  } catch (error) {
    $('#v-text').textContent = t('clauseFailed') + error.message;
  }
}

function closeViewer() {
  $('#viewer').classList.add('hidden');
  document.querySelector('.shell').classList.remove('with-viewer');
}

function selectionText() {
  const selection = window.getSelection();
  if (!selection || selection.isCollapsed) return '';
  const text = selection.toString().trim();
  return text.length > 3 ? text : '';
}

/* ---------------------------------------------------------- note dialog */
let noteResolve = null;

function noteDialog(title, quote) {
  $('#note-heading').textContent = title || t('noteHeading');
  $('#note-quote').textContent = quote ? '“' + quote + '”' : '';
  $('#note-text').value = '';
  $('#note-text').setAttribute('placeholder', t('notePlaceholder'));
  $('#note-dialog').classList.remove('hidden');
  $('#note-text').focus();
  return new Promise((resolve) => { noteResolve = resolve; });
}

function closeNote(value) {
  $('#note-dialog').classList.add('hidden');
  if (noteResolve) { noteResolve(value); noteResolve = null; }
}

/* ------------------------------------------------------------ batch upload */
const SHARED_FIELDS = ['code_name', 'publisher', 'edition', 'year', 'language',
  'source_url', 'access_rights', 'confidence'];

function cleanName(name) {
  return String(name || '').replace(/\.pdf$/i, '').replace(/[_]+/g, ' ').trim();
}

const JOB_POLL_MS = 700;
let jobTimer = null;
let jobRunning = false;

function stageText(job) {
  if (job.status === 'queued') return t('jobQueued');
  if (job.status === 'done') return t('jobDone');
  if (job.status === 'failed') return t('jobFailed');
  if (job.stage === 'reading') return t('jobReading');
  if (job.stage === 'indexing') return t('jobIndexing');
  return t('jobWorking');
}

function renderJobs(jobs) {
  const box = $('#upload-results');
  if (!box) return;
  box.innerHTML = '';
  if (!jobs || !jobs.length) return;
  box.append(el('div', 'section-title', t('uploadResults')));
  jobs.forEach((job) => {
    const row = el('div', 'job-row' + (job.status === 'failed' ? ' bad'
      : job.status === 'done' ? ' good' : ''));
    const top = el('div', 'job-top');
    top.append(el('span', 'job-name', esc(job.name)));
    top.append(el('span', 'job-stage', esc(stageText(job))));
    if (job.seconds) top.append(el('span', 'job-time', job.seconds + 's'));
    row.append(top);

    const total = job.pages_total || 0;
    const done = job.pages_done || 0;
    const bar = el('div', 'job-bar');
    const fill = el('div', 'job-fill' + (total ? '' : ' moving'));
    if (total) fill.style.width = Math.min(100, Math.round((done * 100) / total)) + '%';
    bar.append(fill);
    row.append(bar);

    const meta = [];
    if (total) meta.push(done + ' / ' + total + ' ' + t('pagesWord'));
    if (job.clauses) meta.push(job.clauses + ' ' + t('clausesWord'));
    if (job.ocr_pages) meta.push('OCR ' + job.ocr_pages);
    if (job.duplicate_of) meta.push(t('duplicateNote') + ': ' + job.duplicate_of);
    if (job.error) {
      meta.push(state.lang === 'ar' && job.error_ar ? job.error_ar : job.error);
    }
    if (meta.length) row.append(el('div', 'job-meta', esc(meta.join(' · '))));

    if (job.status === 'failed') {
      const retry = el('button', 'ghost small', t('jobRetry'));
      retry.onclick = async () => {
        retry.disabled = true;
        try { await api('/api/jobs/' + job.id + '/retry', { method: 'POST' }); }
        catch (error) { /* the row stays; the next poll shows why */ }
        pollJobs();
      };
      row.append(retry);
    }
    box.append(row);
  });
}

async function pollJobs() {
  let payload;
  try {
    payload = await api('/api/jobs');
  } catch (error) {
    return null;
  }
  renderJobs(payload.jobs || []);
  const active = !!payload.active;
  if (active && !jobTimer) jobTimer = setInterval(pollJobs, JOB_POLL_MS);
  if (!active && jobTimer) {
    clearInterval(jobTimer);
    jobTimer = null;
  }
  if (jobRunning && !active) {
    jobRunning = false;
    const finished = (payload.jobs || []).filter((job) => job.status === 'done');
    const broken = (payload.jobs || []).filter((job) => job.status === 'failed');
    const line = $('#upload-status');
    if (line) {
      line.textContent = t('indexedCount') + ' ' + finished.length + ' / ' +
        (payload.jobs || []).length +
        (broken.length ? ' · ' + broken.length + ' ' + t('jobFailedWord') : '');
    }
    render();
  }
  jobRunning = active || jobRunning;
  return payload;
}

async function queueFiles(files, fields) {
  const body = new FormData();
  files.forEach((file) => body.append('file', file));
  if (files.length === 1) {
    body.append('title', fields.title || cleanName(files[0].name));
  } else if (fields.title) {
    body.append('title', fields.title);
  }
  SHARED_FIELDS.forEach((key) => {
    if (fields[key]) body.append(key, fields[key]);
  });
  const answer = await api('/api/upload', { method: 'POST', body: body });
  jobRunning = true;
  renderJobs(answer.jobs || []);
  if (!jobTimer) jobTimer = setInterval(pollJobs, JOB_POLL_MS);
  return answer;
}

/* ---------------------------------------------------------------- wiring */
$('#nav').addEventListener('click', (event) => {
  const button = event.target.closest('button[data-view]');
  if (button) setView(button.dataset.view);
});
$('#mobile-nav').addEventListener('click', (event) => {
  const button = event.target.closest('button[data-view]');
  if (button) setView(button.dataset.view);
});

$('#q').addEventListener('keydown', (event) => {
  if (event.key !== 'Enter') return;
  state.query = event.target.value.trim();
  if (!state.query) return;
  setView('search');
});

$('#btn-compare').onclick = () => {
  state.query = $('#q').value.trim();
  if (state.query) setView('compare');
};
$('#v-close').onclick = closeViewer;
$('#btn-upload').onclick = () => $('#modal').classList.remove('hidden');
$('#m-close').onclick = () => $('#modal').classList.add('hidden');
$('#fab-ai').onclick = () => openAi();
$('#ai-close').onclick = closeAi;
$('#lang-toggle').onclick = toggleLanguage;
$('#ai-form').addEventListener('submit', (event) => {
  event.preventDefault();
  const question = $('#ai-input').value.trim();
  if (!question) return;
  ask(question);
});
$('#note-close').onclick = () => closeNote(null);
$('#note-save').onclick = () => {
  const text = $('#note-text').value.trim();
  closeNote(text || null);
};

$('#v-star').onclick = () => saveItem({
  kind: 'star', clause_id: openClauseId, page_id: openPageId,
  title: (openItem && openItem.title) || '',
}, $('#v-star'));

$('#v-highlight').onclick = async () => {
  const quote = selectionText() ||
    ((openItem && (openItem.body || openItem.page_text)) || '').slice(0, 400);
  if (!quote) return;
  await saveItem({
    kind: 'highlight', clause_id: openClauseId, page_id: openPageId,
    quote: quote, title: (openItem && openItem.title) || '',
  }, $('#v-highlight'));
};

$('#v-note').onclick = async () => {
  const quote = selectionText();
  const text = await noteDialog((openItem && openItem.title) || t('noteHeading'), quote);
  if (!text) return;
  await saveItem({
    kind: 'note', clause_id: openClauseId, page_id: openPageId,
    note: text, quote: quote, title: (openItem && openItem.title) || '',
  }, $('#v-note'));
};

$('#v-shot').onclick = () => saveItem({
  kind: 'screenshot', clause_id: openClauseId, page_id: openPageId,
  title: (openItem && openItem.title) || '',
}, $('#v-shot'));

$('#upload-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const form = event.target;
  const input = form.querySelector('input[type=file]');
  const files = Array.from(input.files || []);
  const status = $('#upload-status');
  const button = $('#upload-go');
  if (!files.length) {
    status.textContent = t('chooseFileFirst');
    return;
  }
  const data = new FormData(form);
  const fields = { title: (data.get('title') || '').trim() };
  SHARED_FIELDS.forEach((key) => {
    fields[key] = (data.get(key) || '').toString().trim();
  });
  button.disabled = true;
  status.textContent = t('queuedCount') + ' ' + files.length;
  try {
    await queueFiles(files, fields);
    form.reset();
    status.textContent = t('queueRunning') + ' ' + files.length;
  } catch (error) {
    status.textContent = errorText(error);
  } finally {
    button.disabled = false;
  }
});

['dragenter', 'dragover'].forEach((name) => {
  window.addEventListener(name, (event) => {
    if (!event.dataTransfer || !Array.from(event.dataTransfer.types || [])
      .includes('Files')) return;
    event.preventDefault();
    $('#modal').classList.remove('hidden');
    $('#modal').classList.add('dropping');
  });
});
window.addEventListener('dragleave', (event) => {
  if (event.relatedTarget) return;
  $('#modal').classList.remove('dropping');
});
window.addEventListener('drop', (event) => {
  if (!event.dataTransfer || !event.dataTransfer.files.length) return;
  event.preventDefault();
  $('#modal').classList.remove('dropping');
  const input = $('#upload-form').querySelector('input[type=file]');
  try {
    input.files = event.dataTransfer.files;
  } catch (error) {
    /* some browsers refuse a programmatic file list; the picker still works */
  }
  $('#upload-status').textContent = event.dataTransfer.files.length + ' — ' +
    t('readyToIndex');
});

/* ------------------------------------------------------- install as an app */
let installPrompt = null;

window.addEventListener('beforeinstallprompt', (event) => {
  event.preventDefault();
  installPrompt = event;
  const button = $('#btn-install');
  button.classList.remove('hidden');
  button.onclick = async () => {
    if (!installPrompt) return;
    installPrompt.prompt();
    const choice = await installPrompt.userChoice;
    if (choice.outcome === 'accepted') button.classList.add('hidden');
    installPrompt = null;
  };
});

window.addEventListener('appinstalled', () => {
  $('#btn-install').classList.add('hidden');
});

if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(() => {});
  });
}

const isIos = /iphone|ipad|ipod/i.test(navigator.userAgent);
const standalone = window.matchMedia('(display-mode: standalone)').matches ||
  navigator.standalone === true;
if (isIos && !standalone) {
  const button = $('#btn-install');
  button.classList.remove('hidden');
  button.onclick = () => alert(t('iosInstall'));
}

/* --------------------------------------------------- open on your phone */
async function renderPhone(view) {
  view.append(el('h1', 'h1', esc(t('phoneTitle'))));
  view.append(el('p', 'sub', esc(t('phoneLead'))));
  const body = el('div', 'phone-body');
  view.append(body);
  await fillPhone(body);
}

async function fillPhone(body) {
  body.innerHTML = '';
  let info = { enabled: false, addresses: [], network: true, port: 0 };
  try {
    info = await api('/api/lan');
  } catch (error) {
    info = { enabled: false, addresses: [], network: true, port: 0 };
  }
  const arabic = state.lang === 'ar';
  const primary = (info.addresses || [])[0] || null;

  if (!info.enabled) {
    body.append(el('p', 'phone-state', esc(t('phoneOffLine'))));
    if (info.network === false) {
      body.append(el('p', 'phone-note', esc(t('phoneNoNetwork'))));
    }
    const open = el('button', 'primary', esc(t('phoneOpen')));
    open.onclick = async () => {
      open.disabled = true;
      open.textContent = t('phoneOpening');
      try {
        await api('/api/lan/toggle', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ enabled: true }),
        });
      } catch (error) {
        body.append(el('p', 'phone-error', esc(t('phoneFailed') + error.message)));
      }
      await fillPhone(body);
    };
    const openRow = el('div', 'phone-actions');
    openRow.append(open);
    body.append(openRow);
  } else if (primary) {
    const card = el('div', 'phone-card');
    card.append(el('div', 'phone-label', esc(t('phoneType'))));
    const line = el('div', 'phone-line');
    const field = document.createElement('input');
    field.className = 'phone-url';
    field.type = 'text';
    field.readOnly = true;
    field.value = primary.url;
    field.onclick = () => field.select();
    line.append(field);
    const copy = el('button', 'ghost small', esc(t('phoneCopy')));
    copy.onclick = async () => {
      try {
        await navigator.clipboard.writeText(primary.url);
      } catch (error) {
        field.select();
        try { document.execCommand('copy'); } catch (ignored) {}
      }
      copy.textContent = t('phoneCopied');
      setTimeout(() => { copy.textContent = t('phoneCopy'); }, 2000);
    };
    line.append(copy);
    card.append(line);
    card.append(el('div', 'phone-label', esc(t('phoneOrScan'))));
    const code = el('img', 'phone-qr');
    code.src = '/api/lan/qr.png?u=' + encodeURIComponent(primary.url);
    code.alt = primary.url;
    card.append(code);
    body.append(card);

    const others = (info.addresses || []).slice(1);
    if (others.length) {
      const box = el('div', 'phone-others');
      box.append(el('div', 'phone-label', esc(t('phoneAlso'))));
      others.forEach((item) => {
        box.append(el('div', 'phone-alt', esc(item.url)));
      });
      body.append(box);
    }

    const close = el('button', 'ghost', esc(t('phoneClose')));
    close.onclick = async () => {
      close.disabled = true;
      close.textContent = t('phoneClosing');
      try {
        await api('/api/lan/toggle', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ enabled: false }),
        });
      } catch (error) {
        body.append(el('p', 'phone-error', esc(t('phoneFailed') + error.message)));
      }
      await fillPhone(body);
    };
    const closeRow = el('div', 'phone-actions');
    closeRow.append(close);
    body.append(closeRow);
  }

  const risk = el('div', 'phone-risk');
  risk.append(el('b', null, arabic ? 'خلي بالك' : 'Before you turn it on'));
  risk.append(el('span', null, esc(t('phoneRisk'))));
  body.append(risk);
  body.append(el('p', 'phone-note', esc(t('phoneFirewall'))));
}

/* -------------------------------------------------------------- what's new */
function clockText(ms) {
  const when = new Date(ms || Date.now());
  const pad = (n) => (n < 10 ? '0' + n : '' + n);
  return pad(when.getHours()) + ':' + pad(when.getMinutes());
}

/* a live check: no cache anywhere in the path, so the answer is now */
async function checkUpdateLive() {
  try {
    return await api('/api/update?fresh=1');
  } catch (error) {
    return { checked: false, available: false, current: '', version: '',
      zip: '', notes: '', error: error.message || 'unreachable' };
  }
}

async function renderWhatsNew(view) {
  view.append(el('h1', 'h1', esc(t('whatsNewTitle'))));
  view.append(el('p', 'sub', esc(t('whatsNewLead'))));
  const status = el('div', 'cl-status');
  view.append(status);
  view.append(el('p', 'cl-self', esc(t('whatsNewSelfUpdate'))));
  const list = el('div', 'changelog');
  view.append(list);
  await fillWhatsNew(status, list);
}

async function fillWhatsNew(status, list) {
  status.innerHTML = '';
  status.append(el('span', 'cl-check', esc(t('whatsNewChecking'))));
  const both = await Promise.all([
    api('/api/changelog').catch(() => ({ current: '', versions: [] })),
    checkUpdateLive(),
  ]);
  const data = both[0];
  const info = both[1];
  if (info && info.checked) updateInfo = info;
  status.innerHTML = '';
  if (info && info.checked) {
    const stamp = el('span', 'cl-check', esc(t('whatsNewChecked')));
    stamp.append(el('span', 'cl-check-time', esc(clockText(info.checked_at))));
    status.append(stamp);
  } else {
    status.append(el('span', 'cl-check failed', esc(t('whatsNewCheckFailed'))));
  }
  const again = el('button', 'ghost small', esc(t('whatsNewRecheck')));
  again.onclick = () => fillWhatsNew(status, list);
  status.append(again);
  renderChangelog(list, data, info);
}

function renderChangelog(list, data, info) {
  list.innerHTML = '';
  const arabic = state.lang === 'ar';
  const running = (data && data.current) ||
    (state.stats && state.stats.version) || '';
  const live = !!(info && info.checked);
  const available = (live && info.available) ? info.version : '';
  const notes = (live && info.notes) ? info.notes : '';
  const versions = (data && data.versions) || [];

  const card = (version, items, isAvailable) => {
    const box = el('div', 'cl-item' + (version === running ? ' current' : ''));
    const head = el('div', 'cl-head');
    head.append(el('span', 'cl-ver', esc(version)));
    if (version === running) {
      head.append(el('span', 'cl-badge current', esc(t('whatsNewCurrent'))));
    }
    if (isAvailable) {
      head.append(el('span', 'cl-badge available', esc(t('whatsNewAvailable'))));
    }
    box.append(head);
    const ul = el('ul', 'cl-list');
    (items || []).forEach((item) => {
      const text = arabic ? (item.ar || item.en) : (item.en || item.ar);
      if (text) ul.append(el('li', null, esc(text)));
    });
    if (ul.children.length) box.append(ul);
    if (isAvailable) {
      if (notes) {
        box.append(el('p', 'cl-notes',
          '<b>' + esc(t('whatsNewNotes')) + '</b>' + esc(notes)));
      }
      const actions = el('div', 'cl-actions');
      const button = el('button', 'primary', esc(t('updateNow') + version));
      button.onclick = () => applyUpdate(button);
      actions.append(button);
      box.append(actions);
    }
    return box;
  };

  const known = versions.some((entry) => entry.version === available);
  if (available && !known) list.append(card(available, [], true));
  versions.forEach((entry) => list.append(
    card(entry.version, entry.items, !!available && entry.version === available)));
  if (!versions.length && !available) {
    list.append(el('div', 'empty-state', esc(t('whatsNewEmpty'))));
  }
}

/* ---------------------------------------------------------------- updates */
let updateInfo = null;

async function applyUpdate(button) {
  if (!updateInfo || !updateInfo.available) return;
  const target = button || $('#update-chip');
  const label = target.textContent;
  target.textContent = t('updateApplying');
  target.disabled = true;
  try {
    await api('/api/update/apply', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ restart: true }),
    });
    target.textContent = t('updateRestarting');
    // the server restarts itself; wait for it to answer, then come back on
    // the new version, on this screen, with it marked as the one he is on
    let tries = 0;
    const wait = setInterval(async () => {
      tries += 1;
      try {
        const stats = await api('/api/stats');
        if (stats && stats.version) {
          clearInterval(wait);
          window.location.replace('/?view=whatsnew');
        }
      } catch (error) {
        if (tries > 40) {
          clearInterval(wait);
          window.location.replace('/?view=whatsnew');
        }
      }
    }, 700);
  } catch (error) {
    target.textContent = t('updateFailed') + error.message;
    target.disabled = false;
    setTimeout(() => { target.textContent = label; }, 5000);
  }
}

async function checkForUpdate() {
  try {
    const info = await api('/api/update?fresh=1');
    updateInfo = info;
    if (!info.available) return;
    const button = $('#update-chip');
    button.classList.remove('hidden');
    button.textContent = t('updateAvailable') + ' ' + info.version;
    // read what changed first; the update button is on that screen
    button.onclick = () => setView('whatsnew');
  } catch (error) {
    /* offline, or the repository is unreachable: the app carries on */
  }
}

/* ------------------------------------------------------------------ boot */
const bootParams = new URLSearchParams(window.location.search);
if (bootParams.get('lang') === 'ar') state.lang = 'ar';
if (bootParams.get('lang') === 'en') state.lang = 'en';
applyLanguage();

api('/api/stats').then((stats) => {
  state.stats = stats;
  state.documents = stats.documents || [];
  $('#status-text').textContent = (stats.document_count || 0) + ' · ' +
    t('localOnly');
  const versionLine = $('#version-line');
  if (versionLine) {
    versionLine.textContent = 'v' + (stats.version || '') +
      (stats.ocr ? '' : ' · OCR off');
    versionLine.title = t('whatsNewTitle');
    versionLine.onclick = () => setView('whatsnew');
  }
  checkForUpdate();
  pollJobs();
  const params = bootParams;
  const query = (params.get('q') || '').trim();
  const wanted = (params.get('view') || '').trim();
  const screens = ['dashboard', 'search', 'systems', 'system', 'library',
    'compare', 'saved', 'whatsnew', 'phone'];
  if (query) {
    state.query = query;
    $('#q').value = query;
  }
  if (wanted === 'ai') {
    render();
    openAi(query || '');
    return;
  }
  if (wanted && screens.indexOf(wanted) >= 0) {
    if (wanted === 'system' && params.get('key')) state.system = params.get('key');
    if (wanted === 'compare' && params.get('mode')) state.cmpMode = params.get('mode');
    if (wanted === 'saved' && params.get('kind')) state.savedKind = params.get('kind');
    setView(wanted);
    return;
  }
  if (query) {
    setView('search');
    return;
  }
  render();
}).catch(() => {
  $('#status-text').textContent = t('serverDown');
});
