# آموزش QuickDesign

یک سایت استاتیک و فارسی برای آموزش QuickDesign، با ساختار و ظاهری شبیه
مستندات Bootstrap. هر دسته از ویژگی‌ها یک صفحه‌ی جدا دارد و هر ویژگی با
سینتکس و نتیجه‌ی زنده نشان داده می‌شود.

## دیدن سایت

فایل `index.html` را مستقیم در مرورگر باز کنید. هیچ سرور یا ابزاری لازم نیست.

## ساختار

```
learning/
├── index.html            صفحه‌ی خانه
├── getting-started.html  شروع سریع
├── syntax.html           ساختار کلاس
├── reference.html        مرجع سینتکس (جدول بدون مثال)
├── colors.html           رنگ‌ها
├── sizing.html           اندازه‌ها
├── spacing.html          فاصله‌ها
├── text.html             متن و تایپوگرافی
├── lists.html            لیست‌ها
├── inheritance.html      ارث‌بری
├── borders.html          حاشیه و خط دور
├── shadows.html          سایه
├── dividers.html         جداکننده و رینگ
├── tables.html           جدول‌ها
├── gradient.html         گرادیانت
├── bg-image.html         تصویر پس‌زمینه
├── filters.html          فیلترها
├── transforms.html       تبدیل‌ها
├── interaction.html      تعامل و شفافیت
├── containers.html       کانتینر
├── layout.html           جای‌گذاری و لایه‌ها
├── flex.html             فلکس
├── flex-properties.html  ویژگی‌های فلکس
├── grid.html             گرید
├── display.html          نمایش
├── buttons.html          دکمه‌ها
├── forms.html            فرم‌ها
├── theme.html            تم روشن/تاریک
├── variants.html         واریانت‌ها
├── examples.html         مثال‌های کامل
├── build.py              سازنده‌ی سایت
└── assets/
    ├── docs.css          ظاهر خود سایت مستندات
    ├── docs.js           منو، کپی کد و فهرست صفحه
    ├── pattern.svg       تصویر نمونه برای مثال‌های پس‌زمینه
    └── quickdesign.css   CSS تولیدشده برای مثال‌های زنده
```

## ویرایش و بازسازی

محتوای صفحه‌ها داخل `build.py` است. بعد از هر تغییر:

```bash
python3 learning/build.py
```

این اسکریپت صفحه‌های HTML را بازنویسی می‌کند و `assets/quickdesign.css` را از
دقیقاً همان کلاس‌هایی می‌سازد که در مثال‌ها استفاده شده‌اند. بنابراین مثال‌ها
با خروجی واقعی QuickDesign رندر می‌شوند.

> `assets/quickdesign.css` را دستی ویرایش نکنید؛ با هر بار اجرای `build.py`
> از نو ساخته می‌شود.
