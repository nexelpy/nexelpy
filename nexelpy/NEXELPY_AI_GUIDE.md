# NexelPy — راهنمای AI برای ساخت اپلیکیشن

این سند برای این است که در ابتدای هر پروژه به AI داده شود تا AI با APIهای واقعی NexelPy کد بنویسد و از ساختن کلاس/متد/الگوی خیالی جلوگیری کند.

> **قاعدهٔ طلایی:** هر چیزی که در این سند یا کد منبع NexelPy مستند نشده، حدس زده نشود. اگر API موردنیاز پیدا نشد، AI باید از کاربر بپرسد یا کد منبع نصب‌شده را بخواند.

---

## 1) هویت و نسخه

| مورد | مقدار |
|---|---|
| نام فریمورک | NexelPy |
| نسخهٔ این راهنما | `1.16.16` |
| زبان | Python |
| حداقل نسخهٔ Python | `3.8+` |
| وب‌سرور پایه | Starlette (ASGI) |
| سرور توسعه/تولید | Uvicorn |
| ORM | Piccolo ORM (`piccolo>=1.0`) |
| رمزنگاری | `cryptography>=39.0` |
| خروجی ترمینال | `rich>=13.0` |
| وب‌سایت | https://nexelpy.net |
| مخزن | https://github.com/Nexelpy/nexelpy |

وابستگی‌های اصلی (`pyproject.toml`):

```text
starlette>=0.27
uvicorn>=0.23
cryptography>=39.0
rich>=13.0
piccolo>=1.0
```

**نکتهٔ نسخه:** API ممکن است بین نسخه‌ها تغییر کند. قبل از استفاده از قابلیت‌های جدید، نسخهٔ نصب‌شده را بررسی کن:

```bash
python3 -c "import importlib.metadata as m; print(m.version('nexelpy'))"
```

---

## 2) شروع سریع کامل

یک فایل `main.py` بساز و دقیقاً همین ساختار را رعایت کن:

```python
from nexelpy import Nexelpy, View

app = Nexelpy(__file__)


@app.route("/")
async def home():
    x = View(__file__, title="My NexelPy App")
    x.h1("Hello from NexelPy")
    x.p("This page is built with Python.")
    return x.RESPONSE()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000)
```

اجرا:

```bash
python3 main.py
```

سپس در مرورگر:

```text
http://127.0.0.1:8000
```

نکات ضروری:

- همیشه `__file__` را به `Nexelpy(...)` بده؛ برای تشخیص مسیر پروژه و فایل‌ها لازم است.
- در فایل اصلی (`main.py`) از `@app.route(...)` استفاده کن.
- در فایل‌های دیگر پروژه از `@Route(...)` استفاده کن؛ نیازی به import دستی آن‌ها در `main.py` نیست.
- همهٔ handlerها باید `async def` باشند.
- خروجی handler باید یک Response باشد؛ معمولاً `return x.RESPONSE()`.

### قاعدهٔ سراسری: `__` یعنی `-`

در NexelPy در **نام attributeها و نام هدرها**، هر `__` (دو آندرلاین) به یک `-` (خط تیره) تبدیل می‌شود. این قانون در همه‌جا یکسان است:

```python
# HTML attributes
x.div(data__id="42", aria__label="Product")     # data-id="42" aria-label="Product"
x.button("hover", submenu__delay=200)           # submenu-delay="200"

# Headerها
x.Headers.add_raw_header(X__Custom__Header="value")  # X-Custom-Header: value
```

نکات:

- این تبدیل فقط روی **نام** attribute/header انجام می‌شود، نه روی مقدار آن.
- برای `class` از `Class` با حرف بزرگ استفاده کن (نه `class` که کلمهٔ رزرو Python است).
- یک `_` تنها تبدیل نمی‌شود؛ برای خط تیره باید `__` بنویسی.
- در QuickEvent هم attributeهای دارای خط تیره را با `__` بنویس: `submenu__delay=200` → `submenu-delay="200"`.

---

## 3) قواعد اصلی API

### 3.1. کلاس اصلی برنامه: `Nexelpy`

```python
from nexelpy import Nexelpy

app = Nexelpy(
    file=__file__,
    mountStatics=True,
    secretKey=None,
    ignore_watch_dirs=None,
)
```

امضا:

```python
Nexelpy(
    file=__file__,
    mountStatics=True,
    secretKey=None,
    ignore_watch_dirs=None,
)
```

| پارامتر | نوع | پیش‌فرض | رفتار |
|---|---|---|---|
| `file` | `str` | `__file__` فریمورک | مسیر فایل اصلی پروژه؛ عملاً همیشه `__file__` بده |
| `mountStatics` | `bool` | `True` | سرو کردن فایل‌های استاتیک؛ در تولید پشت Nginx می‌توان `False` کرد |
| `secretKey` | `bytes \| None` | `None` | کلید امنیتی؛ اگر ندهی از `NEXELPY_SECRET_KEY` یا کلید تصادفی Fernet استفاده می‌شود |
| `ignore_watch_dirs` | `str \| list[str] \| None` | `None` | پوشه‌هایی که reloader نباید watch کند |
| `domain` | `str \| None` | `None` | آدرس دامنهٔ سایت (مثل `"https://example.com"`) برای ساخت `<loc>` در `sitemap.xml` |

متدها:

```python
app.run(host="127.0.0.1", port=8000)
app.route(route="/", methods=["GET"], prefix="", sitemap=False)
app.add_manual_route(route="", prefix="", methods=None, func=None, sitemap=False)
```

ویژگی‌های مفید:

- `app.root_Path`: مسیر ریشهٔ پروژه (پوشهٔ فایل اصلی).
- `app.is_local`: در `app.run()` مقدار `True` می‌شود.
- `app.secretKey`: کلید امنیتی.
- `app.AutoRegister_list`: routeهای کشف‌شدهٔ خودکار.
- `app.manual_routes`: routeهای دستی (`@app.route` و `add_manual_route`).

#### چرخهٔ `__init__` و ترتیب اجرا

`Nexelpy(__file__)` یک زیرکلاس از `Starlette` است و در `__init__` این ترتیب را انجام می‌دهد:

1. `RouteRegistry().clear()` — registry مسیرها پاک می‌شود.
2. مقداردهی اولیه: `is_local=False`، `session_secure=True`، `root_Path=dirname(abspath(file))`، `AutoRegister_list=[]`، `Middleware_modules=[]`، `manual_routes=[]`.
3. تشخیص parent/child reloader:
   - `_is_parent = sys.argv[0].endswith(".py") and not Reloader.is_child()`
   - یعنی وقتی با `python3 main.py` اجرا شود، پروسهٔ parent است؛ وقتی reloader فرزند را اجرا می‌کند یا با `uvicorn main:app` اجرا شود، child/تولید است.
4. `secretKey` با `resolve_secret_key(secretKey)` تعیین می‌شود: اول آرگومان، بعد `NEXELPY_SECRET_KEY`، در نهایت کلید تصادفی Fernet.
5. اطلاعات Node با `RuntimeInfo()` خوانده می‌شود (`has_node`, `node_version_ok`, `node_version`).
6. `quickEvent_debug_flag=False` و یک route دستی ثابت ثبت می‌شود:
   `GET /nexelpy/quickevent/debug-mode`
7. **اگر parent باشد:** فقط branding چاپ می‌شود؛ اسکن، هوک‌ها، routeها و middlewareها در parent اجرا **نمی‌شوند**. سپس `setup_statics`، `StaticProductionVerifier.verify_startup` و `_signal_ready` اجرا می‌شوند.
8. **اگر child/تولید باشد:** مراحل اسکن و ثبت به این ترتیب اجرا می‌شوند:
   - `RunRegistry().clear()`
   - `RegistrationBuilder(file).inspect()`:
     - `ModuleScanner` همهٔ فایل‌های `.py` زیر `root_Path` را پیدا می‌کند (به‌جز فایل اصلی و پوشه‌های مستثنی).
     - `ModuleInspector` با AST (بدون import کردن) فایل‌های دارای `@Route`، `@Middleware`، `@Run("before")` و `@Run("after")` را پیدا می‌کند.
   - `HookRunner(...).run_before()`:
     - ابتدا ترکیب `@Run("before")` + `@Route` در یک ماژول را بررسی می‌کند و در صورت وجود `HookConflictError` می‌دهد.
     - ماژول‌های before را import می‌کند.
     - هوک‌های before را به ترتیب ثبت اجرا می‌کند؛ `async def` با `asyncio.run` اجرا می‌شود.
   - `RegistrationBuilder.register(inspected)`:
     - اول ماژول‌های middleware را import می‌کند.
     - بعد ماژول‌های route را import می‌کند تا decoratorها خودشان را در registry ثبت کنند.
   - routeهای غیردستی از registry خوانده و در `AutoRegister_list` ذخیره می‌شوند.
   - `register_root_list(self, final_routes)` routeها را با wrapper (`wraper_handler`) روی Starlette ثبت می‌کند.
   - `HookRunner.run_after()` ماژول‌های after را import و هوک‌های after را اجرا می‌کند.
   - `setup_middlewares(self)` middlewareهای ثبت‌شده را به ترتیب حل‌شده اضافه می‌کند.
   - `setup_statics(self, file, mountStatics)` فایل نشانگر `.nexelpy` را در `root_Path` می‌سازد و در صورت `mountStatics=True` سرو استاتیک را mount می‌کند.
   - `StaticProductionVerifier.verify_startup(...)` هشدار تولید را بررسی می‌کند.
   - `_write_sitemap()` اگر routeی با `sitemap` فعال وجود داشته باشد، `sitemap.xml` را کنار `main.py` می‌نویسد.
   - `_signal_ready()` اگر متغیر محیطی `NEXELPY_READY_FILE` تنظیم شده باشد، آن فایل را touch می‌کند.

#### تفاوت `app.run()` با اجرای تولیدی

`app.run(host="127.0.0.1", port=8000)` این کارها را انجام می‌دهد:

```python
self.is_local = True
self.session_secure = False
self.quickEvent_debug_flag = True
run_app(self, host=host, port=port)
```

- در حالت development (parent): `run_app` یک `Reloader` می‌سازد که فایل‌های `.py` و `.ntg` را watch می‌کند و child را دوباره اجرا می‌کند. `ignore_watch_dirs` به reloader داده می‌شود.
- در child: `uvicorn.run(app, host=host, port=port)` اجرا می‌شود.
- در `app.run()`، به‌خاطر `is_local=True`، خطاهای مدیریت‌نشدهٔ handler به‌صورت صفحهٔ خطای گرافیکی نمایش داده می‌شوند.
- در تولید با `uvicorn main:app`:
  - `is_local` برابر `False` می‌ماند؛ پس صفحهٔ خطای گرافیکی نمایش داده نمی‌شود و traceback فقط لاگ می‌شود.
  - `session_secure` برابر `True` می‌ماند.
  - `quickEvent_debug_flag` برابر `False` می‌ماند.
  - reloader اجرا نمی‌شود؛ اسکن و ثبت routeها یک‌بار در `__init__` انجام می‌شود.
  - اگر `mountStatics=True` و محیط production تشخیص داده شود، هشدار تولید چاپ می‌شود.

اجرای تولیدی:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

### 3.2. مسیرها: `@app.route` و `@Route`

در فایل اصلی:

```python
@app.route("/users", methods=["GET"], prefix="")
async def users():
    ...
```

در فایل‌های دیگر پروژه:

```python
from nexelpy import Route

@Route("/users", methods=["GET"], prefix="")
async def users():
    ...
```

امضا:

```python
Route(
    route: str = "/",
    methods: Iterable[str] | str | None = ["GET"],
    prefix: str | list[str] | None = "",
    sitemap: bool | dict[str, str] = False,
)
app.route(
    route: str = "",
    methods: list[str] | str = ["GET"],
    prefix: str | list[str] = "",
    sitemap: bool | dict[str, str] = False,
)
```

قواعد:

- `route` باید رشته باشد و اگر خالی نباشد با `/` شروع شود.
- `prefix` می‌تواند رشته یا لیستی از رشته‌ها باشد؛ هر بخش غیرخالی باید با `/` شروع شود و با `/` تمام نشود. اگر لیست بدهی، بخش‌ها به ترتیب و بدون جداکننده به هم می‌چسبند:
  ```python
  @app.route("/index", prefix=["/docs", "/fa"])  # => /docs/fa/index
  @Route("/users", prefix="/api")                # => /api/users
  ```
  این قابلیت برای دسته‌بندی چندسطحی مسیرها در پروژه‌های بزرگ (مثلاً برای کنترل‌پنل) مفید است.
- در مسیر نهایی `//` مجاز نیست.
- مسیر نهایی = `"".join(prefix_parts) + route` (برای رشته، یک بخش).
- `methods` لیستی از متدهای HTTP است؛ معمولاً `["GET"]` یا `["GET", "POST"]`. برای روت وب‌سوکت `methods="websocket"` بده (این مقدار با متدهای HTTP ترکیب نمی‌شود).
- `sitemap` می‌تواند `False` (پیش‌فرض)، `True` یا دیکشنری از رشته‌ها باشد؛ جزئیات در بخش Sitemap آمده است.
- handler باید `async def` باشد و هیچ پارامتری نگیرد.
- اگر دو route با مسیر و protocol یکسان داشته باشند، برنامه با `DuplicateRouteError` متوقف می‌شود.
- یکتایی مسیر بر اساس **path + protocol** است، نه method؛ پس برای GET و POST یک مسیر، یک route با `methods=["GET", "POST"]` بساز و داخل handler بر اساس `await x.REQUEST.method()` تصمیم بگیر. HTTP و WebSocket می‌توانند مسیر یکسان داشته باشند ولی handler جدا لازم دارند.
- فایل اصلی پروژه توسط scanner اسکن نمی‌شود؛ پس `@Route` را در `main.py` ننویس و از `@app.route` استفاده کن.
- فایل‌های دیگر پروژه (در هر پوشه‌ای زیر ریشه، به‌جز پوشه‌های مستثنی) خودکار اسکن می‌شوند.

#### Sitemap (`sitemap.xml`)

برای اینکه یک route در `sitemap.xml` قرار بگیرد، پارامتر `sitemap` را بده:

```python
app = Nexelpy(__file__, domain="https://example.com")

@app.route("/", sitemap=True)
async def home():
    ...

@app.route("/about", sitemap={"lastmod": "2026-12-17"})
async def about():
    ...

@Route("/blog/websocket-guide", sitemap={"lastmod": "2026-12-17"})
async def guide():
    ...
```

خروجی (`sitemap.xml` کنار `main.py`):

```xml
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://example.com/</loc>
  </url>
  <url>
    <loc>https://example.com/about</loc>
    <lastmod>2026-12-17</lastmod>
  </url>
</urlset>
```

قواعد:

- `sitemap=False` (پیش‌فرض): route در sitemap نمی‌آید.
- `sitemap=True`: فقط `<loc>` نوشته می‌شود.
- `sitemap={"key": "value"}`: علاوه بر `<loc>`، هر کلید/مقدار دیکشنری به‌صورت یک تگ داخل `<url>` نوشته می‌شود (مثلاً `lastmod`).
- `domain` در `Nexelpy(...)` تعیین می‌شود؛ `<loc>` برابر `domain.rstrip("/") + path` است.
- فایل `sitemap.xml` در `root_Path` (کنار `main.py`) ساخته می‌شود.
- اگر هیچ routeی `sitemap` فعال نداشته باشد، فایلی ساخته نمی‌شود.
- در انتهای `__init__` برای routeهای خودکار ساخته می‌شود و بعد از افزودن route دستی با `sitemap` دوباره به‌روزرسانی می‌شود.

پوشه‌های مستثنی از اسکن:

```text
__pycache__  .git  .venv  venv  env  node_modules  __nexelpy__
```

### 3.3. ساخت HTML: `View`

```python
from nexelpy import View

x = View(__file__, title="Page Title")
```

امضا:

```python
View(
    file=None,
    title="Nexelpy",
    favicon_path="/nexel_venv/static/img/nexel-logo.png",
    favicon_type="image/png",
    nextyles=None,
)
```

ویژگی‌ها:

```python
x.htmlTag
x.headTag
x.bodyTag
x.Headers
x.REQUEST
```

ساخت عناصر:

```python
x.element(tagName="div", text="", selfClose=False, props="", parent=None, **attributes)
```

برای تگ‌های استاندارد، متد مستقیم هم وجود دارد:

```python
x.h1("Hello")
x.p("Text")
x.div("Content", Class="card")
x.img(src="/static/logo.png")
x.a("Home", href="/")
```

پارامترهای هر متد تگ:

```python
x.tag(
    text="",
    props="",
    parent=None,
    **attributes,
)
```

قواعد attributeها:

- برای `class` از `Class` با حرف بزرگ استفاده کن: `Class="card"`.
- برای خط تیره در نام attribute از `__` استفاده کن: `data__id="1"` → `data-id="1"`.
- `props` برای attributeهای بدون مقدار است: `props="disabled"`.
- `parent` تعیین می‌کند عنصر داخل چه عنصری قرار بگیرد؛ پیش‌فرض `body` است.
- برای ساخت ساختار تودرتو از `with` استفاده کن:

```python
with x.div(Class="card"):
    x.h2("Title")
    x.p("Body")
```

افزودن HTML خام:

```python
x.raw_html("<div class='raw'>Raw HTML</div>", parent=None)
```

> HTML خام بدون escape در خروجی قرار می‌گیرد؛ ورودی کاربر را مستقیم به آن نده.

**تگ‌های `head` (لینک‌ها و اسکریپت‌ها):**

- می‌توانی `link` و `script` را از هر جای View یا Plugin با `parent=x.headTag` اضافه کنی:

```python
x.link(parent=x.headTag, rel="stylesheet", href=x.url("./style.css"))
x.script(parent=x.headTag, src=x.url("./script.js"))
```

- تکرار مهم نیست: در `x.RESPONSE()`، `HeadTagAnalyzer` تگ‌های `head` را بر اساس کلیدشان یکتا می‌کند:
  - `link` بر اساس `href`
  - `script` دارای `src` بر اساس `src`
  - `script` inline بر اساس متن آن
  - `meta` بر اساس `charset` / `name` / `property` / `http-equiv`
  - `title` بر اساس تگ `title`
- بنابراین اگر یک پلاگین و View هر دو یک CSS/JS یکسان را به `head` اضافه کنند، خروجی نهایی فقط یک بار آن را دارد.

فرم‌ها:

```python
x.form(action="/submit", method="POST", props="", parent=None, **attributes)
x.input(props="", parent=None, **attributes)
x.submit(text="", props="", parent=None, **attributes)
```

مثال:

```python
with x.form(action="/submit", method="POST"):
    x.input(type="text", name="username", placeholder="Username")
    x.input(type="password", name="password")
    x.submit("Send")
```

پاسخ HTML:

```python
return x.RESPONSE()
```

خروجی: `HTMLResponse` با وضعیت `200` و هدرهای ساخته‌شده توسط `x.Headers`.

### 3.4. پلاگین و ویجت

پلاگین یک تکه HTML قابل استفادهٔ مجدد است که به `head`، کوکی‌ها، هدرها و redirect هم دسترسی دارد.

```python
from nexelpy import Plugin

async def navbar():
    x = Plugin(__file__)
    with x.nav(Class="navbar"):
        x.a("Home", href="/")
        x.a("About", href="/about")
    return x.RESPONSE()
```

امضا:

```python
Plugin(file=None)
```

استفاده در View:

```python
x.importPlugin(await navbar())
```

> `importPlugin` خودش `async` نیست؛ فقط تابع پلاگین را `await` کن.

رفتار ادغام پلاگین در View:

- `bodyTag.children` پلاگین به body والد اضافه می‌شود.
- `headTag.children` پلاگین به head والد اضافه می‌شود (و در `RESPONSE` بر اساس کلید یکتا می‌شود).
- کوکی‌های پلاگین (`_cookies_list`) به لیست کوکی‌های والد اضافه می‌شوند.
- **هدرهای پلاگین (`plugin.Headers`) به‌صورت خودکار به `view.Headers` منتقل می‌شوند.** پس هر پلاگین می‌تواند هدرهای امنیتی/سفارشی خودش (مثل CSP، HSTS، Cache-Control و...) را کنار لینک‌ها و اسکریپت‌هایی که به `head` اضافه می‌کند تنظیم کند و در پاسخ View جمع می‌شوند.

مثال: پلاگین CSS خودش را به `head` اضافه می‌کند و CSP مربوط به آن را هم تنظیم می‌کند:

```python
# plugins/editor.py
from nexelpy import Plugin

async def editor():
    x = Plugin(__file__)
    x.link(parent=x.headTag, rel="stylesheet", href=x.url("./editor.css"))
    x.Headers.csp.add("style-src", "'self'")
    x.Headers.add_raw_header(X__Editor__Version="1")
    with x.div(Class="editor"):
        x.p("Editor")
    return x.RESPONSE()
```

```python
# views/page.py
from nexelpy import Route, View
from plugins.editor import editor

@Route("/page")
async def page():
    x = View(__file__, title="Page")
    x.importPlugin(await editor())
    return x.RESPONSE()
```

در پاسخ نهایی، CSS پلاگین در `head` و هدرهای `Content-Security-Policy` و `X-Editor-Version` در پاسخ View حاضرند.

اگر پلاگین چند مقدار برگرداند:

```python
async def user_plugin():
    x = Plugin(__file__)
    x.p("User")
    return x.RESPONSE("alex", 23)

name, age = x.importPlugin(await user_plugin())
```

اگر یک مقدار برگرداند، همان مقدار برمی‌گردد. اگر چند مقدار باشد، لیست برمی‌گردد.

ویجت: تابع سادهٔ همگام که builder را می‌گیرد و HTML می‌سازد:

```python
def my_button(obj, text, Class="btn"):
    obj.button(text=text, Class=Class)

# در View:
my_button(x, "Save")
```

### 3.5. پاسخ‌های HTTP: `RestApi`

```python
from nexelpy import RestApi

api = RestApi(__file__)
```

امضا:

```python
RestApi(file=None)
```

متدها:

```python
api.RESPONSE_json(background_task=None, status_code=200, **data)
api.RESPONSE_text(text: str, background_task=None, status_code=200)
api.RESPONSE_file(
    path: str,
    media_type: str | None = None,
    download_name: str | None = None,
    background_task=None,
    disposition: Literal["attachment", "inline"] = "attachment",
    status_code: int = 200,
)
api.RESPONSE_streaming(
    content: AsyncIterable[str | bytes],
    media_type: str = "text/plain",
    background_task=None,
    status_code: int = 200,
)
api.RESPONSE_no_content(background_task=None)
api.RESPONSE_redirect(
    url: str,
    background_task=None,
    status_code: Literal[301, 302, 303, 307, 308] = 307,
)
api.RESPONSE_html(html_path: str, background_task=None, status_code: int = 200)
api.RESPONSE_html_jinja(
    html_path: str,
    background_task=None,
    status_code: int = 200,
    **data,
)
```

رفتارها:

- `RESPONSE_json`: بدنهٔ JSON با کلیدهای `**data`؛ وضعیت پیش‌فرض `200`.
- `RESPONSE_text`: متن ساده.
- `RESPONSE_file`: ارسال فایل؛ `disposition="attachment"` دانلود و `"inline"` نمایش در مرورگر.
- `RESPONSE_streaming`: ارسال تدریجی؛ `content` باید async iterable باشد.
- `RESPONSE_no_content`: پاسخ `204` بدون بدنه.
- `RESPONSE_redirect`: ریدایرکت با وضعیت پیش‌فرض `307`.
- `RESPONSE_html`: ارسال فایل HTML خام از دیسک.
- `RESPONSE_html_jinja`: رندر قالب Jinja2؛ برای استفاده باید `jinja2` نصب باشد (در وابستگی‌های پایه نیست).

مسیر فایل در `RESPONSE_file` / `RESPONSE_html`:

- مسیر با `/` ابتدایی → نسبت به ریشهٔ پروژه: `/static/logo.png`
- مسیر با `.` ابتدایی → نسبت به پوشهٔ همین فایل Python: `./data.json` یا `./assets/report.pdf`

> `RestApi` متد `url()` یا `redirect()` ندارد؛ برای ریدایرکت از `RESPONSE_redirect(...)` استفاده کن.

### 3.6. پاسخ Ajax / قطعه HTML: `Vapi`

`Vapi` یکی از مهم‌ترین امکانات NexelPy است: **رندر HTML سمت سرور برای درخواست‌های Ajax**. به‌جای اینکه سرور فقط JSON خام برگرداند و JavaScript مرورگر با آن DOM بسازد، سرور با همان APIهای `View`/`Plugin` (و `Nextyle`/`QuickDesign`) قطعهٔ HTML آماده می‌سازد و به مرورگر می‌فرستد. مرورگر فقط آن را در صفحه قرار می‌دهد.

#### چرا Vapi؟ چه مشکلی را حل می‌کند؟

بدون Vapi (وقتی فقط `RestApi` استفاده می‌شود):

- برای هر بخش داینامیک باید HTML را دوباره در JavaScript بسازی؛ یعنی منطق نمایش در دو جا تکرار می‌شود.
- ساختار داده‌ها و منطق کسب‌وکار در JSON به کلاینت لو می‌رود.
- ساخت DOM با `innerHTML` یا template string در JS ریسک XSS و ناهماهنگی با HTML سرور دارد.
- اگر قطعهٔ جدید به CSS/JS خاصی نیاز داشته باشد، باید دستی در `head` صفحه تزریق شود.
- نمایش خطا/وضعیت بین سرور و کلاینت باید دستی هماهنگ شود.

با Vapi:

- HTML قطعه در سرور و با همان کد `View`/`Plugin` ساخته می‌شود؛ خروجی آمادهٔ درج در DOM است.
- کلاینت فقط `response.view` را در صفحه قرار می‌دهد؛ نیازی به بازنویسی قالب در JS نیست.
- منطق و داده‌ها در سرور می‌ماند و فقط HTML نهایی ارسال می‌شود.
- `QE_links_header` به‌صورت خودکار CSS/JS/متای موردنیاز قطعه را به `head` صفحه اضافه می‌کند.
- `status_message` و `status_code` برای مدیریت خطا و پیام به کاربر در دسترس‌اند.
- با QuickEvent یکپارچگی کامل دارد: `ajax` → `response.view` → `appendHtmlTrust`/`setHtmlTrust` یا `ajaxSuccess`/`ajaxError`.

#### امضا و رفتار

```python
from nexelpy import Vapi

x = Vapi(__file__)
```

```python
Vapi(file)
x.RESPONSE(status_code=200, status_message="", **data)
```

`Vapi` از `PluginBuilder` ارث می‌برد؛ پس همهٔ امکانات `View`/`Plugin` را دارد:

- متدهای ساخت عنصر: `x.div(...)`, `x.p(...)`, `x.button(...)`, `with x.div(): ...`, `x.element(...)`, `x.raw_html(...)`
- `x.REQUEST`, `x.Headers`, `x.set_Cookie(...)`, `x.delete_Cookie(...)`
- `x.url(...)`, `x.redirect(...)`, `x.importPlugin(...)`, `x.scoping(...)`

خروجی `x.RESPONSE(...)` یک `JSONResponse` است (نه `HTMLResponse`) با این کلیدها:

```json
{
  "view": "HTML ساخته‌شده در body",
  "QE_links_header": "محتوای head",
  "status_message": "",
  "کلیدهای دلخواه": "مقادیر **data",
  "status_code": "HTTP status code (روی پاسخ HTTP، نه داخل JSON)"
}
```

نکات:

- `view` = محتوای `bodyTag` (قطعهٔ HTML آماده برای درج).
- `QE_links_header` = محتوای `headTag` بعد از یکتاسازی؛ QuickEvent این رشته را پارس می‌کند و تگ‌های مجاز (`meta`، `link` با `rel` در `stylesheet`/`preload`/`icon`، و `script src`) را با حذف تکراری‌ها به `head` صفحه تزریق می‌کند. URLها باید same-origin باشند و اسکریپت‌ها async تزریق می‌شوند.
- `status_message` = پیام وضعیت دلخواه سرور (رشته).
- `**data` = هر کلید دلخواه دیگری که می‌خواهی در پاسخ JSON باشد (مثلاً `total=20`, `next_page=2`).
- `status_code` در `x.RESPONSE(status_code=...)` وضعیت HTTP را تعیین می‌کند؛ در QuickEvent با `{status_code}` و `ajaxSuccess`/`ajaxError` قابل استفاده است.

#### نمونهٔ کامل: جستجوی محصول با Vapi + QuickEvent

سمت سرور (`Vapi`):

```python
# views/products_api.py
from nexelpy import Route, Vapi
from db import Product


@Route("/api/products/search", methods=["GET"])
async def search_products():
    x = Vapi(__file__)
    q = (await x.REQUEST.args("q")) or ""

    rows = await Product.select().order_by(Product.id)
    for row in rows:
        if q.lower() not in row["name"].lower():
            continue

        with x.div(Class="product-card"):
            x.h3(row["name"])
            x.p(f"${row['price']}")

    return x.RESPONSE(status_message="ok", total=len(rows))
```

سمت کلاینت (`View` + QuickEvent):

```python
# views/products_ui.py
from nexelpy import Route, View


@Route("/products-ui", methods=["GET"])
async def products_ui():
    x = View(__file__, title="Products")

    x.script(
        parent=x.headTag,
        type="module",
        props="defer",
        src="https://cdn.jsdelivr.net/gh/NexeLinstance/quickevent@main/dist/quickevent.min.js",
    )
    x.link(
        parent=x.headTag,
        rel="stylesheet",
        href="https://cdn.jsdelivr.net/gh/NexeLinstance/quickevent@main/dist/quickevent-markers.css",
    )

    x.input(
        id="search",
        type="text",
        placeholder="Search products...",
        keyup=[
            ["debounce", 300],
            ["getValue", "#search", "q"],
            ["ajax", "/api/products/search", "GET", {"q": "{q}"}],
            ["ajaxSuccess", [
                ["setHtmlTrust", "#results", "{response.view}"],
                ["setText", "#status", "Found {response.total} items"],
            ]],
            ["ajaxError", [
                ["setText", "#status", "Error {status_code}: {status_message}"],
            ]],
        ],
    )

    x.div(id="results")
    x.p(id="status")
    return x.RESPONSE()
```

توضیح جریان:

1. کاربر تایپ می‌کند؛ `debounce` 300ms صبر می‌کند تا درخواست‌های اضافی ارسال نشوند.
2. `getValue` مقدار input را در متغیر `q` می‌گذارد.
3. `ajax` به `/api/products/search?q=...` درخواست GET می‌زند.
4. سرور با `Vapi` کاردهای محصول را می‌سازد و JSON با `view` برمی‌گرداند.
5. `ajaxSuccess` قطعهٔ HTML را در `#results` قرار می‌دهد.
6. اگر خطای HTTP رخ دهد، `ajaxError` پیام را در `#status` می‌نویسد.

> **نکتهٔ امنیتی:** `setHtmlTrust` / `appendHtmlTrust` / `prependHtmlTrust` محتوای HTML را بدون sanitize در DOM قرار می‌دهند. فقط برای HTML تولیدشده توسط سرور خودت (مثل Vapi) از آن‌ها استفاده کن. اگر از `appendHtml` معمولی استفاده کنی، QuickEvent آن را با whitelist محدود DOMPurify پاک می‌کند و تگ‌هایی مثل `h3` یا attributeهای بیشتر ممکن است حذف شوند. برای Vapi معمولاً `...Trust` مناسب است؛ اما هرگز HTML ورودی کاربر را مستقیم به `...Trust` نده.

#### مدیریت خطا و وضعیت در Vapi

```python
@Route("/api/user", methods=["GET"])
async def get_user():
    x = Vapi(__file__)
    user_id = await x.REQUEST.args("id")

    if not user_id:
        return x.RESPONSE(status_code=400, status_message="user id is required")

    # ... اگر کاربر پیدا نشد:
    return x.RESPONSE(status_code=404, status_message="user not found")

    # ... اگر پیدا شد:
    x.p("User found")
    return x.RESPONSE(status_message="ok")
```

در QuickEvent:

```python
click=[
    ["ajax", "/api/user", "GET", {"id": "42"}],
    ["ajaxSuccess", [
        ["setHtmlTrust", "#user-box", "{response.view}"],
    ]],
    ["ajaxError", [
        ["setText", "#error", "{status_code}: {response.status_message}"],
    ]],
]
```

نکات QuickEvent:

- `{response}` = بدنهٔ JSON پارس‌شده (در Vapi شامل `view`, `QE_links_header`, `status_message`, `**data`).
- `{status_code}` = کد وضعیت HTTP (متغیر رزروشده QuickEvent).
- `{status_message}` = متن وضعیت HTTP؛ برای پیام سرور از `{response.status_message}` استفاده کن.
- `ajaxSuccess` و `ajaxError` فقط یکی اجرا می‌شوند و منتظر پاسخ Ajax می‌مانند.
- اگر بعد از `ajax` دستور مستقیم (غیر `ajaxSuccess`) داری، با `["then"]` ترتیب را تضمین کن.
- `QE_links_header` نیازی به دستور ندارد؛ QuickEvent خودش تگ‌های مجاز را به `head` اضافه می‌کند.

### 3.7. Request

در `View`، `Plugin`، `Vapi` و `RestApi` به‌صورت `x.REQUEST` در دسترس است. یا مستقیم:

```python
from nexelpy import REQUEST, get_request
```

متدهای async:

```python
await x.REQUEST.args(*keys)          # query string
await x.REQUEST.cookies(*keys)       # cookies
await x.REQUEST.headers(*keys)       # headers
await x.REQUEST.json(*keys)          # JSON body
await x.REQUEST.form(*keys)          # form body
await x.REQUEST.scope(*keys)         # ASGI scope
await x.REQUEST.state(*keys)         # state ذخیره‌شده
await x.REQUEST.payload(method, *keys)
await x.REQUEST.body()               # bytes
await x.REQUEST.method()             # str
await x.REQUEST.url()                # URL
await x.REQUEST.client()             # client
await x.REQUEST.app()                # app instance
```

رفتار `*keys`:

- بدون key → کل داده (معمولاً `dict` یا شیء مربوطه)
- یک key → همان مقدار
- چند key → لیست مقادیر به همان ترتیب

متد `payload` بر اساس `method` منبع داده را انتخاب می‌کند:

| مقدار `method` | منبع |
|---|---|
| `"GET"` | `args()` |
| `"POST"` | `form()` |
| `"JSON"` | `json()` |

مثال‌های خواندن داده:

```python
# query string: /hello?name=Ali&age=30
name = await x.REQUEST.args("name")          # "Ali" یا None
all_args = await x.REQUEST.args()            # dict همهٔ query params
name, age = await x.REQUEST.args("name", "age")  # ["Ali", "30"]

# JSON body: {"user": {"name": "Ali"}}
user = await x.REQUEST.json("user")          # {"name": "Ali"}
payload = await x.REQUEST.json()             # dict کامل

# form body: username=ali&password=123
username = await x.REQUEST.form("username")  # "ali"
username, password = await x.REQUEST.form("username", "password")

# هدرها case-insensitive هستند
auth = await x.REQUEST.headers("Authorization")
```

`payload` مقدار `method` را به حروف بزرگ تبدیل می‌کند؛ پس `"get"`، `"post"` و `"json"` هم معتبرند. اگر key وجود نداشته باشد، مقدار `None` برمی‌گردد. برای خواندن چند فیلد از یک منبع، `payload` را ترجیح بده تا کد کوتاه‌تر و بدون تکرار باشد.

متدهای غیر-async:

```python
x.REQUEST.set_state(user_id=1)
x.REQUEST.stream()  # async generator
```

`get_request()` شیء Starlette Request را برمی‌گرداند و بیرون از request context خطای `RuntimeError` می‌دهد.

**نکتهٔ مصرف داده در Request:**

- `args()`، `cookies()` و `headers()` بدنهٔ درخواست را مصرف نمی‌کنند.
- `body()`، `json()` و `form()` بدنه را می‌خوانند؛ Starlette بدنه را پس از اولین خواندن cache می‌کند، بنابراین در یک request می‌توان دوباره `body()`/`json()`/`form()` را صدا زد، ولی بهتر است هر داده را یک‌بار بخوانی و در متغیر نگه داری.
- اگر در `scope` کلید `cached_body` وجود داشته باشد، `body()` همان را برمی‌گرداند و `form()` آن را با `parse_qs` پارس می‌کند.
- برای بدنهٔ JSON از `json()` یا `payload("JSON", ...)` استفاده کن؛ برای فرم HTML از `form()` یا `payload("POST", ...)`.
- برای خواندن چند فیلد از فرم/query از `payload` استفاده کن تا چند بار `form()`/`args()` تکرار نشود:

```python
name, price, stock = await x.REQUEST.payload("POST", "name", "price", "stock")
```

- `stream()` یک async generator خام برمی‌گرداند و باید با `async for chunk in x.REQUEST.stream():` مصرف شود؛ آن را با `await` صدا نزن.
- `payload(method, *keys)` بر اساس `method` انتخاب می‌کند و اگر `method` پشتیبانی نشود `ValueError` می‌دهد.
- `set_state()` همگام است و `await` نمی‌خواهد؛ `state()` برای خواندن async است.

### 3.8. Redirect

```python
x.redirect("/login", status_code=307)
```

امضا:

```python
x.redirect(url: str, status_code: int = 307, **kwargs)
redirect_now(url: str, status_code: int = 307)
```

`x.redirect()` با پرتاب یک exception اجرا را متوقف می‌کند و پاسخ ریدایرکت را می‌فرستد. بعد از آن کد اجرا نمی‌شود و نیازی به `return` نیست. `**kwargs` به query string اضافه می‌شود.

### 3.9. کوکی‌ها

روی `View`، `Plugin` و `RestApi`:

```python
x.set_Cookie(
    key="session_id",
    value="abc123",
    max_age=3600,
    expires=2678400,
    path="/",
    domain=None,
    secure=False,
    httponly=True,
    samesite="lax",
    partitioned=False,
)

x.delete_Cookie("session_id", "theme")
```

امضا:

```python
set_Cookie(
    key: str,
    value: str,
    *,
    max_age: int | None = None,
    expires: datetime | str | int | None = 2678400,
    path: str | None = "/",
    domain: str | None = None,
    secure: bool = False,
    httponly: bool = False,
    samesite: Literal["lax", "strict", "none"] | None = "lax",
    partitioned: bool = False,
) -> None

delete_Cookie(*keys: str) -> None
```

### 3.10. هدرها: `x.Headers`

```python
x.Headers.csp.add("connect-src", "'self'", "https://api.example.com")
x.Headers.hsts(max_age=31536000, include_subdomains=True, preload=True)
x.Headers.cache(cache_control="public, immutable", max_age=31536000)
x.Headers.frame_options(policy="SAMEORIGIN")
x.Headers.content_type_options()
x.Headers.referrer_Policy(policy="same-origin")
x.Headers.permissions_Policy.add("camera", "https://meet.google.com")
x.Headers.cross_origin_opener(policy="same-origin-allow-popups")
x.Headers.cross_origin_embedder(policy="unsafe-none")
x.Headers.cross_origin_resource(policy="cross-origin")
x.Headers.origin_agent_cluster()
x.Headers.clear_site_data("cookies", "storage")
x.Headers.add_raw_header(X__Custom__Header="value")

x.Headers.set_super_strict()
x.Headers.set_strict()
x.Headers.set_normal()
x.Headers.set_relaxed()
```

امضاهای مهم:

```python
csp.add(directive, *sources, origin=True)
permissions_Policy.add(feature, allow_list=None)
add_raw_header(**headers)  # __ در نام هدر به - تبدیل می‌شود (مثلاً X__Custom__Header → X-Custom-Header)
```

**جمع‌شدن هدرها:**

- هر `View`، `Plugin`، `Vapi` و `RestApi` شیء `Headers` مستقل خودش را دارد.
- در `x.RESPONSE()`، هدرهای همان builder با `build_header()` به پاسخ تبدیل می‌شوند.
- در `importPlugin`، هدرهای پلاگین به‌صورت خودکار به `view.Headers` منتقل و با هدرهای View جمع می‌شوند؛ بنابراین یک پلاگین می‌تواند لینک/اسکریپت خودش را به `head` اضافه کند و CSP یا هدرهای مربوط به آن را هم کنارش تنظیم کند.
- اگر چند پلاگین هرکدام هدر تنظیم کنند، همه در View اصلی جمع می‌شوند.
- در `Vapi.RESPONSE()` هم هدرهای همان `Vapi` (و پلاگین‌های importشده در آن) استفاده می‌شوند.

### 3.11. رمزنگاری: `CryptoHelper`

```python
from nexelpy import CryptoHelper

crypto = CryptoHelper()  # داخل request context از app.secretKey استفاده می‌کند
token = crypto.encrypt(user_id=42, role="admin")
data = crypto.decrypt(token, as_dict=True)  # dict یا None
```

امضا:

```python
CryptoHelper(secret_key: bytes | None = None)
encrypt(data: str | dict | None = None, **kwargs) -> str
decrypt(token: str, as_dict: bool = False) -> str | dict | None
```

`decrypt` در صورت دستکاری یا نامعتبر بودن توکن `None` برمی‌گرداند.

### 3.12. مسیرها و فایل‌ها: `Pathing` و `x.url`

#### `Pathing` (مسیر فایل روی دیسک)

```python
from nexelpy import Pathing

path = Pathing(__file__, "./data/file.txt")  # شیء path-like
```

امضا:

```python
Pathing(current_file, relative_path)
```

رفتار `Pathing`:

- `current_file` معمولاً `__file__` است.
- اگر `relative_path` با `.` شروع شود:
  - `./x` → نسبت به پوشهٔ `current_file`
  - `../x` → یک پوشه بالاتر
  - `../../x` → دو پوشه بالاتر
- اگر با `.` شروع نشود، نسبت به پوشهٔ `current_file` حل می‌شود.
- خروجی شیء path-like است؛ می‌توانی `str(path)` یا `os.fspath(path)` بگیری.
- برای مسیرهای دیتابیس و فایل‌های Python از `Pathing` استفاده کن، نه `pathlib` مستقیم.

#### `PathBuilder` (تبدیل مسیر به URL و حل مسیر فایل)

`PathBuilder` کلاس داخلی است (از `nexelpy` export نمی‌شود) و در `View`/`Plugin`/`RestApi` استفاده می‌شود. امضای داخلی:

```python
PathBuilder(file_path, root)
```

در ساخت:

- `project_root = Path(root).resolve()`
- `current_dir = Path(file_path).resolve().parent`
- `relative_dir = current_dir.relative_to(project_root)`
- `base_url = f"/{relative_dir.as_posix()}/"`

در `PluginBuilder.__init__` مقدار `root` از اینجا می‌آید:

```python
self._root_path = self.REQUEST._get_original_request().app.root_Path
```

و `app.root_Path` برابر `dirname(abspath(file))` فایل اصلی است؛ یعنی پوشه‌ای که `main.py` در آن قرار دارد.

**`PathBuilder.url(url)`** — تبدیل مسیر نسبی به URL:

- اگر `url` با `.` شروع نشود، عیناً برگردانده می‌شود (مثلاً `/static/logo.png` یا `https://...`).
- اگر با `.` شروع شود:
  - `./style.css` → `/{relative_dir}/style.css`
  - `../shared/style.css` → `/{parent_dir}/shared/style.css`
  - `../../x.css` → دو سطح بالاتر
- خروجی با `normpath` نرمال‌سازی می‌شود.

**`PathBuilder._resolve_file_path(path)`** — حل مسیر فایل برای `RESPONSE_file` / `RESPONSE_html` / `RESPONSE_html_jinja`:

- اگر `path` با `/` شروع شود: نسبت به `project_root` حل می‌شود (مثلاً `/static/logo.png`).
- اگر با `.` شروع شود: نسبت به `current_dir` حل می‌شود (مثلاً `./data.json` یا `./assets/report.pdf`).
- اگر با هیچ‌کدام شروع نشود: نسبت به `current_dir` حل می‌شود.
- اگر مسیر نهایی خارج از `project_root` باشد، به `Path("/")` برمی‌گردد (جلوگیری از path traversal).

در View/Plugin:

```python
x.url("./style.css")
x.url("../shared/style.css")
```

`x.url()` از `PathBuilder.url` استفاده می‌کند. `RestApi` متد `url()` ندارد؛ در `RESPONSE_file` مسیر را مستقیم با قواعد بالا بده.

#### نقش فایل `.nexelpy`

- `setup_statics` هنگام ساخت app، فایل خالی `.nexelpy` را در `root_Path` (پوشهٔ فایل اصلی) می‌سازد.
- در نسخهٔ `1.16.16`، `PathBuilder` و `app.root_Path` از خود فایل اصلی (`__file__`) استفاده می‌کنند و برای پیدا کردن ریشه به `.nexelpy` وابسته نیستند.
- `QuickDesign` و `NTG` هم ریشه را از پوشهٔ فایل خودشان (`Path(file).resolve().parent`) می‌گیرند و از آن به پایین اسکن می‌کنند.
- `.nexelpy` نشانگر ریشهٔ پروژه برای ابزارها/سازگاری است؛ آن را دستی حذف/جابه‌جا نکن.

### 3.13. CSS در Python: `Nextyle`

```python
from nexelpy import Nextyle

with Nextyle(__file__) as y:
    y.select("body").background_color("#1a1a2e").color("#eee")
    y.select(".card").padding("4px", sm="8px", md="12px", lg="20px")
```

امضا:

```python
Nextyle(
    file: str | Path,
    export_path: str | Path | None = None,
    layer_order: tuple[str, ...] | None = None,
    **custom_media_queries,
)
```

پیش‌فرض خروجی: فایل `.css` کنار فایل Python با همان نام.

متدهای اصلی:

```python
y.select(selector_name) -> Select
y.media(condition) -> ContextManager
y.supports(condition) -> ContextManager
y.container(condition, name=None) -> ContextManager
y.layer(name) -> ContextManager
y.font_face(family_name) -> FontFaceContextManager
y.keyframes(name, scope=True) -> ContextManager
y.property(name) -> ContextManager
y.vars(selector=":root") -> ContextManager
y.scope(root_selector, to=None) -> ContextManager
y.scoping(selector=None) -> ContextManager
y.starting_style() -> ContextManager
y.page(selector="") -> ContextManager
y.src(*sources) -> Nextyle
y.step(value) -> KeyframeStep
y.import_css(target) -> Nextyle
y.attr(**kwargs) -> Nextyle
y.add_var(**variables) -> Nextyle
y.raw_css(raw_css=None, **kwargs) -> Nextyle
y.url(path, format=None) -> str
y.generate_css() -> str
y.export() -> None
```

روی `Select`:

- هر property با نام snake_case به CSS تبدیل می‌شود: `background_color(...)` → `background-color`.
- برای breakpointها به‌صورت kwarg مقدار بده:

```python
y.select(".box").padding("10px", sm="12px", md="16px", lg="20px")
```

**Breakpointهای پیش‌فرض Nextyle (نسخهٔ اخیر):**

| نام | عرض |
|---|---|
| `sm` | `640px` |
| `md` | `768px` |
| `lg` | `1024px` |
| `ws` | `1280px` |
| `ul` | `1536px` |
| `uw` | `1920px` |

شرط کامل هر breakpoint:

```text
sm = @media (min-width: 640px)
md = @media (min-width: 768px)
lg = @media (min-width: 1024px)
ws = @media (min-width: 1280px)
ul = @media (min-width: 1536px)
uw = @media (min-width: 1920px)
```

**breakpoint سفارشی و override:**

هر kwarg اضافه به `Nextyle(...)` به `media_queries` اضافه می‌شود. مقدار باید رشتهٔ کامل media query باشد:

```python
with Nextyle(
    __file__,
    phone="@media (max-width: 480px)",
    sm="@media (min-width: 600px)",  # override کردن sm پیش‌فرض
) as y:
    y.select(".box").padding("8px", phone="4px", sm="12px")
```

- نام جدید (مثل `phone`) به breakpointهای موجود اضافه می‌شود.
- اگر همان نام پیش‌فرض (مثل `sm`) را بدهی، مقدار جدید جای مقدار پیش‌فرض را می‌گیرد.
- `xl` دیگر breakpoint پیش‌فرض نیست؛ اگر لازم است، خودت تعریفش کن:

```python
with Nextyle(__file__, xl="@media (min-width: 1280px)") as y:
    ...
```

متدهای pseudo و nest:

```python
y.select(".btn").background_color("blue").hover().background_color("red")
y.select(".card").nest("h2").font_size("24px")
y.select(".box").pseudo("::before").content('"*"')
```

### 3.14. JavaScript/TypeScript در Python: `Nexcript`

```python
from nexelpy import Nexcript

with Nexcript(__file__) as n:
    n.add_script("""
        const btn = scoping("#my-btn");
        btn.addEventListener("click", () => alert("Clicked"));
    """)
```

امضا:

```python
Nexcript(file: str | Path, export_path: str | Path | None = None)
add_script(code: str, lang: str | None = None)
```

پیش‌فرض خروجی: فایل `.js` کنار فایل Python با همان نام.

در JS تولیدشده دو تابع سراسری وجود دارد:

- `url("./path")`: تبدیل مسیر نسبی به مسیر معتبر پروژه.
- `scoping()` یا `scoping(".selector")`: انتخاب عنصر با scope همین فایل.

TypeScript فقط وقتی کار می‌کند که Node.js نسخهٔ `22.6+` نصب باشد؛ در غیر این صورت `RuntimeError` می‌دهد.

### 3.15. Utility CSS: `QuickDesign`

```python
from nexelpy import QuickDesign, Run

@Run("before")
def build_styles():
    QuickDesign(__file__)
```

امضا:

```python
QuickDesign(
    file,
    export_path=None,
    macros=None,
    variables=None,
    dark=None,
    ignore_dirs=None,
    preflight=True,
)
```

خروجی پیش‌فرض: `quickdesign.css` کنار فایل.

#### مدل اسکن QuickDesign

- ریشهٔ اسکن = پوشهٔ همان فایلی که `QuickDesign(__file__)` در آن صدا زده شده (`Path(file).resolve().parent`).
- اسکن فقط به **پایین** (زیرپوشه‌ها) انجام می‌شود، نه به سمت parent.
- همهٔ فایل‌های `.py` زیر ریشه به ترتیب مسیر مرتب‌شده اسکن می‌شوند.
- پوشه‌های `ignore_dirs` و پیش‌فرض‌های زیر رد می‌شوند:
  `__pycache__`, `.git`, `.venv`, `venv`, `env`, `node_modules`, `.mypy_cache`, `.pytest_cache`, `.ruff_cache`.
- اگر زیرپوشه‌ای حداقل یک فایل `.py` داشته باشد که در آن `QuickDesign(...)` یا `Quickdesign(...)` صدا زده شده باشد، آن زیرپوشه **کامل نادیده گرفته می‌شود** (و اسکن وارد زیرپوشه‌های آن هم نمی‌شود)؛ چون آن زیرپوشه QuickDesign مستقل خودش را دارد.
- خود فایل ورودی همیشه اسکن می‌شود، حتی اگر خارج از ریشه یا در پوشهٔ ignore باشد.
- از هر فایل فقط این‌ها جمع می‌شوند:
  - رشته‌های ثابت داخل `Class="..."` (و `Class='...'`)؛ f-string یا مقدار پویا اسکن نمی‌شود.
  - `__QDvar__`، `__QDmacro__`، `__QEdark__` در سطح ماژول (فقط literal).
- فایل‌های بعدی در ترتیب مسیر، مقادیر قبلی را override می‌کنند. آرگومان‌های صریح constructor آخر از همه اعمال می‌شوند.
- `preflight=True` (پیش‌فرض) یک reset پایه را قبل از بقیهٔ قوانین اضافه می‌کند.

متغیرها و ماکروها را می‌توان در هر فایل پروژه تعریف کرد:

```python
__QDvar__ = {"@color1": "#fff", "@size1": "27px"}
__QDmacro__ = {"@@btn": "bg=red-4 t=red-20 p=@size1 br=2rem"}
__QEdark__ = {"surface": "slate-18"}
```

استفاده در HTML:

```python
x.button("Save", Class="@@btn")
x.h1("Title", Class="t=@color1")
```

> نام صادرشده از `nexelpy` برابر `QuickDesign` است. `Quickdesign` از `nexelpy` قابل import نیست (فقط از زیرماژول).

#### لیست کلاس‌های QuickDesign

QuickDesign کلاس‌ها را از `Class="..."` جمع می‌کند و فقط برای کلاس‌های استفاده‌شده CSS تولید می‌کند. قالب هر کلاس `utility=value` است و چند کلاس با فاصله جدا می‌شوند:

```python
Class="bg=slate-16 p=1rem br=0.5rem t=slate-1"
```

**رنگ‌ها و تم:**

- utilityهای رنگ: `bg`, `text`, `fill`, `stroke`, `caret`, `accent`
- توکن‌های تم (بدون `@` هم قابل استفاده‌اند): `bg`, `fg`, `surface`, `surface-2`, `muted`, `line`, `primary`, `primary-fg`
- پالت رنگ: `red`, `orange`, `brown`, `yellow`, `lime`, `green`, `teal`, `blue`, `navy`, `sky`, `magenta`, `violet`, `purple`, `pink`, `slate`
- هر رنگ ۲۰ درجه دارد: `red-1` تا `red-20`، `slate-1` تا `slate-20` و...
- رنگ‌های ویژه: `transparent`, `currentColor`, `current`

**اندازه و فاصله:**

`w`, `h`, `mw`, `mh`, `min-w`, `min-h`, `m`, `mt`, `mr`, `mb`, `ml`, `p`, `pt`, `pr`, `pb`, `pl`, `radius`, `outline-offset`, `gap`, `gap-x`, `gap-y`, `top`, `right`, `bottom`, `left`

**شورت‌کات‌های فاصله:**

`mx`, `my`, `px`, `py`

**حاشیه و outline:**

`border`, `border-t`, `border-r`, `border-b`, `border-l`, `border-x`, `border-y`, `outline`,
`border-width`, `border-style`, `border-color`,
`border-width-t/r/b/l/x/y`, `border-style-t/r/b/l/x/y`, `border-color-t/r/b/l/x/y`,
`outline-width`, `outline-style`, `outline-color`

**سایه و ring:**

`shadow`, `shadow-x`, `shadow-y`, `shadow-blur`, `shadow-spread`, `shadow-color`,
`text-shadow`, `text-shadow-x`, `text-shadow-y`, `text-shadow-blur`, `text-shadow-color`,
`ring`, `ring-width`, `ring-color`

**Flex:**

`flex`, `flex-short`, `flex-grow`, `flex-shrink`, `flex-basis`, `flex-order`, `flex-self`,
`flex-content`, `flex-justify`, `flex-items`, `flex-dir`, `flex-wrap`, `flex-flow`,
`flex-gap`, `flex-gap-x`, `flex-gap-y`

**Grid:**

`grid`, `col`, `grid-cols`, `grid-rows`, `grid-flow`, `grid-auto-cols`, `grid-auto-rows`,
`grid-gap`, `grid-gap-x`, `grid-gap-y`, `grid-justify`, `grid-content`, `grid-items`,
`grid-self`, `grid-justify-items`, `grid-justify-self`, `grid-col`, `grid-row`, `grid-area`

**نمایش:**

`d`

**تایپوگرافی:**

`text`, `text-font`, `text-size`, `text-weight`, `text-style`, `text-variant`, `text-stretch`,
`text-leading`, `text-tracking`, `text-word-spacing`, `text-align`, `text-align-x`, `text-align-y`,
`text-align-last`, `text-valign`, `text-indent`, `text-transform`, `text-decoration`,
`text-decoration-line`, `text-decoration-style`, `text-decoration-color`, `text-decoration-thickness`,
`text-underline`, `text-underline-position`, `text-underline-color`, `text-underline-offset`,
`text-overflow`, `text-white-space`, `text-break`, `text-wrap`, `text-overflow-wrap`, `text-hyphens`,
`text-dir`, `text-bidi`, `text-writing`, `text-color`, `text-shadow`, `text-rendering`, `text-feature`,
`text-tab`, `text-truncate`, `text-clamp`, `text-selection`, `text-numeric`, `text-column`,
`text-column-count`, `text-column-width`, `text-orient`, `placeholder`

**گرادیان:**

`bg-gradient`, `text-gradient`, `border-gradient`

**تعامل:**

`text-select`, `cursor`, `opacity`

**تبدیل‌ها (transform):**

`rotate`, `rotate-x`, `rotate-y`, `rotate-z`, `scale`, `translate`, `skew`, `origin`, `perspective`

**لیست‌ها:**

`list`, `list-type`, `list-img`, `list-position`

**تصویر پس‌زمینه:**

`bg-img`, `bg-img-url`, `bg-img-size`, `bg-img-pos`, `bg-img-repeat`, `bg-img-attach`,
`bg-img-clip`, `bg-origin`, `bg-img-origin`

**فیلتر:**

`filter`, `backdrop-filter`

**کامپوننت‌ها:**

`btn`, `btn-size`, `btn-glass` (و `btn-glass-1` تا `btn-glass-10`), `btn-neu`, `btn-neu-inset`, `btn-neu-raised`,
`input-text`, `input-area`, `input-select`, `input-check`, `input-radio`, `input-switch`,
`input-range`, `input-file`, `input-color` (هر کدام با `input-<kind>-size=<length>` و واریانت‌های
`input-<kind>-glass`, `input-<kind>-glass-1..10`, `input-<kind>-neu`, `input-<kind>-neu-inset`, `input-<kind>-neu-raised`)

**چیدمان و box:**

`pos`, `z`, `overflow`, `overflow-x`, `overflow-y`, `inset`, `inset-x`, `inset-y`, `visible`,
`aspect`, `float`, `clear`, `clip`, `blend`, `isolate`, `object`, `object-fit`, `object-pos`,
`column-width`, `column-count`, `radius-tl`, `radius-tr`, `radius-br`, `radius-bl`,
`divide`, `divide-x`, `divide-y`, `space-x`, `space-y`, `reader`

**جدول:**

`table`, `table-strip`, `table-hover`, `table-border`, `table-size`, `table-layout`,
`border-collapse`, `border-spacing`, `caption-side`, `empty-cells`

**ریست:**

`inherit`, `no-inherit`

**پیش‌تنظیم‌ها:**

`container`, `flex`, `grid`, `shadow`

### 3.16. NTG (Nexel Typography)

NTG فایل‌های `.ntg` را به کد Python (پلاگین NexelPy) کامپایل می‌کند.

```python
from nexelpy import NTG, Run

@Run("before")
def build_ntg():
    NTG(__file__)
```

امضا:

```python
NTG(
    file,
    ignore_dirs=None,
    strict=False,
    verbose=True,
    colors=None,
)
```

رفتار:

- از پوشهٔ فایل شروع می‌کند و زیرپوشه‌ها را اسکن می‌کند.
- اگر زیرپوشه‌ای فایل Pythonی داشته باشد که خودش `NTG(...)` را صدا می‌زند، آن زیرپوشه کامل نادیده گرفته می‌شود (NTG مستقل خودش را دارد).
- هر `<name>.ntg` را به `<name>.py` کنار خودش کامپایل می‌کند.
- خروجی پیش‌فرض یک **ویجت** با نام فایل است؛ مثلاً `index.ntg` → `def index(view):`.
  با هدر `Plugin:(...)` خروجی پلاگین `async def index(...):` می‌شود.
- فایل `ntg.css` کنار فایل Python ساخته می‌شود.
- `strict=True` اولین خطای کامپایل را raise می‌کند؛ پیش‌فرض `False` است و خطاها چاپ می‌شوند.

نمونهٔ فایل `.ntg`:

```text
Widget:(lang)

section(Class="card")
    h1:"Hello {lang}"
    p:"Welcome to NTG"
```

استفاده در route:

```python
from nexelpy import Route, View
from views.index import index

@Route("/")
async def home():
    x = View(__file__, title="NTG")
    index(x, lang="en")
    return x.RESPONSE()
```

اگر بخواهی خروجی پلاگین باشد، خط اول را `Plugin:(...)` بگذار:

```text
Plugin:(lang)
section:
    h1:"Hello {lang}"
```

```python
async def index(lang):
    x = Plugin(__file__)
    ...
    return x.RESPONSE()
```

ویجت سریع‌تر است چون نه `Plugin` می‌سازد و نه `RESPONSE()` را پردازش می‌کند؛
فقط روی آبجکت `View` که به‌عنوان اولین ورودی می‌گیرد رندر می‌کند. ورودی
`view` خودکار اضافه می‌شود، پس در `Widget:(...)` پارامتری به نام `view`
تعریف نکن.

نکات NTG:

- هر خط یا تگ است یا Python خام.
- تگ: `name(attrs){search}: text` (شکل قدیمی `name:(attrs)` هم هنوز پذیرفته می‌شود).
- attributeها عیناً داخل پرانتز call قرار می‌گیرند.
- `Class` با حرف بزرگ برای class.
- متن شامل `{...}` به f-string تبدیل می‌شود.
- `def` برای widget و فراخوانی با پرانتز مثل پایتون: `helper():` یا `helper(args):`؛ `callFunc:` هم برای فراخوانی ساده هست.
- هدر `Plugin:(...)` یا `Widget:(...)` نوع خروجی فایل را تعیین می‌کند؛ بدون هدر پیش‌فرض ویجت است.
- ویجت می‌تواند المنت‌ها را با `NAME=tag(attrs)` نام‌گذاری و با `return NAME` یا `return A, B` برگرداند.
- فراخوانی بلوکی `helper():` نام‌های برگشتی را می‌گیرد و خط `NAME:` داخل آن فرزندان را به همان المنت اضافه می‌کند؛ المنت در جای اصلی خودش در DOM می‌ماند.
- اگر helper فقط یک المنت برگرداند، فرزندان مستقیم داخل بلوک `helper():` خودکار داخل همان المنت قرار می‌گیرند و خروجی به‌صورت `with helper(__nexel__=x):` تولید می‌شود؛ بدون فرزند فقط `helper(__nexel__=x)`.
- جستجو: `search:"/doc"` آدرس صفحه را تعیین می‌کند و `{keyword:"a b", tags:"h2 h3"}` بعد از اتریبیوت‌ها و قبل از کولن، آن المنت را قابل‌جستجو می‌کند. `tags:"*"` همهٔ تگ‌ها را جمع می‌کند و `tags:"section"` روی خود section همهٔ متن داخلش را جمع می‌کند. شکل لیستی `[term1,term2]` و `tags:["h2","h3"]` هم برای سازگاری پذیرفته می‌شود. شناسهٔ خودکار از یک توکن ثابت URL+نام فایل و شمارندهٔ `-1`، `-2` ساخته می‌شود؛ داخل helperها از تابع `_ntg_id` با شمارندهٔ صفحه‌ای استفاده می‌شود تا هر فراخوانی شناسهٔ یکتا بگیرد.
- خروجی جستجو در `ntg_search.py` کنار رانر `NTG(__file__)` با دیکشنری `SEARCH_INDEX` ذخیره می‌شود؛ متن داینامیک `{...}` در جمع‌آوری خودکار رد می‌شود.
- تگ‌های `pre`, `code`, `textarea`, `script`, `style` بدنهٔ متنی می‌گیرند.
- اگر پلاگین پارامتر اجباری دارد، از route دیگری با `await index(lang="fa")` صدا بزن.

### 3.17. Middleware

```python
from nexelpy import Middleware

@Middleware(name="logger")
class LoggingMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            print(scope["method"], scope["path"])
        await self.app(scope, receive, send)
```

امضا:

```python
Middleware(name: str, after: str | None = None)
```

قواعد:

- `name` باید یکتا باشد.
- `after` نام middleware دیگری است که این middleware باید بعد از آن قرار بگیرد.
- `__init__` باید همگام باشد و `app` را ذخیره کند.
- `__call__` باید `async` باشد و در پایان `await self.app(scope, receive, send)` را صدا بزند.
- برای رد کردن درخواست، یک Response بساز و با `await response(scope, receive, send)` بفرست، سپس `return`.
- middlewareها خودکار کشف می‌شوند؛ فقط کافی است فایلشان decorator داشته باشد.

### 3.18. هوک‌های اجرا: `@Run`

```python
from nexelpy import Run

@Run("before")
def setup():
    ...

@Run("after")
async def cleanup():
    ...
```

امضا:

```python
Run(when: Literal["before", "after"])
```

رفتار:

- `"before"`: قبل از ثبت routeها اجرا می‌شود.
- `"after"`: بعد از ثبت routeها اجرا می‌شود.
- فایل‌های دارای `@Run` خودکار کشف و import می‌شوند.
- تابع می‌تواند `def` یا `async def` باشد.
- یک ماژول نمی‌تواند هم `@Run("before")` و هم `@Route` داشته باشد؛ در این صورت `HookConflictError` رخ می‌دهد. برای رفع، هوک را به فایل جدا منتقل کن یا از `@Run("after")` استفاده کن.

### 3.19. ساخت HTML بدون Response: `HTMLBuilder`

برای تولید رشتهٔ HTML (مثلاً برای ایمیل یا ذخیره‌سازی) از `HTMLBuilder` استفاده کن:

```python
from nexelpy import HTMLBuilder

html = HTMLBuilder(title="Welcome")
html.h1("Hello")
html.p("This is raw HTML output.")
text = html.render()  # str
```

امضا:

```python
HTMLBuilder(title="NexelPy")
render() -> str
```

`HTMLBuilder` همان متدهای عنصری `View` را دارد، ولی Response نمی‌سازد و فقط رشتهٔ HTML برمی‌گرداند.

### 3.20. WebSocket: `WebSocket` و `Vsocket`

وب‌سوکت در NexelPy دو سطح دارد:

- `WebSocket`: نسخهٔ کلاسیک و سبک؛ برای ارسال/دریافت JSON، متن و بایت و مدیریت اتصال‌ها.
- `Vsocket`: نسخهٔ مدرن؛ از `WebSocket` و `Vapi` ارث می‌برد و مثل `Vapi` ویو HTML می‌سازد و در قالب JSON (`view` + `QE_links_header` + `status_message` + داده‌ها) برمی‌گرداند.

روت وب‌سوکت با `methods="websocket"` تعریف می‌شود:

```python
from nexelpy import Route, WebSocket

@Route("/chat", methods="websocket")
async def chat():
    x = WebSocket(__file__)
    data = await x.receive_json()
    x.USER(data["user"])
    return x.RESPONSE_json(echo=data)
```

#### چرخهٔ اجرا (بسیار مهم)

- wrapper فریمورک خودش `accept` می‌کند، context را ست می‌کند، در حلقه منتظر پیام می‌ماند و handler را **فقط وقتی پیام رسید** اجرا می‌کند.
- handler به ازای هر پیام یک بار اجرا می‌شود؛ پس `while True`، `accept`، `try/except WebSocketDisconnect` و `finally` ننویس.
- هر بار که handler اجرا می‌شود، `WebSocket`/`Vsocket` جدید ساخته می‌شود؛ state روی خود `x` بین پیام‌ها حفظ نمی‌شود.
- wrapper در پایان اتصال، اتصال را از `connections` پاک می‌کند.
- اگر handler خطای غیر WebSocket بدهد، wrapper در پروداکت لاگ می‌کند، تلاش می‌کند `{"error": ...}` بفرستد و اتصال را می‌بندد.

#### دریافت پیام

- `await x.receive_json(*keys)` ← پیام فعلی را JSON می‌خواند.
- `await x.receive_text(*keys)` ← متن فعلی.
- `await x.receive_bytes(*keys)` ← بایت فعلی.
- `await x.REQUEST.payload("JSON" | "TEXT" | "BYTES", *keys)` ← همان رفتار با انتخاب صریح.
- `await x.REQUEST.payload()` ← تشخیص خودکار: JSON معتبر ← dict/list، متن غیر JSON ← str، بایت ← bytes.
- `x.receive_*` و `payload` **منتظر پیام بعدی نمی‌مانند**؛ wrapper پیام را از قبل گرفته و در context گذاشته است.

#### ارسال پیام

- `await x.send_json(data)`, `await x.send_text(text)`, `await x.send_bytes(data)`
- `await x.send(data)` ← خودکار: `bytes` ← bytes، `str` ← text، بقیه ← JSON
- `return x.RESPONSE_json(**data)` ← wrapper با `send_json` می‌فرستد
- `return x.RESPONSE_text(text)` ← wrapper با `send_text` می‌فرستد
- `return x.RESPONSE_bytes(data)` ← wrapper با `send_bytes` می‌فرستد
- `return x.RESPONSE(data)` ← wrapper بر اساس نوع ارسال می‌کند
- `return None` ← چیزی ارسال نمی‌شود (وقتی خودت مستقیم `send_*` کرده‌ای)
- `await x.close(code=1000, reason="")` ← بستن اتصال

#### مدیریت اتصال و کاربر

- `x.USER(user_id)` ← اتصال فعلی را با `user_id` در مدیر ثبت می‌کند؛ احراز هویت نیست.
- `x.connections` ← مدیر اتصال‌های همان app: `get(user_id)`, `all()`, `await send_to(user_id, data)`, `await broadcast(data, exclude=...)`.
- `await x.send_to(user_id, data)` ← ارسال JSON به یک کاربر؛ اگر نباشد `False`.
- `await x.broadcast(data, exclude=None)` ← ارسال JSON به همه؛ تعداد ارسال موفق را برمی‌گرداند.
- `x.user_id` فقط روی همان نمونهٔ `x` معتبر است؛ چون handler per-message است، اگر در پیام بعدی لازمش داری دوباره `x.USER(...)` را صدا بزن یا هویت را در payload/session نگه دار.
- مدیر اتصال in-memory و per-app است؛ برای چند worker در پروداکت به Redis یا مشابه نیاز داری.

#### اطلاعات handshake و تغییر سشن

- `x.REQUEST.cookies(...)`, `headers(...)`, `args(...)`, `path_params(...)`, `client()`, `url()`, `state(...)` از handshake وب‌سوکت می‌خوانند.
- کوکی/هدر در طول اتصال ثابت است؛ اگر کاربر وسط اتصال logout/login کند یا session عوض شود، WebSocket فعلی متوجه نمی‌شود و `x.REQUEST.cookies(...)` همان مقدار اولیه را برمی‌گرداند.
- راه‌حل: `session_id` را در handshake بگیر و در هر پیام حساس (یا دوره‌ای) session را از Redis/DB بررسی کن؛ یا در JSON یک `session_version`/توکن قابل اعتبارسنجی بفرست و با وضعیت فعلی مقایسه کن. در صورت mismatch:

```python
await x.close(code=4001, reason="session changed")
return None
```

کلاینت باید در `onclose` با کد `4001` اتصال را دوباره باز کند تا handshake جدید کوکی جدید را بیاورد. هرگز `user_id` خام JSON را به‌عنوان هویت معتبر قبول نکن.

نمونهٔ `Vsocket`:

```python
from nexelpy import Route, Vsocket

@Route("/products/live", methods="websocket")
async def live_products():
    x = Vsocket(__file__)
    data = await x.REQUEST.payload("JSON")
    x.h3(f"Product {data['id']}")
    x.p("Price updated")
    return x.RESPONSE(product_id=data["id"])
```

خروجی `Vsocket.RESPONSE(...)` همان ساختار `Vapi` است:

```json
{
  "view": "<h3>Product 1</h3><p>Price updated</p>",
  "QE_links_header": "...",
  "status_message": "",
  "product_id": 1
}
```

`Vsocket` همهٔ متدهای `WebSocket` را دارد و علاوه بر آن متدهای تگ HTML مثل `x.p`, `x.div`, `x.h1`, `x.span`, `x.importPlugin` و... را از `Vapi`/`PluginBuilder` به ارث می‌برد. `Vsocket.RESPONSE(...)` یک `dict` برمی‌گرداند (نه `JSONResponse`) و `status_code` آن در بدنهٔ JSON قرار نمی‌گیرد.

نکات مرزی:

- `x.USER(user_id)` را از سشن/توکن معتبر بگیر؛ `user_id` فرستاده‌شده در JSON قابل جعل است.
- `WebSocket`/`Vsocket` باید فقط داخل handler وب‌سوکت ساخته شوند، چون به context وب‌سوکت وابسته‌اند.
- `x.Headers` در وب‌سوکت برای هدرهای HTTP پاسخ قابل استفاده نیست، چون wrapper قبل از handler اتصال را `accept` کرده است.

---

## 4) الگوهای رایج

### 4.1. Route با پارامتر query و HTML

```python
from nexelpy import Route, View

@Route("/hello")
async def hello():
    x = View(__file__, title="Hello")
    name = await x.REQUEST.args("name") or "Guest"
    x.h1(f"Hello, {name}!")
    return x.RESPONSE()
```

درخواست:

```text
GET /hello?name=Ali
```

### 4.2. JSON API

```python
from nexelpy import Route, RestApi

@Route("/api/health", methods=["GET"])
async def health():
    api = RestApi(__file__)
    return api.RESPONSE_json(status=True, service="nexelpy")
```

پاسخ:

```json
{"status": true, "service": "nexelpy"}
```

### 4.3. دریافت JSON و ارسال پاسخ

```python
from nexelpy import Route, RestApi

@Route("/api/echo", methods=["POST"])
async def echo():
    api = RestApi(__file__)
    data = await api.REQUEST.json()
    return api.RESPONSE_json(received=data, status_code=200)
```

### 4.4. فرم POST + redirect

```python
from nexelpy import Route, View

@Route("/login", methods=["GET", "POST"])
async def login():
    x = View(__file__, title="Login")

    if await x.REQUEST.method() == "POST":
        username = await x.REQUEST.payload("POST", "username")
        if username:
            x.set_Cookie("user", username, httponly=True)
            x.redirect("/dashboard")

    with x.form(action="/login", method="POST"):
        x.input(type="text", name="username")
        x.input(type="password", name="password")
        x.submit("Login")

    return x.RESPONSE()
```

### 4.5. فایل استاتیک و ارسال فایل

ساختار:

```text
project/
├── main.py
└── static/
    └── logo.png
```

در HTML:

```python
x.img(src="/static/logo.png")
```

ارسال فایل از route:

```python
from nexelpy import Route, RestApi

@Route("/download")
async def download():
    api = RestApi(__file__)
    return api.RESPONSE_file(
        "/static/logo.png",
        download_name="logo.png",
        disposition="attachment",
    )
```

قواعد سرو استاتیک:

- هر پوشه‌ای با نام `static` در پروژه، محتوایش زیر `/static/...` سرو می‌شود.
- فایل‌های `.css`، `.js` و `.html` در هر جای پروژه هم سرو می‌شوند.
- فایل‌های دیگر خارج از `static/` سرو نمی‌شوند.
- با `Nexelpy(__file__, mountStatics=False)` می‌توان سرو استاتیک داخلی را خاموش کرد (مثلاً پشت Nginx).

### 4.6. پلاگین قابل استفادهٔ مجدد

```python
# plugins/card.py
from nexelpy import Plugin

async def card(title, text):
    x = Plugin(__file__)
    with x.div(Class="card"):
        x.h3(title)
        x.p(text)
    return x.RESPONSE()
```

```python
# views/home.py
from nexelpy import Route, View
from plugins.card import card

@Route("/")
async def home():
    x = View(__file__, title="Home")
    x.importPlugin(await card("Title", "Body"))
    return x.RESPONSE()
```

### 4.7. Middleware احراز هویت ساده

```python
from nexelpy import Middleware
from starlette.responses import PlainTextResponse

@Middleware(name="auth")
class AuthMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        if scope["path"].startswith("/protected"):
            token = dict(scope.get("headers", [])).get(b"x-auth-token", b"").decode()
            if token != "secret":
                response = PlainTextResponse("Unauthorized", status_code=401)
                await response(scope, receive, send)
                return

        await self.app(scope, receive, send)
```

### 4.8. خطاها و پاسخ خطا

در حالت توسعه (`app.run()`)، اگر handler خطای مدیریت‌نشده بدهد، NexelPy صفحهٔ خطای گرافیکی نشان می‌دهد. در تولید (`uvicorn`)، traceback لاگ می‌شود و Starlette پاسخ 500 می‌دهد.

برای خطای کنترل‌شده:

```python
from nexelpy import Route, RestApi

@Route("/api/item")
async def get_item():
    api = RestApi(__file__)
    item_id = await api.REQUEST.args("id")

    if not item_id or not item_id.isdigit():
        return api.RESPONSE_json(
            error="Invalid item id",
            status_code=400,
        )

    return api.RESPONSE_json(item_id=int(item_id))
```

---

## 5) دیتابیس با Piccolo ORM و هوک `@Run`

در NexelPy از **Piccolo ORM** استفاده می‌شود. ساخت جدول‌ها را در هوک `@Run("before")` انجام بده تا قبل از ثبت routeها آماده باشند.

### 5.1. تعریف دیتابیس و جدول

```python
# db.py
from nexelpy import Pathing
from piccolo.columns import Integer, Varchar
from piccolo.engine.sqlite import SQLiteEngine
from piccolo.table import Table

DB = SQLiteEngine(path=str(Pathing(__file__, "./app.sqlite")))


class Product(Table, db=DB):
    name = Varchar()
    price = Integer()
    stock = Integer(default=0)
    image = Varchar(default="/static/placeholder.png")
```

> برای مسیر فایل دیتابیس از `Pathing` خود NexelPy استفاده کن؛ نیازی به `pathlib` نیست.

### 5.2. ساخت جدول‌ها با هوک `@Run("before")`

```python
# startup.py
from nexelpy import Run
from db import Product


@Run("before")
async def init_database():
    await Product.create_table(if_not_exists=True)
```

نکته:

- این فایل خودکار کشف و import می‌شود چون `@Run` دارد.
- `init_database` می‌تواند `async def` باشد؛ NexelPy آن را await می‌کند.
- در این فایل `@Route` ننویس (ترکیب `@Run("before")` و `@Route` خطای `HookConflictError` می‌دهد).

### 5.3. مثال کامل: کارد محصول + Select/Insert/Update/Delete در یک ویو

```python
# views/products.py
from nexelpy import Route, View
from db import Product


@Route("/products", methods=["GET"])
async def products_page():
    x = View(__file__, title="Products")

    # Select: همهٔ محصولات به ترتیب id
    rows = await Product.select().order_by(Product.id)

    for row in rows:
        # کارد سادهٔ محصول
        with x.div(Class="card"):
            x.img(src=row["image"], alt=row["name"])
            x.h3(row["name"])
            x.p(f"Price: {row['price']}")
            x.p(f"Stock: {row['stock']}")

    return x.RESPONSE()


@Route("/products/create", methods=["POST"])
async def create_product():
    x = View(__file__)

    name, price, stock = await x.REQUEST.payload(
        "POST", "name", "price", "stock"
    )

    if name and price:
        # Insert
        await Product.insert(
            Product(
                name=name,
                price=int(price),
                stock=int(stock or 0),
            )
        )

    x.redirect("/products")


@Route("/products/update", methods=["POST"])
async def update_product():
    x = View(__file__)

    product_id, stock = await x.REQUEST.payload("POST", "id", "stock")

    if product_id and stock is not None:
        # Update: فقط stock محصول مشخص
        await Product.update({Product.stock: int(stock)}).where(
            Product.id == int(product_id)
        )

    x.redirect("/products")


@Route("/products/delete", methods=["POST"])
async def delete_product():
    x = View(__file__)

    product_id = await x.REQUEST.payload("POST", "id")

    if product_id:
        # Delete
        await Product.delete().where(Product.id == int(product_id))

    x.redirect("/products")
```

نمونهٔ فیلتر و خواندن یک ردیف:

```python
in_stock = await Product.select().where(Product.stock > 0)
one = await Product.select().where(Product.id == 1).first()  # dict یا None
count = await Product.count()
```

> **نکته:** `select()` در Piccolo 1.x لیستی از `dict` برمی‌گرداند؛ با `row["name"]` مقدار بگیر، نه `row.name`.

---

## 6) محدودیت‌ها و خطاهای متداول

| اشتباه | نتیجه | راه‌حل درست |
|---|---|---|
| `def handler():` به‌جای `async def` | `SyncFunctionError` و توقف برنامه | همیشه `async def` |
| `@Route` در `main.py` | route ثبت نمی‌شود (فایل اصلی اسکن نمی‌شود) | در `main.py` از `@app.route` استفاده کن |
| مسیر بدون `/` مثل `"users"` | `InvalidRouteError` | `"/users"` |
| `prefix` با `/` انتهایی مثل `"/api/"` | `InvalidRouteError` | `"/api"` |
| `prefix` با آیتم غیررشته در لیست مثل `["/docs", 1]` | `InvalidRouteError` | همهٔ آیتم‌ها رشته باشند |
| `sitemap="yes"` یا دیکشنری با مقدار غیررشته | `InvalidSitemapError` | `sitemap=True` یا `{"lastmod": "2026-12-17"}` |
| دو route با مسیر یکسان | `DuplicateRouteError` | مسیرها را یکتا کن |
| دو `@Route` با یک path و methodهای متفاوت | `DuplicateRouteError` | یک route با `methods=["GET", "POST"]` بساز |
| فراموش کردن `return x.RESPONSE()` | warning و پاسخ نامعتبر | همیشه Response را return کن |
| استفاده از `class=` در Python | SyntaxError | `Class="..."` |
| `data-id` در kwargs | SyntaxError | `data__id="..."` |
| `add_raw_header(X_Custom_Header="v")` | نام هدر `X_Custom_Header` می‌شود (تک‌آندرلاین تبدیل نمی‌شود) | `add_raw_header(X__Custom__Header="v")` |
| `await x.importPlugin(...)` | خطا؛ `importPlugin` همگام است | `x.importPlugin(await plugin())` |
| `x.redirect(...)` و ادامهٔ کد | کد بعدی اجرا نمی‌شود | بعد از redirect کد ننویس یا `return` نکن |
| `@Run("before")` و `@Route` در یک فایل | `HookConflictError` | فایل جدا یا `@Run("after")` |
| `Run("befor")` | `ValueError` | فقط `"before"` یا `"after"` |
| `x.REQUEST.args()` بدون `await` | coroutine برمی‌گردد | `await x.REQUEST.args(...)` |
| `x.REQUEST.set_state()` با `await` | خطا؛ همگام است | بدون `await` |
| `x.REQUEST` بیرون از route | `RuntimeError` | فقط داخل handler استفاده کن |
| `RestApi.url()` یا `RestApi.redirect()` | AttributeError | `RestApi` این متدها را ندارد؛ از `RESPONSE_redirect` یا `View` استفاده کن |
| `Quickdesign` از `nexelpy` | ImportError | `from nexelpy import QuickDesign` |
| `Nextyle` با breakpoint `xl` | breakpoint پیش‌فرض وجود ندارد | از `sm/md/lg/ws/ul/uw` استفاده کن یا kwarg سفارشی بده |
| `Nexcript` با TypeScript روی Node قدیمی | `RuntimeError` | Node.js `22.6+` نصب کن |
| `RESPONSE_html_jinja` بدون `jinja2` | ImportError | `jinja2` را نصب کن |
| `RESPONSE_file("./x")` از پوشهٔ اشتباه | فایل پیدا نمی‌شود | `./` نسبت به فایل Python، `/` نسبت به ریشهٔ پروژه |
| `NTG` بدون `@Run("before")` | فایل‌های `.ntg` کامپایل نمی‌شوند | `NTG(__file__)` را در هوک `@Run("before")` صدا بزن |
| دسترسی به `row.name` در Piccolo | خطا | `row["name"]` |
| `Task.insert({"title": "x"})` در Piccolo 1.x | ممکن است کار نکند | `Task.insert(Task(title="x"))` |
| فراموش کردن `await` روی `create_table` / `insert` / `select` | query اجرا نمی‌شود | همهٔ queryهای Piccolo را `await` کن |

---

## 7) قواعد پروژه

### 7.1. ساختار پیشنهادی

```text
my-project/
├── main.py              # Nexelpy(__file__) + @app.route + app.run()
├── .nexelpy             # خودکار توسط NexelPy ساخته می‌شود
├── db.py                # SQLiteEngine + Tableها
├── startup.py           # @Run("before") برای ساخت جدول/NTG/QuickDesign
├── static/              # فایل‌های عمومی: تصویر، فونت، ...
├── views/               # routeها و صفحه‌ها
│   ├── home.py
│   └── api.py
├── plugins/             # پلاگین‌های قابل استفادهٔ مجدد
│   └── card.py
├── styles/              # فایل‌های Nextyle/QuickDesign
├── scripts/             # فایل‌های Nexcript
├── templates/           # قالب‌های Jinja2 (در صورت استفاده)
└── tests/               # تست‌ها
    └── test_app.py
```

### 7.2. نام‌گذاری

- فایل‌ها و ماژول‌ها: `snake_case` (مثلاً `user_profile.py`).
- توابع handler: `snake_case` و توصیفی (مثلاً `list_users`).
- مسیرها: kebab-case یا plural (مثلاً `/user-profile`, `/api/tasks`).
- کلاس‌های Table: PascalCase مفرد (مثلاً `Task`, `User`).
- نام middleware: یکتا و kebab-case یا snake_case (مثلاً `auth`, `rate_limit`).
- نام فایل `.ntg`: با نام تابع خروجی یکی است؛ مثلاً `home.ntg` → `home.py` و `async def home()`.

### 7.3. قواعد ساختار

- `main.py` فقط برای ساخت app، routeهای دستی و اجراست.
- منطق routeها را در `views/` نگه دار؛ هر فایل می‌تواند چند route داشته باشد.
- منطق دیتابیس را در `db.py` نگه دار و از routeها import کن.
- کدهای راه‌اندازی (ساخت جدول، کامپایل NTG، ساخت CSS) را در فایل‌های دارای `@Run("before")` بگذار.
- از import کردن فایل‌های دارای `@Route` در `main.py` پرهیز کن؛ scanner خودش آن‌ها را پیدا می‌کند.
- پوشه‌های `__pycache__`, `.git`, `.venv`, `venv`, `env`, `node_modules`, `__nexelpy__` اسکن نمی‌شوند.

### 7.4. اجرای تست‌ها

در پروژهٔ خودت:

```bash
python3 -m pytest -q
```

تست‌های خود فریمورک NexelPy:

```bash
python3 -m pytest tests/unit -q
python3 -m pytest ntg/tests -q
```

---

## 8) QuickEvent — رفتارهای تعاملی بدون JavaScript دستی

**QuickEvent** یک فریمورک attribute-driven برای DOM، رویدادها و تغییر عناصر است که برای استفاده با NexelPy ساخته شده. در QuickEvent هر رفتار یک **command** است که به‌صورت لیست نوشته می‌شود:

```python
["setText", "#my-paragraph", "hello world!"]
```

ترکیب NexelPy + Nextyle + QuickDesign + QuickEvent باعث می‌شود کل پروژه (HTML، CSS، JS/تعاملات، دیتابیس و سرور) را با Python بنویسی و لازم نباشد برای هر رفتار کوچک فایل JavaScript جدا بنویسی.

### 8.1. راه‌اندازی در NexelPy

QuickEvent را با دو تگ در `head` صفحه لود کن:

```python
from nexelpy import Route, View

@Route("/demo", methods=["GET"])
async def demo():
    x = View(__file__, title="QuickEvent Demo")

    x.script(
        parent=x.headTag,
        type="module",
        props="defer",
        src="https://cdn.jsdelivr.net/gh/NexeLinstance/quickevent@main/dist/quickevent.min.js",
    )
    x.link(
        parent=x.headTag,
        rel="stylesheet",
        href="https://cdn.jsdelivr.net/gh/NexeLinstance/quickevent@main/dist/quickevent-markers.css",
    )

    x.button("click me", click=["setText", "#my-paragraph", "hello world!"])
    x.p("click the button", id="my-paragraph")
    return x.RESPONSE()
```

نکته‌ها:

- در NexelPy می‌توانی commandها را به‌صورت list پایتونی بنویسی؛ `TagBuilder` آن‌ها را به JSON معتبر در attribute تبدیل می‌کند.
- برای attributeهای دارای خط تیره از `__` استفاده کن: `submenu__delay=200` → `submenu-delay="200"`.
- `x.scoping(...)` در NexelPy یک `div` با `data-scoping` می‌سازد که QuickEvent با `{scopingSelector}` از آن استفاده می‌کند.
- اگر چند command در یک event بنویسی، به‌صورت موازی اجرا می‌شوند؛ برای ترتیب از `["then"]` یا commandهای flow (مثل `if`, `for`, `ajaxSuccess`, `ajaxError`) استفاده کن.

### 8.2. رویدادها (Events)

برای فعال کردن هر رویداد، همان نام را به‌عنوان attribute بده:

| رویداد | توضیح |
|---|---|
| `click` | کلیک |
| `dblclick` | دابل‌کلیک |
| `keyup` | رها کردن کلید |
| `keydown` | فشردن کلید |
| `change` | تغییر مقدار |
| `submit` | ارسال فرم |
| `focusin` | ورود فوکوس |
| `mouseenter` | ورود موس |
| `mouseleave` | خروج موس |
| `tick` | تایمر هر ثانیه |
| `loadDom` | آماده شدن DOM |

رفتارها:

- `click`، `dblclick` و `submit` به‌صورت خودکار `event.preventDefault()` صدا می‌زنند؛ مثلاً لینک با `click` ناوبری نمی‌کند.
- `mouseenter` و `mouseleave` فقط روی همان عنصر اجرا می‌شوند و از فرزندان bubble نمی‌کنند.
- چند command در یک event موازی‌اند؛ commandهای flow بدنهٔ خود را کامل می‌کنند و بعد command بعدی اجرا می‌شود.
- برای ارسال فرم با Ajax، روی فرم `submit=[["ajax", ...], ["ajaxSuccess", [...]]]` بگذار؛ چون `submit` خودش `preventDefault` می‌کند، صفحه reload نمی‌شود.

مثال چند command در یک رویداد:

```python
x.button(
    "click me",
    click=[
        ["setText", "#my-paragraph", "this is new content"],
        ["setText", "#my-title", "this is new title"],
    ],
)
```

### 8.3. دسته‌های command

#### متن

```python
["setText", "#selector", "text", "delay"]
["appendText", "#selector", "text", "delay"]
["prependText", "#selector", "text", "delay"]
["getText", "#selector"]
["getText", "#selector", "alias"]
["getText", "#selector", "alias", "expression"]
```

`setText` متن را به‌صورت رشته قرار می‌دهد؛ HTML را به DOM اضافه نمی‌کند. `getText` مقدار را برمی‌گرداند و می‌تواند در متغیر `alias` ذخیره شود:

```python
click=[
    ["getText", "#el1", "my_p"],
    ["setText", "#el2", "text is {my_p}"],
]
```

#### HTML

```python
["setHtml", "#selector", "html", "delay"]
["appendHtml", "#selector", "html", "delay"]
["prependHtml", "#selector", "html", "delay"]
["getHtml", "#selector", "alias", "expression"]

["setHtmlTrust", "#selector", "html", "delay"]
["appendHtmlTrust", "#selector", "html", "delay"]
["prependHtmlTrust", "#selector", "html", "delay"]
```

- `setHtml`/`appendHtml`/`prependHtml` از DOMPurify با whitelist محدود استفاده می‌کنند؛ تگ‌های مجاز محدودند (`b`, `i`, `em`, `strong`, `a`, `p`, `br`, `ul`, `ol`, `li`, `span`, `div`, `pre`, `code`) و attributeهای مجاز فقط `href`, `title`, `target`, `class`, `id`, `rel` هستند.
- برای HTML تولیدشده توسط سرور خودت (مثل `Vapi`) از `...Trust` استفاده کن؛ این نسخه‌ها sanitize نمی‌کنند. هرگز HTML ورودی کاربر را مستقیم به `...Trust` نده.

#### مقدار و ویژگی‌ها

```python
["setValue", "#selector", "value", "delay"]
["getValue", "#selector", "alias", "expression"]

["addClass", "#selector", "class", "delay"]
["removeClass", "#selector", "class", "delay"]
["toggleClass", "#selector", "class", "delay"]
["setClass", "#selector", "class", "delay"]

["addStyle", "#selector", "style", "delay"]
["removeStyle", "#selector", "style", "delay"]
["toggleStyle", "#selector", "style", "delay"]
["setStyle", "#selector", "style", "delay"]

["addProps", "#selector", "Props", "delay"]
["setProps", "#selector", "Props", "delay"]
["removeProps", "#selector", "Props", "delay"]
["toggleProps", "#selector", "Props", "delay"]

["addAttr", "#selector", "Attribute key", "Attribute value", "delay"]
["setAttr", "#selector", "Attribute key", "Attribute value", "delay"]
["removeAttr", "#selector", "Attribute key", "delay"]
["getAttr", "#selector", "Attribute key", "alias", "expression"]
```

مثال:

```python
x.button("click", click=["addStyle", "#el1", "color:red;margin:8px;", 0])
x.button("open", click=["addProps", "this", "disabled"])
x.button("show", click=["addClass", "#el1", "active"])
```

#### انیمیشن

```python
["animate", "selector", {"css property": "value"}, "delay", "duration", "ease"]
```

```python
["animate", "this", {"color": "red", "margin": "8px"}, 0, 2000, "ease"]
```

#### JSON، متغیرها و localStorage

```python
["setJson", "selector", "name", {"key": "value"}]
["getJson", "selector", "name", "alias"]

["var", "name", value]
["list", "name", value]
["dict", "name", value]

["setLocalStorage", "key", "value"]
["getLocalStorage", "key", "alias"]
["removeLocalStorage", "key"]
```

`setJson`/`getJson` برای نگه‌داری دادهٔ ساخت‌یافته روی یک عنصر (attribute `data-json-{name}`) هستند. `setLocalStorage`/`getLocalStorage` داده را در مرورگر نگه می‌دارند و برخلاف cookie در هر درخواست ارسال نمی‌شوند.

#### ابزارها

```python
["wait", "ms"]
["then"]
["debounce", "ms"]
["log", "value"]
["redirect", "url"]
["reload"]
["scrollTo", "target", "parent_selector"]
["focus", "selector"]
["copyClipboard", "selector", "value"]
["pasteClipboard", "selector"]
```

مثال `debounce` برای جستجو:

```python
keyup=[
    ["debounce", 300],
    ["getValue", "#search", "q"],
    ["ajax", "/api/products/search", "GET", {"q": "{q}"}],
]
```

#### Ajax و Vapi

```python
["ajax", "url", "method", {"data": "value"}, {"custom": "headers"}]
["ajaxSuccess", ["commands"]]
["ajaxError", ["commands"]]
["ajaxError", ["commands"], {"statusCode": "custom message"}]
```

- `method` می‌تواند `GET`، `POST` یا `json` باشد؛ `json` به‌صورت POST با `Content-Type: application/json` ارسال می‌شود.
- پس از Ajax، متغیرهای رزروشده در همان event در دسترس‌اند:
  - `{response}`: بدنهٔ پاسخ (JSON/متن/FormData/Blob) یا `null` در خطای شبکه
  - `{status_code}`: کد وضعیت HTTP یا `0` در خطای شبکه
  - `{status_message}`: متن وضعیت HTTP
  - `{content_type}`: نوع محتوا
- `ajaxSuccess` و `ajaxError` فقط یکی اجرا می‌شوند و منتظر پاسخ Ajax می‌مانند.
- اگر بعد از `ajax` command مستقیم دیگری داری، با `["then"]` ترتیب را تضمین کن.
- در پاسخ Vapi، `{response.view}` قطعهٔ HTML سرور است و `{response.status_message}` پیام سرور. `QE_links_header` به‌صورت خودکار توسط QuickEvent در `head` تزریق می‌شود.

#### شرط، حلقه، تایمر و تابع سفارشی

```python
["if", ["Conditions"], ["commands"]]
["elif", ["Conditions"], ["commands"]]
["else", ["commands"]]

["for", "var name", "Iterators", ["commands"]]
["for", ["key", "value"], "dict/json", ["commands"]]

["setTick", "selector", "time", "mode"]
["playTick", "selector"]
["playTick", "selector", "time", "mode"]
["pauseTick", "selector"]
["resetTick", "selector", False]

["createFunc", ["input definitions"], ["function body"]]
["callFunc", "func_name", "selector", ["input values"]]
```

مثال شرط:

```python
click=[
    ["getAttr", "#el1", "score"],
    ["if", ["{score > 100}"], ["log", "User wins!"]],
    ["elif", ["{score < 20}"], ["log", "User lost!"]],
    ["else", ["log", "Continue"]],
]
```

مثال `for`:

```python
click=[
    ["for", "i", ["getAttr", "span", "number"], [
        ["log", "{i}"],
        ["setText", "#out", "{i}"],
    ]],
]
```

مثال تایمر:

```python
x.button("play", click=["playTick", "#my-div", "1:28:32", "--"])
x.div(id="my-div", tick=["setText", "this", "{tick}"])
```

در `tick` متغیرهای `{tick}`, `{tick.h}`, `{tick.m}`, `{tick.s}`, `{tick.total}` در دسترس‌اند.

مثال تابع سفارشی (`createFunc` / `callFunc`):

```python
# تعریف تابع روی یک عنصر پنهان
x.div(
    id="macros",
    set_color=["createFunc", ["color"], ["addStyle", "this", "color:{color}"]],
)

# صدا زدن تابع از هر جای صفحه
x.button("Blue", click=["callFunc", "set_color", "#macros", ["blue"]])
x.button("Green", click=["callFunc", "set_color", "#macros", ["green"]])
```

> `callFunc` همیشه آرگومان‌ها را به‌صورت یک list می‌گیرد؛ حتی برای یک ورودی: `["blue"]`.

#### دیالوگ، مودال و Collapse

```python
["showDialog", ["dialog"], ["anchor"], "delay", "duration"]
["hideDialog", "#dialog-tag", "delay", "duration"]

["showModal", "selector", {"backdrop style"}, "auto hide", "delay", "duration", "animation"]
["hideModal", "selector", "delay", "duration", "animation"]

["collapse", delay, duration]
["showCollapse", selector, delay, duration]
["hideCollapse", selector, delay, duration]
["toggleCollapse", selector, delay, duration]
```

مثال مودال:

```python
x.button("show modal", click=["showModal", "#modal", {}, True, 0, 500])
with x.dialog(id="modal"):
    with x.div(Class="bg=surface p=2rem br=0.5rem"):
        x.h2("Modal title")
        x.button("Close", click=["hideModal", "#modal", 0, 300])
```

`showModal` مودال را در Top Layer مرورگر قرار می‌دهد؛ `showDialog` برای منوها/پاپ‌اورهاست و backdrop یا focus trap ندارد.

#### Scoping (جلوگیری از تداخل selectorها)

در NexelPy:

```python
with x.scoping():
    x.p("Name", Class="name")
    x.button("Change", click=["setText", "{scopingSelector} .name", "Reza"])
```

`x.scoping()` یک `data-scoping` یکتا روی wrapper می‌گذارد. در QuickEvent، `{scopingSelector}` به نزدیک‌ترین والد دارای `data-scoping` اشاره می‌کند؛ بنابراین چند کارت تکراری با کلاس‌های یکسان با هم تداخل ندارند.

در Nextyle می‌توانی از `y.scoping()` و در Nexcript از `scoping()` استفاده کنی تا CSS/JS هم به همان scope محدود شود.

#### حالت توسعه و امنیت

- در حالت توسعه (`app.run()`)، NexelPy مسیر `GET /nexelpy/quickevent/debug-mode` را ثبت می‌کند و QuickEvent وضعیت dev را از آن می‌پرسد.
- در تولید این flag خاموش است (`quickEvent_debug_flag=False`) و QuickEvent ساکت می‌ماند.
- عبارت‌های QuickEvent در یک sandbox محدود ارزیابی می‌شوند؛ فقط operatorها و توابع مجاز (مثل `sum`, `min`, `max`, `avg`, `count`, `abs`, `floor`, `ceil`, `round`, `sqrt`, `pow`) در دسترس‌اند.
- attributeهای `on*` و `srcdoc` و URLهای ناامن (`javascript:`, `vbscript:`, `data:` به‌جز `data:image/*` برای `src`) بلاک می‌شوند.
- `runFunc` در نسخهٔ فعلی غیرفعال است؛ برای منطق سفارشی از `createFunc`/`callFunc` یا `Vapi` استفاده کن.

### 8.4. مثال یکپارچه: Nextyle + QuickDesign + QuickEvent + Vapi

```python
# views/products_ui.py
from nexelpy import Route, View, Nextyle, QuickDesign, Run


@Run("before")
def build_styles():
    QuickDesign(__file__)
    with Nextyle(__file__) as y:
        y.select(".product-card").padding("1rem", md="1.5rem").radius("0.75rem")
        y.select(".product-card").hover().box_shadow("0 8px 24px rgba(0,0,0,0.2)")


@Route("/products-ui", methods=["GET"])
async def products_ui():
    x = View(__file__, title="Products")

    x.script(
        parent=x.headTag,
        type="module",
        props="defer",
        src="https://cdn.jsdelivr.net/gh/NexeLinstance/quickevent@main/dist/quickevent.min.js",
    )
    x.link(parent=x.headTag, rel="stylesheet", href=x.url("./products_ui.css"))
    x.link(parent=x.headTag, rel="stylesheet", href=x.url("./quickdesign.css"))

    x.input(
        id="search",
        type="text",
        placeholder="Search...",
        keyup=[
            ["debounce", 300],
            ["getValue", "#search", "q"],
            ["ajax", "/api/products/search", "GET", {"q": "{q}"}],
            ["ajaxSuccess", [
                ["setHtmlTrust", "#results", "{response.view}"],
            ]],
            ["ajaxError", [
                ["setText", "#status", "Error {status_code}: {status_message}"],
            ]],
        ],
    )
    x.div(id="results")
    x.p(id="status")
    return x.RESPONSE()
```

در این معماری:

- **QuickDesign** کلاس‌های utility مثل `bg=surface p=1rem br=0.75rem` را به CSS تبدیل می‌کند.
- **Nextyle** استایل‌های اختصاصی و breakpointها را در Python می‌نویسد.
- **QuickEvent** تعامل‌ها (debounce، Ajax، به‌روزرسانی DOM) را بدون JS دستی مدیریت می‌کند.
- **Vapi** قطعهٔ HTML محصولات را در سرور می‌سازد و `QE_links_header` را برای بارگذاری خودکار CSS/JS قطعه برمی‌گرداند.

---

## 9) مرز دانسته‌ها

این بخش مهم‌ترین قاعده برای AI است:

1. **فقط از APIهای مستندشده در این فایل یا کد منبع استفاده کن.**
2. اگر کلاس، متد، پارامتر یا رفتاری در این راهنما نیست، **نام آن را حدس نزن**.
3. اگر قابلیتی لازم است ولی مستند نیست:
   - کد منبع نصب‌شدهٔ `nexelpy` را بررسی کن؛
   - یا از کاربر بپرس.
4. APIهای حدس‌زده‌شده مثل `x.json()`، `x.render()`، `app.get()`، `x.template()` یا `x.db()` را نساز مگر اینکه در کد منبع تأیید شده باشند.
5. اگر نسخهٔ نصب‌شده با نسخهٔ این راهنما (`1.16.16`) متفاوت است، اول نسخه را بررسی کن و رفتار واقعی همان نسخه را مبنا قرار بده.
6. برای قابلیت‌های خارج از NexelPy (مثل Piccolo، Starlette، Jinja2) از API رسمی همان کتابخانه استفاده کن و نسخهٔ نصب‌شده را در نظر بگیر.

---

## 10) چک‌لیست سریع قبل از تحویل کد

- [ ] `Nexelpy(__file__)` در `main.py` هست.
- [ ] همهٔ handlerها `async def` هستند.
- [ ] در `main.py` از `@app.route` و در بقیهٔ فایل‌ها از `@Route` استفاده شده.
- [ ] هر handler یک Response برمی‌گرداند.
- [ ] `Class` با حرف بزرگ و `__` برای خط تیره در attributeها استفاده شده.
- [ ] در نام هدرها هم برای خط تیره از `__` استفاده شده (مثلاً `X__Custom__Header`).
- [ ] `x.REQUEST` فقط داخل handler استفاده شده و متدهای async آن `await` شده‌اند.
- [ ] مسیرها با `/` شروع می‌شوند و `prefix` با `/` تمام نمی‌شود.
- [ ] برای دیتابیس، جدول‌ها در `@Run("before")` با `await Table.create_table(if_not_exists=True)` ساخته می‌شوند.
- [ ] queryهای Piccolo (`create_table`, `insert`, `select`, `update`, `delete`, `count`) همه `await` شده‌اند.
- [ ] فایل‌های `.ntg` با `NTG(__file__)` در `@Run("before")` کامپایل می‌شوند.
- [ ] تست‌ها با `python3 -m pytest -q` اجرا می‌شوند.
- [ ] هیچ API حدس‌زده‌شده‌ای در کد نیست.
