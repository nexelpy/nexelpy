# مستندات WebSocket و Vsocket در NexelPy

این سند رفتار واقعی پیاده‌سازی وب‌سوکت در NexelPy را توضیح می‌دهد:

- روت‌های وب‌سوکت و نحوهٔ ثبت آن‌ها
- wrapper و چرخهٔ عمر اتصال
- context و `x.REQUEST`
- مدیر اتصال‌ها (`WebSocketConnections`)
- کلاس کلاسیک `WebSocket`
- کلاس مدرن `Vsocket`
- سناریوها، خطاها و محدودیت‌ها

---

## ۱. نمای کلی و نقش فایل‌ها

| فایل | نقش |
|---|---|
| `mediator/websocket/wraper_handler.py` | wrapper اتصال، accept، حلقهٔ دریافت پیام، اجرای handler، ارسال خروجی، خطا و cleanup |
| `mediator/websocket/connections.py` | مدیر اتصال‌های per-app و متدهای `add/remove/get/all/send_to/broadcast` |
| `mediator/request_proxy/websocketProxy.py` | proxy وب‌سوکت برای `x.REQUEST` و `payload` |
| `mediator/request_proxy/request_object.py` | ContextVarهای request/websocket/message |
| `view/webSocket.py` | کلاس کلاسیک `WebSocket` |
| `view/vsocket.py` | کلاس مدرن `Vsocket` با ارث‌بری از `WebSocket` و `Vapi` |
| `mediator/registerations/route_protocol.py` | نرمال‌سازی و اعتبارسنجی `methods` و تشخیص protocol |
| `mediator/mainAppHelper/routes.py` | ثبت روت HTTP یا WebSocket روی Starlette |

معماری کلی:

```text
@Route("/ws", methods="websocket")
        │
        ▼
websocket_wraper_handler(handler)
        │
        ├── accept
        ├── set_websocket(...)
        ├── حلقهٔ receive
        ├── set_websocket_message(...)
        ├── handler()  ← handler کاربر
        ├── ارسال خروجی handler
        └── cleanup + reset context
```

---

## ۲. تعریف روت وب‌سوکت

### ۲.۱. دکوراتور `@Route`

```python
from nexelpy import Route

@Route("/ws/chat", methods="websocket")
async def chat():
    ...
```

یا در فایل اصلی:

```python
@app.route("/ws/chat", methods="websocket")
async def chat():
    ...
```

### ۲.۲. امضا و نرمال‌سازی `methods`

```python
normalize_methods(methods) -> list[str]
validate_methods(methods) -> tuple[bool, list[str] | str]
protocol_for_methods(methods) -> str
```

رفتار:

- `methods=None` یا لیست خالی ← `["GET"]`
- `methods="websocket"` ← `["WEBSOCKET"]`
- `methods=["get", "post"]` ← `["GET", "POST"]`
- `methods="websocket"` یا `["WEBSOCKET"]` ← protocol برابر `"websocket"`
- بقیهٔ حالت‌ها ← protocol برابر `"http"`
- ترکیب `"websocket"` با متد HTTP مثل `["GET", "websocket"]` مجاز نیست و خطای `InvalidMethodsError` می‌دهد.

### ۲.۳. قواعد روت

- handler باید `async def` باشد.
- handler هیچ پارامتری نمی‌گیرد؛ خودش با `WebSocket(__file__)` یا `Vsocket(__file__)` به context دسترسی می‌گیرد.
- روت‌های HTTP و WebSocket می‌توانند مسیر یکسان داشته باشند، ولی handler جدا لازم دارند.
- یکتایی روت بر اساس `(path, protocol)` است.
- دو روت WebSocket با مسیر یکسان ← `DuplicateRouteError`.
- دو روت HTTP با مسیر یکسان ← `DuplicateRouteError`.
- برای روت‌های WebSocket هشدار `handler_returns_none` نمایش داده نمی‌شود؛ چون برگرداندن `None` در WS معتبر است.
- ثبت نهایی روی Starlette از `app.router.add_websocket_route(...)` انجام می‌شود (با fallback به `app.add_websocket_route` در نسخه‌های قدیمی‌تر).

---

## ۳. wrapper وب‌سوکت

### ۳.۱. امضا

```python
websocket_wraper_handler(handler) -> endpoint
```

`handler` تابع async کاربر است. `endpoint` تابع async است که Starlette با `websocket` صدا می‌زند.

### ۳.۲. چرخهٔ اجرا

برای هر اتصال:

1. `set_websocket(websocket)` اجرا می‌شود.
2. مدیر اتصال همان app از `get_connection_manager(websocket.app)` گرفته می‌شود.
3. `await websocket.accept()` اجرا می‌شود.
4. حلقه شروع می‌شود:
   - `message = await websocket.receive()` منتظر پیام بعدی می‌ماند.
   - اگر `WebSocketDisconnect` یا `message["type"] == "websocket.disconnect"` باشد، حلقه تمام می‌شود.
   - `set_websocket_message(message)` اجرا می‌شود.
   - `result = await handler()` اجرا می‌شود.
   - context پیام در `finally` ریست می‌شود.
   - اگر `result is not None` باشد، خروجی ارسال می‌شود.
5. در `finally`:
   - `manager.remove_socket(websocket)` اتصال را از مدیر حذف می‌کند.
   - `reset_websocket(token)` context را ریست می‌کند.

### ۳.۳. ارسال خروجی handler

```python
_send_result(websocket, result)
```

رفتار بر اساس نوع `result`:

| نوع خروجی | نحوهٔ ارسال |
|---|---|
| `bytes` | `websocket.send_bytes(result)` |
| `str` | `websocket.send_text(result)` |
| `dict` / `list` / عدد / `bool` / سایر مقادیر JSONپذیر | `websocket.send_json(result)` |
| `None` | چیزی ارسال نمی‌شود |

نکته: اگر داخل handler خودت `await x.send_json(...)` یا `await x.send_text(...)` را صدا بزنی، باید `None` برگردانی تا wrapper دوباره چیزی نفرستد.

### ۳.۴. رفتار در خطاها

| وضعیت | رفتار wrapper |
|---|---|
| client قبل از `accept` قطع شود (`WebSocketDisconnect`) | خطا گرفته می‌شود، cleanup انجام می‌شود |
| `receive()` خطای `WebSocketDisconnect` بدهد | حلقه تمام می‌شود، cleanup انجام می‌شود |
| پیام disconnect دریافت شود | حلقه تمام می‌شود، cleanup انجام می‌شود |
| handler خطای `WebSocketDisconnect` بدهد | بی‌صدا حلقه تمام می‌شود |
| handler خطای دیگری بدهد | در پروداکت traceback لاگ می‌شود؛ سپس تلاش می‌شود `{"error": str(error)}` به‌صورت JSON ارسال شود؛ اتصال بسته می‌شود |
| ارسال پیام خطا هم شکست بخورد | خطای ارسال نادیده گرفته می‌شود |
| `_send_result` خطای `WebSocketDisconnect` بدهد | در `except WebSocketDisconnect` بیرونی گرفته می‌شود |
| `_send_result` خطای غیر WebSocket بدهد | به Starlette منتقل می‌شود؛ `finally` cleanup اجرا می‌شود |

مهم: handler **به ازای هر پیام** اجرا می‌شود، نه یک بار برای کل اتصال. بنابراین:

- `while True` در handler ننویس.
- `accept` را خودت صدا نزن.
- `try/except WebSocketDisconnect` در handler لازم نیست.
- DOM و `x.p(...)` فقط وقتی پیام رسیده ساخته می‌شود؛ در حالت بی‌کاری DOM ساخته نمی‌شود.

---

## ۴. context و `x.REQUEST`

### ۴.۱. ContextVarها

در `mediator/request_proxy/request_object.py`:

```python
set_websocket(websocket)
get_websocket()
reset_websocket(token)

set_websocket_message(message)
get_websocket_message()
reset_websocket_message(token)

get_connection()
```

رفتار:

- `get_websocket()` اگر خارج از handler وب‌سوکت صدا زده شود، `RuntimeError` می‌دهد.
- `get_websocket_message()` اگر پیام فعلی موجود نباشد، `RuntimeError` می‌دهد.
- `get_connection()` اول request HTTP را بررسی می‌کند، بعد websocket؛ اگر هیچ‌کدام نباشند `RuntimeError` می‌دهد.
- `WebSocket` و `Vsocket` باید فقط داخل handler وب‌سوکت ساخته شوند.

### ۴.۲. امضاهای `WebSocketRequestProxy`

شیء `websocket_request` به‌صورت `x.REQUEST` در دسترس است.

```python
_get_original_request() -> Starlette WebSocket
_scope -> dict
_pick(data, *keys)

await app()
await scope(*keys)
await method() -> "WEBSOCKET"
await url() -> URL
await headers(*keys)
await client()
await state(*keys)
set_state(**kwargs)
await args(*keys)
await path_params(*keys)
await cookies(*keys)
await payload(method=None, *keys)
await json(*keys)
await text(*keys)
await bytes(*keys)
```

### ۴.۳. رفتار `_pick`

```python
_pick(data, *keys)
```

- بدون `keys` ← خود `data`
- یک key ← `data.get(key)`
- چند key ← لیست مقادیر `[data.get(k) for k in keys]`

نکته: `_pick` روی `dict` کار می‌کند. اگر `payload` مقدار غیر dict برگرداند و key بدهی، خطای `AttributeError` رخ می‌دهد.

### ۴.۴. رفتار `payload`

```python
await x.REQUEST.payload(method=None, *keys)
```

#### حالت `method=None` (تشخیص خودکار)

- اگر پیام `text` داشته باشد:
  - تلاش می‌شود `json.loads(text)` اجرا شود.
  - اگر JSON معتبر باشد، dict/list/عدد/... برمی‌گردد.
  - اگر JSON نباشد، همان `text` خام برمی‌گردد.
- اگر پیام `bytes` داشته باشد: همان `bytes` برمی‌گردد.
- اگر نه text و نه bytes باشد: `None` برمی‌گردد.

#### حالت `method="JSON"`

- `text` ← `json.loads(text)`
- `bytes` ← `json.loads(bytes.decode())`
- بدون داده ← `None`
- JSON نامعتبر ← `json.JSONDecodeError`

#### حالت `method="TEXT"` یا `"STRING"`

- `text` ← همان متن
- `bytes` ← `bytes.decode()`
- بدون داده ← `None`
- بایت نامعتبر UTF-8 ← `UnicodeDecodeError`

#### حالت `method="BYTES"` یا `"BINARY"`

- `bytes` ← همان بایت‌ها
- `text` ← `text.encode()`
- بدون داده ← `None`

#### متد نامعتبر

```python
await x.REQUEST.payload("XML")
# ValueError: unsupported payload method: XML
```

#### aliasها

```python
await x.REQUEST.json(*keys)   # payload("JSON", *keys)
await x.REQUEST.text(*keys)   # payload("TEXT", *keys)
await x.REQUEST.bytes(*keys)  # payload("BYTES", *keys)
```

### ۴.۵. اطلاعات handshake

این متدها از scope وب‌سوکت می‌خوانند و در لحظهٔ اتصال (HTTP Upgrade) مقدار دارند:

- `cookies(*keys)` ← کوکی‌های handshake
- `headers(*keys)` ← هدرهای handshake
- `args(*keys)` ← query params
- `path_params(*keys)` ← پارامترهای مسیر مثل `/ws/{room}`
- `client()` ← آدرس کلاینت یا `None`
- `url()` ← URL اتصال
- `app()` ← اپ Starlette/NexelPy
- `scope(*keys)` ← scope خام
- `state(*keys)` / `set_state(**kwargs)` ← state اتصال

نکته: کوکی و هدرها در طول اتصال ثابت‌اند؛ تغییر کوکی در مرورگر وسط اتصال، در همان WebSocket دیده نمی‌شود.

---

## ۵. مدیر اتصال‌ها: `WebSocketConnections`

### ۵.۱. ساخت مدیر

```python
get_connection_manager(app) -> WebSocketConnections
```

رفتار:

- اگر `app.websocket_connections` از نوع `WebSocketConnections` باشد، همان برگردانده می‌شود.
- در غیر این صورت یک نمونه ساخته و روی `app.websocket_connections` ست می‌شود.
- اگر `setattr` روی app ممکن نباشد، یک مدیر موقت برگردانده می‌شود.
- مدیر per-app است و بین اپ‌های مختلف مشترک نیست.

### ۵.۲. متدها

```python
add(user_id, websocket) -> None
remove(user_id, websocket=None) -> None
remove_socket(websocket) -> None
get(user_id)
all() -> dict
await send_to(user_id, data) -> bool
await broadcast(data, exclude=None) -> int
```

### ۵.۳. رفتار `add`

- اتصال را با `user_id` ثبت می‌کند.
- اگر همان `user_id` قبلاً اتصال دیگری داشته باشد:
  - اتصال جدید جایگزین می‌شود.
  - نگاشت socket قبلی حذف می‌شود.
  - اتصال قبلی بسته نمی‌شود؛ فقط دیگر در مدیر نیست.
- اگر همان `websocket` قبلاً با `user_id` دیگری ثبت شده باشد:
  - نگاشت `user_id` قبلی حذف می‌شود.
  - یک socket در هر لحظه فقط به یک `user_id` نگاشت می‌شود.

### ۵.۴. رفتار `remove`

- اگر `user_id` وجود نداشته باشد: no-op.
- اگر `websocket` داده شود و با اتصال فعلی یکی نباشد: no-op.
- در غیر این صورت نگاشت user و socket حذف می‌شود.

### ۵.۵. رفتار `remove_socket`

- فقط اگر socket هنوز به همان `user_id` متصل باشد، آن را حذف می‌کند.
- اگر socket قبلاً جایگزین شده باشد، نگاشت جدید را خراب نمی‌کند.

### ۵.۶. رفتار `send_to`

```python
await manager.send_to(user_id, data) -> bool
```

- اگر کاربر پیدا نشود: `False`
- اگر پیدا شود: `await websocket.send_json(data)` و `True`
- اگر ارسال خطا بدهد: خطا propagate می‌شود (در `send_to` گرفته نمی‌شود).

### ۵.۷. رفتار `broadcast`

```python
await manager.broadcast(data, exclude=None) -> int
```

- `exclude` می‌تواند یک `user_id` یا `list`/`tuple`/`set` از `user_id`ها باشد.
- از snapshot اتصال‌ها استفاده می‌کند.
- کاربران exclude شده ارسال نمی‌شوند.
- اگر ارسال به یک socket خطا بدهد، آن socket نادیده گرفته می‌شود و بقیه ادامه پیدا می‌کنند.
- تعداد ارسال‌های موفق برگردانده می‌شود.

### ۵.۸. محدودیت مهم

این مدیر در حافظهٔ همان process است:

- برای تک‌پروسه و لوکال مناسب است.
- در چند worker یا چند سرور، اتصال‌ها بین processها مشترک نیستند.
- برای production چندپروسه باید Redis/مشابه استفاده شود.

---

## ۶. کلاس کلاسیک `WebSocket`

### ۶.۱. ساخت

```python
from nexelpy import WebSocket

x = WebSocket(__file__)
```

امضا:

```python
WebSocket(file=None)
```

`file` برای ساخت `PathBuilder` و حل مسیرهای نسبی استفاده می‌شود. معمولاً `__file__` بده.

در `__init__` این کارها انجام می‌شود:

- `self._ws = get_websocket()`
- `self.REQUEST = websocket_request`
- `self.Headers = HeaderBuilder()`
- `self._PathBuilder = PathBuilder(file_path=file, root=self._ws.app.root_Path)`
- `self._connections = get_connection_manager(self._ws.app)`
- `self.user_id = None`

اگر خارج از handler وب‌سوکت ساخته شود، `get_websocket()` خطای `RuntimeError` می‌دهد.

### ۶.۲. متدها

#### `USER`

```python
USER(user_id) -> WebSocket
```

- اتصال فعلی را با `user_id` در مدیر ثبت می‌کند.
- `self.user_id = user_id` را ست می‌کند.
- `self` را برمی‌گرداند.
- احراز هویت انجام نمی‌دهد؛ فقط نگاشت اتصال است.
- چون handler به ازای هر پیام اجرا می‌شود و هر بار `WebSocket` جدید ساخته می‌شود، `x.user_id` فقط در همان فراخوانی معتبر است. اگر در پیام‌های بعدی به آن نیاز داری، یا در هر پیام `USER(...)` را صدا بزن یا `user_id` را در payload/state نگه دار.

#### `connections`

```python
@property
connections -> WebSocketConnections
```

مدیر اتصال‌های همان app را برمی‌گرداند.

#### `url`

```python
url(url: str) -> str
```

مسیر نسبی را با `PathBuilder` به URL تبدیل می‌کند.

#### `send_json`

```python
await send_json(data) -> None
```

مستقیم `websocket.send_json(data)` را صدا می‌زند.

#### `send_text`

```python
await send_text(text) -> None
```

مستقیم `websocket.send_text(text)` را صدا می‌زند.

#### `send_bytes`

```python
await send_bytes(data) -> None
```

مستقیم `websocket.send_bytes(data)` را صدا می‌زند.

#### `send`

```python
await send(data) -> None
```

ارسال خودکار بر اساس نوع:

- `bytes` ← `send_bytes`
- `str` ← `send_text`
- بقیه ← `send_json`

#### `close`

```python
await close(code: int = 1000, reason: str = "") -> None
```

اتصال را می‌بندد. بعد از آن بهتر است handler `None` برگرداند. wrapper در تکرار بعدی با disconnect روبه‌رو می‌شود و cleanup می‌کند.

#### `receive_json`, `receive_text`, `receive_bytes`

```python
await receive_json(*keys)
await receive_text(*keys)
await receive_bytes(*keys)
```

این‌ها **پیام فعلی** را از context می‌خوانند و مستقیم منتظر پیام بعدی نمی‌مانند:

- `receive_json` ← `REQUEST.payload("JSON", *keys)`
- `receive_text` ← `REQUEST.payload("TEXT", *keys)`
- `receive_bytes` ← `REQUEST.payload("BYTES", *keys)`

#### `send_to`

```python
await send_to(user_id, data) -> bool
```

از طریق مدیر اتصال به یک کاربر پیام JSON می‌فرستد. اگر کاربر نباشد `False`.

#### `broadcast`

```python
await broadcast(data, exclude=None) -> int
```

به همهٔ اتصال‌های مدیر پیام JSON می‌فرستد و تعداد ارسال موفق را برمی‌گرداند.

#### `RESPONSE_json`

```python
RESPONSE_json(**data) -> dict
```

فقط `data` را برمی‌گرداند؛ خودش ارسال نمی‌کند. wrapper آن را با `send_json` می‌فرستد.

#### `RESPONSE_text`

```python
RESPONSE_text(text) -> str
```

رشته را برمی‌گرداند؛ wrapper آن را با `send_text` می‌فرستد.

#### `RESPONSE_bytes`

```python
RESPONSE_bytes(data) -> bytes
```

بایت‌ها را برمی‌گرداند؛ wrapper آن را با `send_bytes` می‌فرستد.

#### `RESPONSE`

```python
RESPONSE(data)
```

خود `data` را برمی‌گرداند. wrapper بر اساس نوع آن تصمیم می‌گیرد. اگر `None` باشد، چیزی ارسال نمی‌شود.

### ۶.۳. مثال کامل کلاسیک

```python
from nexelpy import Route, WebSocket

@Route("/ws/chat", methods="websocket")
async def chat():
    x = WebSocket(__file__)
    data = await x.receive_json()
    user = data["user"]
    x.USER(user)

    if data["type"] == "chat":
        await x.broadcast({
            "type": "chat",
            "from": user,
            "text": data["text"],
        })
        return None

    if data["type"] == "ping":
        return x.RESPONSE_text("pong")

    return x.RESPONSE_json(ok=True)
```

---

## ۷. کلاس مدرن `Vsocket`

### ۷.۱. ساخت

```python
from nexelpy import Vsocket

x = Vsocket(__file__)
```

امضا:

```python
Vsocket(file=None)
```

`Vsocket` از `WebSocket` و `Vapi` ارث می‌برد:

```python
class Vsocket(WebSocket, Vapi):
    ...
```

در `__init__`:

1. `Vapi.__init__(self, file=file)` اجرا می‌شود تا head/body و امکانات `View`/`Plugin` ساخته شوند.
2. `_init_socket_state(file=file)` اجرا می‌شود تا `REQUEST` وب‌سوکت، `Headers`، `PathBuilder`، مدیر اتصال و `user_id` ست شوند.

### ۷.۲. قابلیت‌های ارث‌بری‌شده

از `WebSocket`:

- `REQUEST`
- `USER`
- `connections`
- `send_json`, `send_text`, `send_bytes`, `send`
- `close`
- `receive_json`, `receive_text`, `receive_bytes`
- `send_to`, `broadcast`
- `url`
- `RESPONSE_json`, `RESPONSE_text`, `RESPONSE_bytes`

از `Vapi` / `PluginBuilder` / `ElementBuilder`:

- همهٔ متدهای تگ HTML مثل `x.p(...)`, `x.div(...)`, `x.h1(...)`, `x.span(...)`, `x.button(...)`, ...
- `x.importPlugin(...)`
- `x.scoping(...)`
- `x.Headers`
- `x._PathBuilder` و `x.url(...)`

### ۷.۳. `RESPONSE` در `Vsocket`

```python
RESPONSE(status_code=200, status_message="", **data) -> dict
```

رفتار:

1. `HeadTagAnalyzer(self.headTag).analyze()` روی head اجرا می‌شود.
2. خروجی JSON ساخته می‌شود:

```python
{
    **data,
    "QE_links_header": self.headTag.content,
    "view": self.bodyTag.content,
    "status_message": status_message,
}
```

نکات:

- `status_code` در امضا هست ولی در بدنهٔ JSON قرار نمی‌گیرد؛ برای سازگاری با امضای `Vapi.RESPONSE` نگه داشته شده است.
- اگر در `data` کلیدی مثل `view` یا `QE_links_header` یا `status_message` بدهی، مقادیر داخلی `Vsocket` آن‌ها را override می‌کنند.
- `view` فقط محتوای `bodyTag` است، نه کل سند HTML.
- `QE_links_header` محتوای `headTag` بعد از `HeadTagAnalyzer` است.
- خروجی یک `dict` است؛ wrapper آن را با `send_json` می‌فرستد.
- برخلاف `Vapi.RESPONSE` که `JSONResponse` HTTP می‌سازد، `Vsocket.RESPONSE` پاسخ HTTP نمی‌سازد.

### ۷.۴. مثال کامل `Vsocket`

```python
from nexelpy import Route, Vsocket

@Route("/ws/live", methods="websocket")
async def live():
    x = Vsocket(__file__)
    data = await x.REQUEST.payload("JSON")

    with x.div(Class="card"):
        x.h3(data["name"])
        x.p(f"قیمت: {data['price']:,}")
        x.span("زنده", Class="badge")

    return x.RESPONSE(product_id=data["id"])
```

خروجی ارسالی به کلاینت:

```json
{
  "product_id": 7,
  "QE_links_header": "...",
  "view": "<div class='card'><h3>...</h3><p>...</p><span class='badge'>زنده</span></div>",
  "status_message": ""
}
```

### ۷.۵. تفاوت `WebSocket` و `Vsocket`

| ویژگی | `WebSocket` | `Vsocket` |
|---|---|---|
| ساخت ویو HTML | ندارد | دارد (`x.p`, `x.div`, ...) |
| `RESPONSE(...)` | همان داده را برمی‌گرداند | envelope ویو + `QE_links_header` + دیتا |
| ارث‌بری | پایه | `WebSocket` + `Vapi` |
| کاربرد | API/چت/پیام خام | ارسال قطعهٔ HTML آماده به کلاینت |
| `x.RESPONSE_json` | دیکشنری خام | از `WebSocket` ارث می‌رسد؛ envelope نمی‌سازد |

---

## ۸. سناریوهای مختلف

### ۸.۱. اتصال عادی و چند پیام

1. کلاینت وصل می‌شود.
2. wrapper `accept` می‌کند.
3. برای هر پیام، یک بار handler اجرا می‌شود.
4. هر بار `WebSocket`/`Vsocket` جدید ساخته می‌شود.
5. اگر handler `dict` برگرداند، JSON ارسال می‌شود.
6. اگر `str` برگرداند، متن ارسال می‌شود.
7. اگر `bytes` برگرداند، بایت ارسال می‌شود.
8. اگر `None` برگرداند، چیزی ارسال نمی‌شود.

### ۸.۲. کاربر با `USER` ثبت می‌شود

```python
x.USER("ali")
```

- `connections.get("ali")` ← اتصال فعلی
- `connections.all()` ← دیکشنری `user_id -> websocket`
- در پایان اتصال، wrapper خودش `remove_socket` را صدا می‌زند.

### ۸.۳. دو کاربر با یک `user_id`

- اتصال دوم با `x.USER("ali")` جایگزین اتصال اول می‌شود.
- اتصال اول بسته نمی‌شود ولی دیگر در مدیر نیست.
- اگر اتصال اول بعداً قطع شود، `remove_socket` نگاشت جدید را حذف نمی‌کند.

### ۸.۴. ارسال به کاربر ناموجود

```python
sent = await x.send_to("unknown", {"text": "hi"})
# sent == False
```

### ۸.۵. ارسال Broadcast با exclude

```python
count = await x.broadcast({"type": "chat"}, exclude="ali")
count = await x.broadcast({"type": "chat"}, exclude=["ali", "sara"])
```

- `exclude` تکی یا لیست/تاپل/ست قبول می‌شود.
- خطای ارسال به یک socket باعث توقف broadcast نمی‌شود.

### ۸.۶. Ping و پاسخ متنی

```python
if data["type"] == "ping":
    await x.send_text("pong")
    return None
```

یا:

```python
if data["type"] == "ping":
    return x.RESPONSE_text("pong")
```

هر دو باعث ارسال متن `pong` می‌شوند؛ در حالت اول خودت مستقیم فرستادی و `None` برگرداندی، در حالت دوم wrapper ارسال را انجام می‌دهد.

### ۸.۷. ارسال بایت

```python
raw = await x.REQUEST.payload("BYTES")
return x.RESPONSE_bytes(b"echo:" + raw)
```

اگر کلاینت پیام متنی بفرستد و `payload("BYTES")` صدا زده شود، متن به بایت encode می‌شود.

### ۸.۸. دریافت JSON نامعتبر

اگر کلاینت متن غیر JSON بفرستد و handler `receive_json()` یا `payload("JSON")` صدا بزند:

- `json.JSONDecodeError` رخ می‌دهد.
- wrapper آن را به‌عنوان خطای handler می‌گیرد.
- در پروداکت لاگ می‌شود.
- تلاش می‌شود `{"error": "..."}` ارسال شود.
- اتصال بسته می‌شود.

اگر می‌خواهی متن خام هم پشتیبانی شود، از `payload()` بدون آرگومان استفاده کن.

### ۸.۹. handler خطا بدهد

```python
async def handler():
    raise ValueError("boom")
```

نتیجه:

- در پروداکت traceback در logger `nexelpy.websocket` ثبت می‌شود.
- در لوکال لاگ traceback انجام نمی‌شود.
- در هر دو حالت تلاش می‌شود `{"error": "boom"}` ارسال شود.
- حلقه تمام می‌شود و cleanup اجرا می‌شود.

### ۸.۱۰. handler `WebSocketDisconnect` بدهد

اگر handler خودش `WebSocketDisconnect` raise کند، wrapper بی‌صدا حلقه را تمام می‌کند و cleanup انجام می‌شود.

### ۸.۱۱. قطع اتصال کلاینت

- `receive()` یا `WebSocketDisconnect` می‌دهد یا پیام `websocket.disconnect` برمی‌گرداند.
- handler برای قطع اتصال اجرا نمی‌شود.
- `remove_socket` اجرا می‌شود.
- اگر بخواهی پیام «کاربر خارج شد» بفرستی، باید خودت در handler با یک پیام `leave` یا مدیریت جداگانه این کار را انجام دهی؛ wrapper به‌طور خودکار broadcast خروج انجام نمی‌دهد.

### ۸.۱۲. بستن از سمت سرور

```python
await x.close(1000, "bye")
return None
```

بعد از `close`، handler تمام می‌شود. wrapper در تکرار بعدی منتظر `receive` می‌ماند و disconnect را می‌بیند و خارج می‌شود.

### ۸.۱۳. `Vsocket` و ساخت DOM در هر پیام

- handler به ازای هر پیام اجرا می‌شود.
- در هر اجرا `Vsocket(__file__)` یک head/body تازه می‌سازد.
- `x.p(...)` و تگ‌ها فقط برای همان پیام ساخته می‌شوند.
- در حالت انتظار برای پیام بعدی، DOM ساخته نمی‌شود.

### ۸.۱۴. استفاده از `x.REQUEST` برای اطلاعات handshake

```python
session = await x.REQUEST.cookies("session")
room = await x.REQUEST.path_params("room")
token = await x.REQUEST.args("token")
ua = await x.REQUEST.headers("user-agent")
```

- این مقادیر از handshake خوانده می‌شوند.
- در طول اتصال تغییر کوکی/هدر مرورگر روی همان اتصال اثر ندارد؛ راه‌حل در بخش ۸.۱۷ آمده است.
- برای احراز هویت، `user_id` داخل JSON را بدون بررسی قبول نکن؛ از session/توکن معتبر استفاده کن.

### ۸.۱۵. `x.USER` و `x.user_id`

```python
x.USER("ali")
assert x.user_id == "ali"
```

اما در پیام بعدی، handler دوباره اجرا می‌شود و `WebSocket` جدید ساخته می‌شود؛ `x.user_id` در آن نمونهٔ جدید `None` است تا دوباره `USER(...)` صدا زده شود. نگاشت اصلی در `x.connections` باقی می‌ماند.

### ۸.۱۶. `x.Headers`

`x.Headers` یک `HeaderBuilder` مستقل است، ولی چون wrapper قبل از handler `accept` کرده، هدرهای HTTP پاسخ دیگر قابل ارسال نیستند. از `x.Headers` برای ساخت پاسخ HTTP استفاده نکن؛ برای handshake سفارشی باید در لایهٔ wrapper/میان‌افزار قبل از `accept` تصمیم گرفت.

### ۸.۱۷. تغییر کوکی یا سشن در میانهٔ اتصال

وب‌سوکت با یک درخواست HTTP Upgrade شروع می‌شود. کوکی‌ها، هدرها، query و path params در همان لحظهٔ handshake خوانده می‌شوند و در طول عمر اتصال ثابت می‌مانند. بنابراین اگر کاربر وسط اتصال:

- logout کند،
- با حساب دیگری login کند،
- نقش یا دسترسی‌اش عوض شود،
- یا session منقضی شود،

اتصال فعلی به‌خودی‌خود متوجه نمی‌شود و `x.REQUEST.cookies(...)` همان snapshot اولیه را برمی‌گرداند.

راه‌حل‌ها:

1. **بررسی session در هر پیام یا دوره‌ای:**
   در handshake فقط `session_id` را از کوکی بگیر و نگه دار. در هر پیام (یا هر چند ثانیه) session را از فروشگاه سمت سرور مثل Redis/دیتابیس بررسی کن. اگر session باطل شده بود، اتصال را ببند:

   ```python
   await x.close(code=4001, reason="session expired")
   return None
   ```

2. **ارسال نسخه/توکن در JSON:**
   کلاینت در هر پیام یک `session_version` یا توکن کوتاه‌مدت می‌فرستد. سرور آن را با وضعیت فعلی session مقایسه می‌کند. اگر mismatch بود، اتصال را می‌بندد و کلاینت دوباره وصل می‌شود. این روش جواب سؤال «مقداری در JSON بفرستیم و اتصال را ریست کنیم؟» است، ولی `user_id` خام را قبول نکن؛ توکن/نسخه باید قابل اعتبارسنجی باشد.

3. **بستن و اتصال مجدد از سمت کلاینت:**
   بعد از login/logout، کلاینت WebSocket فعلی را می‌بندد و یک WebSocket جدید باز می‌کند. handshake جدید کوکی جدید را می‌آورد و اتصال با هویت جدید ثبت می‌شود.

4. **انقضای توکن و heartbeat:**
   در handler پیام `ping` یا در یک زمان‌بند، `exp` توکن را بررسی کن و در صورت انقضا اتصال را با کد مناسب ببند.

الگوی پیشنهادی:

- در handshake: خواندن `session_id` از کوکی و بررسی اولیه
- در هر پیام حساس: بررسی session در Redis/DB یا اعتبارسنجی توکن
- در صورت تغییر/انقضا: `await x.close(4001, "session changed")` و `return None`
- در کلاینت: در `onclose` با کد `4001` اتصال را دوباره برقرار کن

نکته: اگر فقط `user_id` را در JSON بفرستی و به آن اعتماد کنی، امن نیست؛ چون کلاینت می‌تواند آن را عوض کند. مقدار JSON باید توکن/نسخهٔ قابل اعتبارسنجی باشد یا سرور session را از روی شناسهٔ session بررسی کند.

---

## ۹. محدودیت‌ها و نکات مهم

1. **per-message بودن handler:** هر پیام یک اجرای مستقل از handler است. state داخل `x` بین پیام‌ها حفظ نمی‌شود.
2. **بدون `while True`:** حلقه در wrapper است.
3. **بدون `accept` دستی:** wrapper خودش accept می‌کند.
4. **بدون `try/finally` برای disconnect:** wrapper مدیریت می‌کند.
5. **مدیر اتصال in-memory است:** برای چند worker کافی نیست.
6. **`USER` احراز هویت نیست:** فقط نگاشت `user_id` به اتصال است.
7. **`send_to` خطا را propagate می‌کند:** اگر socket بسته باشد ممکن است exception بدهد؛ `broadcast` خطاهای هر socket را نادیده می‌گیرد.
8. **`RESPONSE_*` خودش ارسال نمی‌کند:** مقدار برمی‌گرداند و wrapper ارسال می‌کند.
9. **`Vsocket.RESPONSE` پاسخ HTTP نیست:** dict برمی‌گرداند تا wrapper آن را JSON ارسال کند.
10. **`Vsocket.RESPONSE` مقدار `status_code` را در JSON قرار نمی‌دهد.**
11. **`x.REQUEST.payload` پیام فعلی را می‌خواند:** منتظر پیام بعدی نمی‌ماند.
12. **`x.receive_*` هم پیام فعلی را می‌خواند:** نه receive خام Starlette.
13. **`x.REQUEST` و `x.connections` و `x.USER` نیازمند context وب‌سوکت‌اند:** خارج از handler خطا می‌دهند.
14. **`WebSocket`/`Vsocket` را داخل handler بساز:** نه در سطح ماژول.

---

## ۱۱. خلاصهٔ سریع

```python
from nexelpy import Route, WebSocket, Vsocket

@Route("/ws/classic", methods="websocket")
async def classic():
    x = WebSocket(__file__)
    data = await x.receive_json()
    x.USER(data["user"])
    await x.broadcast({"type": "chat", "text": data["text"]})
    return x.RESPONSE_json(ok=True)

@Route("/ws/view", methods="websocket")
async def view_socket():
    x = Vsocket(__file__)
    data = await x.REQUEST.payload("JSON")
    x.p(f"سلام {data['user']}")
    return x.RESPONSE(ok=True)
```

قواعد طلایی:

- روت: `methods="websocket"`
- handler: `async def` بدون پارامتر
- دریافت: `x.receive_json()` / `x.REQUEST.payload(...)`
- ارسال: `x.send_*` یا `return x.RESPONSE_*`
- اتصال: `x.USER(...)` + `x.connections`
- خطا/قطع/cleanup: خود wrapper
- `Vsocket`: ویو HTML + `RESPONSE` به شکل JSON
