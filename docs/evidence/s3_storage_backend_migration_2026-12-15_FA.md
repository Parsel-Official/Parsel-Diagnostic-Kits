# تغییر backend ذخیره‌سازی شیء برای محیط توسعه/CI — ۱۵ دسامبر ۲۰۲۶

## علت تغییر

اجرای اولیه CI با خطای pull access denied برای تصویر Docker Hub با نام minio/minio متوقف شد. این خطا ناشی از کد Parsel نبود؛ image upstream از Docker Hub قابل دریافت نبود. توزیع community upstream MinIO نیز در سال ۲۰۲۶ تغییر کرده و تصاویر عمومی قبلی قابل اتکا نیستند.

## تصمیم

برای محیط توسعه و CI از PGSTY Silo استفاده شد:
- پروژه مستقل و community-maintained که از کد MinIO منشعب شده است؛
- حفظ S3 API و متغیرهای سازگاری MINIO_* طبق مستندات پروژه؛
- image پین‌شده: docker.io/pgsty/silo:RELEASE.2026-12-07T07-00-00Z؛
- endpoint داخلی Compose: http://silo:9000؛
- endpoint میزبان CI: http://127.0.0.1:9000.

منابع:
- [PGSTY Silo repository and compatibility statement](https://github.com/pgsty/silo)
- [PGSTY Silo documentation](https://silo.pgsty.com/docs/)
- [PGSTY Silo container deployment](https://silo.pgsty.com/operations/deployments/baremetal-deploy-minio-as-a-container/)
- [MinIO Docker quickstart](https://github.com/minio/minio/blob/master/docs/docker/README.md)

## محدوده و محدودیت

این تغییر به معنی استفاده از upstream MinIO نیست؛ Silo یک fork مستقل و دارای مجوز AGPL-3.0 است. استفاده از آن در محیط توسعه/CI برای آزمون S3 API است. پیش از توزیع یا استقرار تولیدی، بازبینی حقوقی مجوز، ارزیابی امنیتی، pin کردن digest، TLS، کنترل دسترسی، backup/restore و آزمون بازیابی الزامی است.

آزمون integration فقط رفتار S3 مورد نیاز برنامه را می‌سنجد: ایجاد/دسترسی bucket، upload و download و برابری byte-for-byte. این آزمون جایگزین آزمون production یا ارزیابی کامل سازگاری همه قابلیت‌های MinIO نیست.
