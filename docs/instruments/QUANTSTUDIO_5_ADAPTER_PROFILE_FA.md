# پروفایل آداپتر دستگاه — Applied Biosystems QuantStudio 5

وضعیت: پروفایل مرجع توسعه؛ سازگاری عملیاتی هنوز با فایل واقعی دستگاه تأیید نشده است.
نسخه پروفایل: 0.1
تاریخ: ۱۵ دسامبر ۲۰۲۶

## 1. انتخاب دستگاه

دستگاه مبنای توسعه اولیه Parsel، **Applied Biosystems QuantStudio 5، پیکربندی 96-well** از Thermo Fisher Scientific است.

دلیل انتخاب:
- برای این مدل صفحه عرضه/استعلام در بازار تجهیزات آزمایشگاهی ایران پیدا شده است؛ این شاهد عرضه فروشنده است، نه آمار فراوانی نصب یا سهم بازار.
- Thermo Fisher راهنمای فنی رسمی برای سیستم‌های QuantStudio 3 و 5 منتشر کرده که ساختار فایل‌های import/export و ابزار خط فرمان را توضیح می‌دهد.
- نرم‌افزار Design and Analysis برای این خانواده فایل native آزمایش و خروجی‌های قابل‌مصرف در workflowهای نرم‌افزاری ارائه می‌کند.

## 2. مرز پشتیبانی

| مورد | تصمیم پروفایل |
|---|---|
| سازنده | Applied Biosystems / Thermo Fisher Scientific |
| مدل | QuantStudio 5 |
| پیکربندی هدف | 96-well |
| نرم‌افزار | QuantStudio Design and Analysis Desktop Software |
| فایل native | EDS؛ نگهداری برای provenance و بازبینی |
| exportهای هدف برای توسعه | CSV یا TXT از نرم‌افزار؛ RDML فقط در صورت تولید معتبر و نمونه‌برداری‌شده |
| داده موردنیاز برای QPCR-CURVE | مقادیر خام/آمپلیفیکیشن در سطح well و cycle |
| داده summary | Ct/Cq، sample, target, well و flags در صورت export |
| خروجی صرفاً Ct | برای inference منحنی کافی نیست و نباید به‌عنوان raw curve تفسیر شود |

## 3. قرارداد دریافت فایل

### 3.1 اصل provenance
1. فایل native یا فایل exportشده بدون دستکاری حفظ شود.
2. SHA-256 فایل اصلی قبل از parsing محاسبه و ثبت شود.
3. نام فایل، تاریخ export، نسخه نرم‌افزار، مدل دستگاه و شناسه run به‌عنوان metadata ثبت شوند.
4. هر تبدیل CSV/TXT/RDML باید parser version و profile version داشته باشد.
5. هر ستون ناشناخته در raw row حفظ شود؛ حذف بی‌صدا مجاز نیست.

### 3.2 جداسازی فایل‌ها
- .eds: فایل native آزمایش؛ در نسخه فعلی Parsel parser مستقیم EDS ادعا نمی‌شود.
- .csv / .txt: تنها پس از تعیین export configuration و تأیید header واقعی دستگاه parse می‌شوند.
- .rdml: فقط پس از اعتبارسنجی schema و نمونه واقعی؛ پسوند به‌تنهایی اثبات RDML معتبر نیست.
- PDF یا تصویر گزارش دستگاه، ورودی منحنی خام نیست.

### 3.3 حداقل metadata لازم
instrument_vendor, instrument_model, software_name, software_version, run_id, plate_id, well_id, sample_id, target, dye, assay_id, export_format, export_timestamp, source_sha256.

در صورت نبود metadata، مقدار ساختگی تولید نمی‌شود؛ رکورد incomplete علامت‌گذاری یا برای workflow نیازمند آن رد می‌شود.

## 4. نگاشت داده به مدل QPCR-CURVE

مدل پژوهشی فعلی QPCR-CURVE انتظار 40 مقدار چرخه‌ای Cyc1..Cyc40 و metadataهای card, dye, position را دارد. این schema معادل schema خروجی QuantStudio نیست.

بنابراین adapter باید دو لایه داشته باشد:
1. **Vendor parser:** استخراج بدون اتلاف داده‌های cycle/well از export واقعی QuantStudio 5 و نگهداری metadata و raw row.
2. **Model mapper:** تبدیل به schema مدل فقط پس از تعیین سازگاری تعداد چرخه، نوع سیگنال، dye/target، baseline handling و normalization.

اگر تعداد چرخه، تعریف سیگنال یا preprocessing با training manifest مدل هم‌خوان نباشد، inference باید رد شود؛ نباید cycleها را truncate، pad یا به‌صورت حدسی rescale کرد.

به‌ویژه، Ctهای exportشده از نرم‌افزار دستگاه نباید با predicted_ct مدل جایگزین یا مخلوط شوند. هر دو باید با نام و provenance جداگانه نگهداری شوند.

## 5. توسعه مرحله‌ای آداپتر

| مرحله | کار | معیار تکمیل |
|---|---|---|
| A | تعریف profile و metadata | همین سند و profile ID ثبت شود |
| B | دریافت نمونه export واقعی | حداقل یک export با raw/amplification data و یک summary export، با مجوز استفاده |
| C | استخراج schema | header، delimiter، encoding، decimal separator، missing values و cycle columns مستند شوند |
| D | پیاده‌سازی parser اختصاصی | parse deterministic، حفظ raw fields و خطاهای صریح |
| E | تست fixture | golden fixture مستعارسازی‌شده و تست‌های round-trip/schema |
| F | نگاشت به QPCR-CURVE | سازگاری با training schema و manifest اثبات شود |
| G | آزمون دستگاهی | مقایسه با نرم‌افزار QuantStudio و بازبینی مسئول آزمایشگاه |

## 6. تست‌های الزامی
- CSV/TXT با encoding و delimiter معتبر و نامعتبر.
- فایل خالی، header ناقص، ستون cycle تکراری و cycle ناقص.
- missing/Undetermined Ct بدون تبدیل به صفر.
- raw fluorescence در برابر normalized/amplification data با شناسه جدا.
- چند target و چند dye برای یک well.
- عدم اختلاط Ct گزارش‌شده دستگاه با Ct پیش‌بینی‌شده مدل.
- حفظ SHA-256، run/well IDs و raw row.
- رد فایل با تعداد چرخه یا feature schema ناسازگار با manifest مدل.
- عدم پذیرش patient/sample outputs در ماژول HIV-DILUTION.

## 7. شکاف‌های باز
- نمونه واقعی QuantStudio 5 هنوز در اختیار تیم نیست.
- نسخه نرم‌افزار و export configuration تعیین نشده است.
- parser اختصاصی QuantStudio 5 هنوز نوشته و با fixture واقعی تست نشده است.
- سازگاری مدل پژوهشی فعلی با داده QuantStudio 5 اثبات نشده است.
- هیچ آزمایشگاه هدف یا تأیید مسئول فنی وجود ندارد.

تا بسته‌شدن این شکاف‌ها، وضعیت آداپتر **provisional / not validated** است و محصول نباید «سازگار با QuantStudio 5» به‌صورت ادعای عملیاتی/تجاری معرفی شود.

## 8. منابع
1. [Thermo Fisher — QuantStudio Design and Analysis Software Command-Line Application User Guide, MAN0010409](https://documents.thermofisher.com/TFS-Assets/LSG/manuals/MAN0010409_QuantStudio_CLA_UG.pdf)
2. [QuantStudio Design and Analysis Desktop Software User Guide, MAN0010408](https://warwick.ac.uk/fac/sci/lifesci/tic/genomics/rtpcr/man0010408_quantstudiodesign_analysis_desktop_software_ug.pdf)
3. [نمونه فهرست عرضه QuantStudio 5 در بازار ایران — مبناژن](https://www.mabnamed.com/products/1451)