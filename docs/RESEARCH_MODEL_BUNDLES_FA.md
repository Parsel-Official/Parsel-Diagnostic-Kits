# بسته‌بندی مدل‌های پژوهشی برای استقرار محلی و تحویل

این راهنما برای آماده‌سازی artifactهای دو ماژول پژوهشی در مسیرهایی است که API و Docker Compose مصرف می‌کنند. فایل‌های مدل به‌صورت runtime artifact نگهداری می‌شوند و نباید وارد Git شوند.

## پیش‌نیازها

- نصب پروژه با وابستگی‌های آموزش: `python -m pip install -e ".[dev,training]"`
- وجود artifactهای منبع qPCR در `artifacts/qpcr_curves_public_eval/` شامل manifest و یک جفت classifier/regressor پشتیبانی‌شده.
- وجود artifactهای منبع HIV در `artifacts/hiv_standard/` شامل `model.joblib` و `manifest.json`.

## ساخت بسته‌های runtime

از ریشه مخزن اجرا کنید:

```powershell
python scripts/package_research_models.py --source-root artifacts --output-root data/models --overwrite
```

اسکریپت قبل از اعلام موفقیت، manifestها و checksum مدل‌ها را از طریق همان loaderهای مورد استفاده API بررسی می‌کند. خروجی باید شامل این مسیرها باشد:

- `data/models/qpcr_curve/manifest.json` و دو artifact مدل
- `data/models/hiv_standard/manifest.json` و artifact مدل

گزینه `--overwrite` فقط دو پوشه خروجی همین ماژول‌ها را جایگزین می‌کند. مسیرهای منبع را بررسی کنید؛ از اجرای اسکریپت با مسیر خروجی نامرتبط خودداری کنید.

## پیکربندی API

مقادیر پیش‌فرض تنظیمات محلی:

- `MODEL_PATH=data/models`
- `QPCR_CURVE_MANIFEST_PATH=data/models/qpcr_curve/manifest.json`
- `HIV_STANDARD_MANIFEST_PATH=data/models/hiv_standard/manifest.json`

در Docker Compose این مسیرها به `/data/models` نگاشت شده و پوشه `data` میزبان به کانتینر متصل می‌شود. بنابراین بسته‌های runtime باید پیش از اجرای API روی میزبان در مسیر `data/models` قرار گرفته باشند.

## آزمون بسته و API

پس از بسته‌بندی:

```powershell
python scripts/run_qpcr_api_relevant_environment_smoke.py
python scripts/run_hiv_api_relevant_environment_smoke.py
```

این smoke testها مسیر HTTP، اعتبارسنجی manifest و checksum، کنترل ورودی و ثبت audit را در محیط تست بررسی می‌کنند. برای بررسی سریع‌تر نیز مجموعه تست‌های مخزن را اجرا کنید:

```powershell
python -m ruff check src tests scripts
python -m pytest -q
docker compose config --quiet
```

## نکات تحویل

- پوشه‌های runtime زیر `data/models` و فایل‌های `.joblib` محلی هستند و به Git commit نمی‌شوند؛ برای هر محیط مقصد باید بسته‌ها به‌صورت کنترل‌شده منتقل و checksum آن‌ها دوباره بررسی شود.
- فایل‌های مدل را از منبع معتبر همین پروژه بگیرید؛ مدل‌های qPCR و HIV دو ماژول مستقل با schema و preprocessing جداگانه‌اند.
- ماژول QPCR-CURVE خروجی الگوی amplification و Ct اکتشافی می‌دهد؛ `ct_use_permitted=false` باقی می‌ماند.
- ماژول HIV-DILUTION فقط برای ردیف‌های استاندارد رقت با `type=std` است و برای نمونه بیمار یا تخمین بار ویروسی بیمار طراحی نشده است.
- endpointها در `/api/v1/research-models/qpcr-curve` و `/api/v1/research-models/hiv-dilution` قرار دارند و دسترسی آن‌ها به مجوز `ML_MANAGE` نیاز دارد؛ خارج از development، محدودیت platform-admin نیز روی router اعمال می‌شود.
- فایل `.env` و رمزهای محیط مقصد را در بسته قابل اشتراک یا Git قرار ندهید. برای استقرار واقعی، مقادیر یکتای محیط مقصد را از مسیر امن تزریق کنید.
- این بسته‌بندی، آمادگی artifact و مسیر نرم‌افزاری را بررسی می‌کند؛ به‌تنهایی مجوز استفاده تشخیصی یا ادعای اعتبار بالینی ایجاد نمی‌کند.
