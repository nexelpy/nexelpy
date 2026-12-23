"""Build the QuickDesign learning site.

The site is plain static HTML. This script only exists so the shared chrome
(navbar / sidebar / pager) and the live-example CSS stay in one place. Run it
after editing content:

    python3 learning/build.py

It writes index.html and one .html file per page next to this script, plus
assets/quickdesign.css generated from the exact classes used in the demos.
"""

import html
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO.parent))

from quickdesign.converter import generate_css  # noqa: E402
from quickdesign.maps.colors import COLORS, HUES  # noqa: E402
from quickdesign.maps.utilities import UTILITIES  # noqa: E402
from quickdesign.theme import (  # noqa: E402
    DEFAULT_DARK,
    DEFAULT_LIGHT,
    resolve_color,
)


# --------------------------------------------------------------------------
# Small HTML helpers
# --------------------------------------------------------------------------
def c(text):
    return f"<code>{text}</code>"


def h2(anchor, text):
    return f'<h2 id="{anchor}">{text}<a class="doc-anchor" href="#{anchor}">¶</a></h2>'


def h3(anchor, text):
    return f'<h3 id="{anchor}">{text}<a class="doc-anchor" href="#{anchor}">¶</a></h3>'


def callout(kind, body):
    return f'<div class="doc-callout doc-callout--{kind}">{body}</div>'


def table(headers, rows):
    head = "".join(f"<th>{h}</th>" for h in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>"
        for row in rows
    )
    return (
        '<div class="doc-table-wrap"><table class="doc-table">'
        f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"
    )


def ex(code, demo, lang="HTML", plain=False):
    preview_class = "doc-example-preview" + (" is-plain" if plain else "")
    return f"""
<div class="doc-example">
  <div class="{preview_class}">{demo}</div>
  <div class="doc-code">
    <div class="doc-code-head">
      <span class="doc-code-lang">{lang}</span>
      <button class="doc-copy" data-copy type="button">کپی</button>
    </div>
    <pre><code>{html.escape(code)}</code></pre>
  </div>
</div>"""


def cards(items):
    inner = "".join(
        f'<a class="doc-card" href="{slug}.html">'
        f'<span class="doc-card-icon">{icon}</span>'
        f"<h3>{title}</h3><p>{desc}</p></a>"
        for slug, icon, title, desc in items
    )
    return f'<div class="doc-cards">{inner}</div>'


def color_ramps():
    out = []
    for name in HUES:
        stops = ", ".join(
            f"{COLORS[f'{name}-{i}']} {round((i - 1) / 19 * 100, 1)}%"
            for i in range(1, 21)
        )
        out.append(
            '<div class="doc-ramp">'
            f'<div class="doc-ramp-head"><span class="doc-ramp-name">{name}</span>'
            f"<span>{name}-1 (روشن) تا {name}-20 (تیره)</span></div>"
            f'<div class="doc-ramp-bar" style="background:linear-gradient(to right,{stops})"></div>'
            "</div>"
        )
    return "".join(out)


def base_swatches():
    out = []
    for name in HUES:
        out.append(
            '<div class="doc-swatch">'
            f'<div class="chip" style="background:{COLORS[name]}"></div>'
            f'<div class="label">{name}</div></div>'
        )
    return f'<div class="doc-swatches">{"".join(out)}</div>'


# --------------------------------------------------------------------------
# Navigation
# --------------------------------------------------------------------------
NAV = [
    ("شروع", [
        ("index", "خانه"),
        ("getting-started", "شروع سریع"),
    ]),
    ("مبانی", [
        ("syntax", "ساختار کلاس"),
        ("reference", "مرجع سینتکس"),
        ("preflight", "پیش‌فرض‌ها و ریست"),
        ("macros", "متغیرها و ماکروها"),
        ("colors", "رنگ‌ها"),
        ("sizing", "اندازه‌ها"),
        ("spacing", "فاصله‌ها"),
        ("text", "متن و تایپوگرافی"),
        ("lists", "لیست‌ها"),
        ("inheritance", "ارث‌بری"),
    ]),
    ("ظاهر", [
        ("borders", "حاشیه و خط دور"),
        ("shadows", "سایه"),
        ("dividers", "جداکننده و رینگ"),
        ("tables", "جدول‌ها"),
        ("gradient", "گرادیانت"),
        ("bg-image", "تصویر پس‌زمینه"),
        ("filters", "فیلترها"),
        ("transforms", "تبدیل‌ها"),
        ("interaction", "تعامل و شفافیت"),
        ("containers", "کانتینر"),
    ]),
    ("چیدمان", [
        ("layout", "جای‌گذاری و لایه‌ها"),
        ("flex", "فلکس"),
        ("flex-properties", "ویژگی‌های فلکس"),
        ("grid", "گرید"),
        ("display", "نمایش"),
    ]),
    ("کامپوننت‌ها", [
        ("buttons", "دکمه‌ها"),
        ("forms", "فرم‌ها"),
    ]),
    ("پیشرفته", [
        ("theme", "تم روشن/تاریک"),
        ("variants", "واریانت‌ها"),
    ]),
    ("بیشتر", [
        ("examples", "مثال‌های کامل"),
    ]),
]

ORDER = [(slug, title) for _group, links in NAV for slug, title in links]


# --------------------------------------------------------------------------
# Page: home
# --------------------------------------------------------------------------
def page_index():
    hero = """
<section class="doc-hero">
  <span class="doc-version">v1.0</span>
  <h1>آموزش QuickDesign</h1>
  <p class="lead">QuickDesign یک سیستم کلاس‌نویسی کاربردی برای NexelPy است؛ شبیه به Bootstrap،
  اما با سینتکس مخصوص خودش. در این آموزش قدم‌به‌قدم یاد می‌گیرید چطور بدون نوشتن حتی یک خط CSS،
  ظاهر و چیدمان صفحه را بسازید.</p>
  <div class="doc-btn-row">
    <a class="doc-btn doc-btn--primary" href="getting-started.html">شروع سریع</a>
    <a class="doc-btn doc-btn--outline" href="syntax.html">ساختار کلاس‌ها</a>
  </div>
</section>
"""
    body = f"""
{hero}
{h2("what", "QuickDesign چیست؟")}
<p>در Bootstrap با اضافه‌کردن کلاس‌هایی مثل <code>d-flex</code> یا <code>text-center</code>
به تگ‌های HTML، ظاهر صفحه را می‌سازید. QuickDesign هم دقیقاً همین ایده را دارد،
اما کلاس‌ها به‌جای یک نام ثابت، از الگوی <code>ویژگی=مقدار</code> ساخته می‌شوند.
مثلاً <code>bg=teal-4</code> یعنی «پس‌زمینه با رنگ teal-4».</p>
{callout("info", "<strong>مهم:</strong> در QuickDesign کلاس‌ها داخل پراپرتی <code>Class</code> (با C بزرگ) در کد Python نوشته می‌شوند؛ چون QuickDesign برای NexelPy ساخته شده است.")}
{h2("why", "چرا این آموزش شبیه Bootstrap است؟")}
<p>چون Bootstrap برای مبتدی‌ها ساده و قابل‌فهم است: هر دسته از ویژگی‌ها یک صفحه دارد،
هر ویژگی با یک مثال سینتکس و یک نتیجه‌ی زنده توضیح داده می‌شود و در انتها با چند مثال کامل
همه‌چیز کنار هم قرار می‌گیرد. ما همین ساختار را برای QuickDesign تکرار کرده‌ایم.</p>
{cards([
    ("syntax", "⌨", "ساختار کلاس", "یاد بگیرید یک کلاس از چه بخش‌هایی ساخته می‌شود."),
    ("colors", "🎨", "رنگ‌ها", "پالت رنگ و کلاس‌های رنگ را بشناسید."),
    ("text", "✍", "متن", "اندازه، وزن، تراز و تزئین متن."),
    ("lists", "📋", "لیست‌ها", "نوع، موقعیت و تصویر نشانگر."),
    ("inheritance", "🧬", "ارث‌بری", "کنترل ارث‌رسیدن ویژگی‌ها از والد."),
    ("gradient", "🌈", "گرادیانت", "پس‌زمینه، متن و حاشیه‌ی رنگی."),
    ("dividers", "➖", "جداکننده و رینگ", "خط بین آیتم‌ها و حلقه‌ی رنگی."),
    ("tables", "📊", "جدول‌ها", "چیدمان و ظاهر جدول‌ها."),
    ("bg-image", "🖼", "تصویر پس‌زمینه", "آدرس، اندازه، موقعیت و تکرار تصویر."),
    ("filters", "🔮", "فیلترها", "تار کردن، سیاه‌وسفید و فیلتر پس‌زمینه."),
    ("transforms", "🔄", "تبدیل‌ها", "چرخش، بزرگ‌نمایی و جابه‌جایی."),
    ("layout", "🧭", "جای‌گذاری", "موقعیت، لایه، سرریز و برش."),
    ("flex", "🧱", "فلکس", "ردیف‌ها، ستون‌ها و شبکه‌ی ۱۲ ستونی."),
    ("grid", "▦", "گرید", "چیدمان دو‌بعدی با ستون و ردیف."),
    ("buttons", "🔘", "دکمه‌ها", "دکمه‌های آماده با اندازه و رنگ مختلف."),
    ("forms", "📝", "فرم‌ها", "ورودی‌های هماهنگ با دکمه‌ها."),
    ("examples", "🧩", "مثال‌های کامل", "کارت، نوار بالا و چیدمان واقعی."),
])}
{h2("quick", "یک نگاه سریع")}
<p>یک کادر ساده با پس‌زمینه، فاصله‌ی داخلی، گوشه‌ی گرد و متن تیره:</p>
{ex(
    '<div class="bg=teal-4 p=16px br=8px t=slate-20">سلام QuickDesign!</div>',
    '<div class="bg=teal-4 p=16px br=8px t=slate-20">سلام QuickDesign!</div>',
)}
<p>همان کلاس‌ها را می‌شود روی هر عنصری گذاشت: <code>div</code>، <code>p</code>،
<code>button</code> و... . فقط کافی است رشته‌ی کلاس‌ها را در <code>Class="..."</code> بنویسید.</p>
{callout("tip", "<strong>قانون طلایی:</strong> هر کلاس فقط یک ویژگی را تنظیم می‌کند. برای ساختن یک ظاهر، چند کلاس را با فاصله کنار هم می‌گذارید — درست مثل Bootstrap.")}
{h2("start", "از کجا شروع کنم؟")}
<ol>
  <li>صفحه‌ی <a href="getting-started.html">شروع سریع</a> را بخوانید تا نصب و راه‌اندازی را ببینید.</li>
  <li><a href="syntax.html">ساختار کلاس</a> را یاد بگیرید؛ بقیه‌ی آموزش بر همین پایه است.</li>
  <li>به‌ترتیب دسته‌ها را بخوانید و مثال‌ها را در مرورگر ببینید.</li>
  <li>در پایان سراغ <a href="examples.html">مثال‌های کامل</a> بروید و آن‌ها را ترکیب کنید.</li>
</ol>
"""
    return {
        "slug": "index",
        "title": "خانه",
        "heading": None,
        "lead": None,
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: getting started
# --------------------------------------------------------------------------
def page_getting_started():
    body = f"""
{h2("need", "چه چیزی لازم دارید؟")}
<p>QuickDesign یک افزونه برای <strong>NexelPy</strong> است؛ یعنی صفحه‌ها را با Python
و ویوهای NexelPy می‌سازید. برای شروع به Python و یک پروژه‌ی NexelPy نیاز دارید.
اگر با HTML و CSS آشنایی سطحی داشته باشید کافی است.</p>
{h2("tree", "ساختار پروژه")}
<p>یک ساختار ساده و معمول به این شکل است:</p>
{ex(
    "myproject/\n"
    "├── .nexelpy\n"
    "├── main.py\n"
    "└── static/\n"
    "    └── css/\n"
    "        └── quickdesign.css",
    "<p style='margin:0;color:#495057'>فایل <code>.nexelpy</code> فقط یک نشانگر خالی است که ریشه‌ی پروژه را به QuickDesign معرفی می‌کند.</p>",
    lang="TREE",
    plain=True,
)}
{h2("first", "اولین صفحه")}
<p>در فایل <code>main.py</code>، ابتدا فایل CSS ساخته‌شده را به صفحه وصل می‌کنید و بعد
با کلاس‌ها ظاهر را می‌سازید:</p>
{ex(
    "from nexelpy import Nexelpy, View\n"
    "app = Nexelpy(__file__)\n\n"
    "@app.route('/')\n"
    "async def home():\n"
    "    x = View(__file__)\n"
    "    x.link(parent=x.headTag, rel='stylesheet',\n"
    "           href='static/css/quickdesign.css')\n\n"
    "    with x.div(Class='container=lg p=20px'):\n"
    "        x.h1('سلام دنیا', Class='t=navy t-size=32px')\n"
    "        x.p('اولین صفحه‌ی من.', Class='t=slate-14')\n"
    "    return x.RESPONSE()\n\n"
    "app.run()",
    "<p style='margin:0;color:#495057'>این کد یک تیتر آبی‌تیره و یک متن خاکستری داخل یک کانتینر می‌سازد.</p>",
    lang="PYTHON",
    plain=True,
)}
{callout("warn", "همیشه <code>Class</code> را با حرف <strong>C</strong> بزرگ بنویسید. اگر <code>class</code> بنویسید، QuickDesign آن را نمی‌بیند.")}
{h2("how", "CSS چطور ساخته می‌شود؟")}
<p>QuickDesign پروژه را اسکن می‌کند، همه‌ی رشته‌های <code>Class="..."</code> را جمع می‌کند،
تکراری‌ها را حذف می‌کند و فقط برای کلاس‌هایی که واقعاً استفاده کرده‌اید CSS می‌نویسد.
این کار با یک هوک <code>@Run("before")</code> قبل از اجرای برنامه انجام می‌شود.</p>
{ex(
    "from QuickDesign import build_css\n\n"
    "# خروجی پیش‌فرض: static/css/quickdesign.css\n"
    "build_css()\n\n"
    "# مسیر یا ریشه‌ی دلخواه:\n"
    "build_css(output_path='static/css/site.css', root='.')",
    "<p style='margin:0;color:#495057'>در بیشتر پروژه‌ها لازم نیست این را دستی صدا بزنید؛ هوک خودکار اجرا می‌شود.</p>",
    lang="PYTHON",
    plain=True,
)}
{h2("limits", "نکته‌ی مهم درباره‌ی اسکن")}
<p>فقط رشته‌های <strong>ثابت</strong> داخل <code>Class="..."</code> خوانده می‌شوند.
اگر کلاس را با f-string یا متغیر بسازید، QuickDesign آن را پیدا نمی‌کند و CSS آن نوشته نمی‌شود.</p>
{ex(
    "# ✅ پیدا می‌شود\n"
    "x.div(Class='bg=teal-4 p=16px')\n\n"
    "# ❌ پیدا نمی‌شود (مقدار متغیر است)\n"
    "color = 'teal-4'\n"
    "x.div(Class=f'bg={color} p=16px')",
    "<p style='margin:0;color:#495057'>اگر نیاز به مقدار پویا دارید، کلاس‌های ممکن را به‌صورت ثابت بنویسید.</p>",
    lang="PYTHON",
    plain=True,
)}
{callout("tip", "<strong>خروجی تمیز:</strong> چون فقط کلاس‌های استفاده‌شده نوشته می‌شوند، فایل CSS نهایی سبک می‌ماند و کلاس بی‌استفاده ندارد.")}
"""
    return {
        "slug": "getting-started",
        "title": "شروع سریع",
        "heading": "شروع سریع",
        "lead": "در چند دقیقه QuickDesign را راه بیندازید و اولین صفحه‌تان را بسازید.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: defaults / preflight
# --------------------------------------------------------------------------
def page_preflight():
    body = f"""
<p>QuickDesign پیش از هر کلاسی یک «ریست» کوچک می‌نویسد تا رفتار مرورگرها
یکدست شود و کلاس‌های شما قابل پیش‌بینی بمانند. این ریست به‌طور پیش‌فرض روشن
است و با <code>preflight=False</code> خاموش می‌شود.</p>

{h2("what", "ریست چه کار می‌کند؟")}
{table(
    ["قاعده", "اثر"],
    [
        [c("box-sizing:border-box"), "عرض و ارتفاع شامل padding و border می‌شوند."],
        [c("margin:0; padding:0"), "حاشیه و فاصله‌ی پیش‌فرض همه‌ی عناصر صفر می‌شود."],
        [c("a { color:inherit; text-decoration:none }"), "لینک‌ها رنگ متن را می‌گیرند و زیرخط ندارند."],
        [c("ul, ol { list-style:none }"), "نشانگر لیست حذف می‌شود."],
        [c("img, svg, video, canvas"), "بلوکی و واکنش‌گرا می‌شوند."],
        [c("button, input, select, textarea"), "فونت و رنگ را از والد می‌گیرند."],
        [c("table"), "حاشیه‌ها جمع و فاصله‌ی سلول صفر می‌شود."],
        [c("[hidden]"), "همیشه پنهان می‌شود."],
    ],
)}

{h2("type", "مقیاس تایپوگرافی پیش‌فرض")}
<p>چون ریست حاشیه‌ها را صفر می‌کند، اندازه و وزن سرتیترها هم به‌صورت استاندارد
تعریف شده‌اند تا از <code>h1</code> تا <code>p</code> هم‌اندازه نشوند:</p>
{table(
    ["عنصر", "اندازه", "وزن"],
    [
        [c("h1"), "2rem", "700"],
        [c("h2"), "1.5rem", "700"],
        [c("h3"), "1.25rem", "700"],
        [c("h4"), "1.125rem", "700"],
        [c("h5"), "1rem", "700"],
        [c("h6"), "0.875rem", "700"],
        [c("p"), "ارثی", "خط با <code>line-height:1.6</code>"],
        [c("small") + " / " + c("strong"), "0.875em / ارثی", "— / 700"],
    ],
)}
{ex(
    "x.h1('عنوان اصلی')\n"
    "x.h2('زیرعنوان')\n"
    "x.p('متن بدنه با ارتفاع خط خوانا.')",
    "<h1 style='margin:0'>عنوان اصلی</h1>"
    "<h2 style='margin:0'>زیرعنوان</h2>"
    "<p style='margin:0'>متن بدنه با ارتفاع خط خوانا.</p>",
    lang="PYTHON",
    plain=True,
)}

{h2("disable", "خاموش‌کردن ریست")}
<p>اگر خودتان یک ریست کامل دارید، آن را خاموش کنید:</p>
{ex(
    "Quickdesign(__file__, preflight=False)",
    "<p style='margin:0;color:#495057'>دیگر هیچ قاعده‌ی ریستی نوشته نمی‌شود؛ فقط کلاس‌های استفاده‌شده.</p>",
    lang="PYTHON",
    plain=True,
)}
{callout("info", "تم پیش‌فرض همیشه روشن است. برای تاریک‌کردن، <code>data-theme=\"dark\"</code> را روی <code>&lt;html&gt;</code> بگذارید؛ صفحه‌ی <a href='theme.html'>تم</a> را ببینید.")}
"""
    return {
        "slug": "preflight",
        "title": "پیش‌فرض‌ها و ریست",
        "heading": "پیش‌فرض‌ها و ریست",
        "lead": "ریست پایه، مقیاس تایپوگرافی استاندارد و نحوه‌ی خاموش‌کردن آن.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: variables & macros
# --------------------------------------------------------------------------
def page_macros():
    body = f"""
<p>متغیرها و ماکروها به شما اجازه می‌دهند مقادیر و بسته‌های کلاس را یک‌بار
تعریف و همه‌جا استفاده کنید. هر دو در هر فایل پروژه با نام‌های ویژه
<code>__QDvar__</code> و <code>__QDmacro__</code> تعریف می‌شوند و خودکار
کشف می‌شوند.</p>

{h2("vars", "متغیرها با @name")}
<p>متغیر در زمان ساخت داخل <em>مقدار</em> کلاس جایگزین می‌شود (نه به‌صورت
متغیر CSS). نام کلاس در HTML دست‌نخورده می‌ماند:</p>
{ex(
    "__QDvar__ = {'@color1': '#fff', '@size1': '27px'}\n\n"
    "x.h1('سلام', Class='t=@color1')\n"
    "x.div(Class='p=@size1')",
    "<h1 style='margin:0;color:#fff;background:#263447;padding:8px;border-radius:8px'>سلام</h1>",
    lang="PYTHON",
    plain=True,
)}
<p>متغیرها می‌توانند به متغیر دیگر ارجاع دهند. متغیر تعریف‌نشده باعث می‌شود آن
کلاس نادیده گرفته شود تا <code>@name</code> خام به CSS نشت نکند.</p>

{h2("macros", "ماکروها با @@name")}
<p>ماکرو یک بسته‌ی نام‌دار از چند کلاس است که به یک کلاس CSS تبدیل می‌شود.
می‌تواند متغیر و حتی ماکروی دیگر را صدا بزند:</p>
{ex(
    "__QDmacro__ = {\n"
    "    '@@btn': 'bg=red-4 t=red-20 hover:bg=red-6 p=12px br=8px',\n"
    "}\n\n"
    "x.button('برو', Class='@@btn')\n"
    "x.div(Class='p=2 @@btn m=1')   # کلاس‌های اضافه کنار ماکرو آزادند",
    "<button style='background:#f79898;color:#7a1f1f;padding:12px;border-radius:8px;border:0'>برو</button>",
    lang="PYTHON",
    plain=True,
)}
<p>خروجی <code>@@btn</code> یک قاعده‌ی <code>.@@btn{{...}}</code> است (و برای
واریانت‌ها مثل <code>.@@btn:hover{{...}}</code>). همه‌چیز داخل ماکرو در لایه‌ی
پایه نوشته می‌شود، پس کلاس‌های عادی مثل <code>p=2</code> روی آن را بازنویسی
می‌کنند.</p>

{h2("dark", "تم تاریک با __QEdark__")}
<p>مقادیر تم تاریک را می‌توانید در هر فایل بازنویسی کنید؛ کلیدها با یا بدون
پیشوند <code>--qd-</code> پذیرفته می‌شوند:</p>
{ex(
    "__QEdark__ = {\n"
    "    'surface': 'slate-18',\n"
    "    'primary': 'violet-10',\n"
    "}",
    "<p style='margin:0;color:#495057'>فقط وقتی <code>data-theme=\"dark\"</code> فعال باشد اعمال می‌شود.</p>",
    lang="PYTHON",
    plain=True,
)}

{h2("ctor", "پارامترهای سازنده")}
<p>همه‌چیز را می‌شود مستقیم به سازنده هم داد؛ آرگومان‌های صریح بر مقادیر
کشف‌شده اولویت دارند:</p>
{table(
    ["پارامتر", "کار"],
    [
        [c("file"), "فایل ورودی؛ معمولاً <code>__file__</code>."],
        [c("export_path"), "مسیر خروجی CSS (پیش‌فرض: کنار فایل)."],
        [c("macros"), "دیکشنری یا لیست دیکشنری ماکروها."],
        [c("variables"), "دیکشنری یا لیست دیکشنری متغیرها."],
        [c("dark"), "بازنویسی مقادیر تم تاریک."],
        [c("ignore_dirs"), "پوشه‌هایی که هنگام اسکن نادیده گرفته می‌شوند."],
        [c("preflight"), "نوشتن ریست پایه (پیش‌فرض <code>True</code>)."],
    ],
)}
{ex(
    "Quickdesign(\n"
    "    __file__,\n"
    "    macros={'@@card': 'bg=surface border=line br=12px p=16px'},\n"
    "    variables={'@gap': '16px'},\n"
    "    dark={'surface': 'slate-18'},\n"
    "    preflight=True,\n"
    ")",
    "<p style='margin:0;color:#495057'>همین دیکشنری‌ها را می‌توان به‌جای سازنده در فایل پروژه هم گذاشت.</p>",
    lang="PYTHON",
    plain=True,
)}
{callout("tip", "برای مرور سریع همه‌ی شکل‌های نوشتن، صفحه‌ی <a href='reference.html'>مرجع سینتکس</a> را ببینید.")}
"""
    return {
        "slug": "macros",
        "title": "متغیرها و ماکروها",
        "heading": "متغیرها و ماکروها",
        "lead": "تعریف متغیر، ساخت ماکرو، بازنویسی تم تاریک و پارامترهای سازنده.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: syntax
# --------------------------------------------------------------------------
def page_syntax():
    body = f"""
{h2("shape", "شکل کلی یک کلاس")}
<p>هر کلاس QuickDesign دقیقاً یک الگو دارد:</p>
{ex(
    "utility=value\n"
    "[variant:]utility=value",
    "<p style='margin:0;color:#495057'><code>utility</code> نام ویژگی است و <code>value</code> مقدار آن. واریانت اختیاری است و قبل از ویژگی می‌آید.</p>",
    lang="SYNTAX",
    plain=True,
)}
<p>مثلاً:</p>
{ex(
    '<div class="bg=blue-6 t=#fff p=16px">متن سفید روی آبی</div>',
    '<div class="bg=blue-6 t=#fff p=16px">متن سفید روی آبی</div>',
)}
{callout("warn", "در QuickDesign «کلاس ساده» وجود ندارد. یعنی نمی‌توانید فقط بنویسید <code>flex</code> یا <code>center</code>؛ همیشه باید شکل <code>ویژگی=مقدار</code> باشد.")}
{h2("multiple", "چند کلاس در یک Class")}
<p>کلاس‌ها را با <strong>فاصله</strong> از هم جدا کنید. هر کلاس مستقل است:</p>
{ex(
    '<div class="bg=orange-3 border=2px border=orange-14 br=10px p=14px">چند ویژگی با هم</div>',
    '<div class="bg=orange-3 border=2px border=orange-14 br=10px p=14px">چند ویژگی با هم</div>',
)}
{h2("pipe", "مقدارهای چندبخشی با |")}
<p>مقدار یک کلاس نمی‌تواند فاصله‌ی واقعی داشته باشد، چون فاصله یعنی «کلاس بعدی».
وقتی یک ویژگی چند بخش دارد (مثل حاشیه یا سایه)، بخش‌ها را با <strong>خط عمودی</strong>
<code>|</code> جدا کنید:</p>
{ex(
    '<div class="border=2px|dashed|blue-8 p=14px">حاشیه‌ی خط‌چین آبی</div>',
    '<div class="border=2px|dashed|blue-8 p=14px">حاشیه‌ی خط‌چین آبی</div>',
)}
{h2("values", "دو نوع مقدار: رنگ و اندازه")}
<p>QuickDesign دو مدل مقدار دارد و باید تفاوتشان را بدانید:</p>
{table(
    ["نوع", "چه چیزی می‌نویسید", "مثال"],
    [
        ["رنگ", "نام رنگ از پالت، یا هر رنگ CSS", c("bg=teal-4") + " یا " + c("bg=#fff") + " یا " + c("bg=rgb(20,20,20)")],
        ["اندازه", "مقدار خام همراه با واحد", c("w=240px") + " یا " + c("p=1.5rem") + " یا " + c("h=50%")],
    ],
)}
<p>برای رنگ‌ها یک پالت آماده داریم (در صفحه‌ی <a href="colors.html">رنگ‌ها</a>).
برای اندازه‌ها هیچ مقیاس ثابتی نداریم؛ خودتان واحد را می‌نویسید.</p>
{callout("info", "اگر واحد را فراموش کنید (مثلاً <code>w=240</code>)، مرورگر ممکن است آن را نادیده بگیرد. همیشه <code>px</code>، <code>rem</code>، <code>%</code>، <code>vh</code> و... را بنویسید.")}
{h2("order", "ترتیب مهم است")}
<p>اگر دو کلاس یک ویژگی را تنظیم کنند، کلاسی که <strong>دیرتر</strong> نوشته شده برنده است.
دقیقاً مثل CSS معمولی. این اجازه می‌دهد یک مقدار ساده را بعداً بازنویسی کنید:</p>
{ex(
    '<div class="border=slate-20 border=1px|dotted|teal-6 p=14px">حاشیه‌ی نهایی: ۱ پیکسل نقطه‌چین فیروزه‌ای</div>',
    '<div class="border=slate-20 border=1px|dotted|teal-6 p=14px">حاشیه‌ی نهایی: ۱ پیکسل نقطه‌چین فیروزه‌ای</div>',
)}
{h2("modifiers", "تغییردهنده‌ها (منفی، important، calc)")}
<p>سه تغییردهنده را می‌توانید با هر ویژگی ترکیب کنید.</p>
<h3>مقدار منفی</h3>
<p>یک <code>-</code> قبل از نام ویژگی یا قبل از مقدار بگذارید؛ هر دو یک معنی دارند.
فقط ویژگی‌هایی که منفی برایشان معنی دارد (margin، inset، translate، rotate،
skew، scale، z، order، space-x/space-y و tracking) قبول می‌شوند:</p>
{ex(
    '<div class="bg=blue-3 ml=20px -mt=10px p=10px br=6px">ml=20px و -mt=10px</div>\n'
    '<div class="bg=teal-3 m=-8px p=10px br=6px">m=-8px</div>',
    '<div class="bg=blue-3 ml=20px -mt=10px p=10px br=6px">ml=20px و -mt=10px</div>'
    '<div class="bg=teal-3 m=-8px p=10px br=6px">m=-8px</div>',
)}
<h3>important</h3>
<p>اگر بخواهید یک مقدار بر همه‌چیز غلبه کند، <code>!</code> را قبل از مقدار یا
بعد از نام ویژگی بگذارید:</p>
{ex(
    '<div class="bg=blue-2 bg=!red-6 p=10px br=6px">bg=!red-6 برنده می‌شود</div>\n'
    '<div class="bg=blue-2 bg!=green-6 p=10px br=6px mt=8px">bg!=green-6</div>',
    '<div class="bg=blue-2 bg=!red-6 p=10px br=6px">bg=!red-6 برنده می‌شود</div>'
    '<div class="bg=blue-2 bg!=green-6 p=10px br=6px mt=8px">bg!=green-6</div>',
)}
<h3>calc، min، max و clamp</h3>
<p>داخل این توابع نمی‌توانید فاصله‌ی واقعی بگذارید؛ به‌جای فاصله از <code>_</code>
استفاده کنید و QuickDesign آن را به فاصله تبدیل می‌کند:</p>
{ex(
    '<div class="w=calc(100%_-_2rem) bg=violet-3 p=10px br=6px">w=calc(100% - 2rem)</div>\n'
    '<div class="w=clamp(120px,_40%,_260px) bg=violet-5 p=10px br=6px mt=8px">clamp(120px, 40%, 260px)</div>',
    '<div class="w=calc(100%_-_2rem) bg=violet-3 p=10px br=6px">w=calc(100% - 2rem)</div>'
    '<div class="w=clamp(120px,_40%,_260px) bg=violet-5 p=10px br=6px mt=8px">clamp(120px, 40%, 260px)</div>',
)}
{callout("tip", "اعداد فارسی و عربی هم در مقدارها خودکار به انگلیسی تبدیل می‌شوند؛ مثلاً <code>p=۱۲px</code> مثل <code>p=12px</code> است.")}
{h2("summary", "خلاصه")}
<ul>
  <li>هر کلاس: <code>ویژگی=مقدار</code>، و اختیاری <code>واریانت:</code> در ابتدا.</li>
  <li>کلاس‌ها با فاصله جدا می‌شوند.</li>
  <li>بخش‌های یک مقدار با <code>|</code> جدا می‌شوند.</li>
  <li>رنگ = نام پالت یا رنگ CSS؛ اندازه = عدد + واحد.</li>
  <li>کلاس بعدی، کلاس قبلی را بازنویسی می‌کند.</li>
  <li>منفی با <code>-</code>، مهم با <code>!</code>، و فاصله داخل توابع با <code>_</code>.</li>
</ul>
"""
    return {
        "slug": "syntax",
        "title": "ساختار کلاس",
        "heading": "ساختار کلاس",
        "lead": "قلب QuickDesign همین یک الگو است: ویژگی=مقدار. آن را خوب یاد بگیرید.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: colors
# --------------------------------------------------------------------------
def page_colors():
    body = f"""
{h2("palette", "پالت رنگ")}
<p>QuickDesign پانزده رنگ دارد. هر رنگ یک طیف بیست‌پله‌ای از روشن به تیره است:
پله‌ی <code>1</code> روشن‌ترین و پله‌ی <code>20</code> تیره‌ترین است.
اگر فقط نام رنگ را بنویسید (بدون شماره)، رنگ میانی و پررنگ را می‌گیرید.</p>
{color_ramps()}
{h2("base", "رنگ‌های پایه")}
<p>این‌ها همان رنگ‌های بدون شماره هستند:</p>
{base_swatches()}
{h2("names", "نام رنگ‌ها")}
<p>نام‌ها را در کلاس‌ها به همین شکل انگلیسی می‌نویسید:</p>
{table(
    ["نام", "نام", "نام"],
    [
        [c("red"), c("orange"), c("brown")],
        [c("yellow"), c("lime"), c("green")],
        [c("teal"), c("blue"), c("navy")],
        [c("sky"), c("magenta"), c("violet")],
        [c("purple"), c("pink"), c("slate")],
    ],
)}
{callout("info", "<code>slate</code> رنگ خنثی (بدون اشباع) است و از تقریباً سفید تا تقریباً سیاه می‌رود؛ برای متن، حاشیه و پس‌زمینه‌ی خاکستری عالی است.")}
{callout("info", "<code>navy</code> حالا به ایندیگو متمایل و کم‌اشباع‌تر است تا با <code>blue</code> اشتباه نشود: <code>blue</code> آبی روشن‌تر و <code>navy</code> آبی-بنفش تیره‌تر است.")}
{h2("keywords", "رنگ‌های کلیدواژه‌ای")}
<p>دو کلیدواژه‌ی CSS هم هر جا رنگ قبول می‌شود کار می‌کنند:</p>
{table(
    ["مقدار", "نتیجه"],
    [
        [c("transparent"), "کاملاً شفاف"],
        [c("currentColor"), "همان رنگ متن فعلی (کلید کوتاه: <code>current</code>)"],
    ],
)}
{ex(
    '<div class="bg=transparent border=1px|solid|slate-8 p=10px br=6px">bg=transparent</div>\n'
    '<div class="t-color=teal-10 bg=current p=10px br=6px mt=8px">bg=current (هم‌رنگ متن)</div>',
    '<div class="bg=transparent border=1px|solid|slate-8 p=10px br=6px">bg=transparent</div>'
    '<div class="t-color=teal-10 bg=current p=10px br=6px mt=8px">bg=current (هم‌رنگ متن)</div>',
)}
{callout("tip", "<code>bg=none</code> هم دقیقاً معادل <code>bg=transparent</code> است؛ برای دکمه‌های شفاف از آن استفاده کنید.")}
{h2("utilities", "کلاس‌های رنگ")}
<p>هر کلاس رنگ، یک ویژگی CSS را تنظیم می‌کند:</p>
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("bg"), "background-color", c("bg=teal-4")],
        [c("t-color"), "color", c("t-color=navy")],
        [c("fill"), "fill", c("fill=red-10")],
        [c("stroke"), "stroke", c("stroke=#123")],
        [c("caret"), "caret-color", c("caret=blue-12")],
        [c("accent"), "accent-color", c("accent=violet")],
    ],
)}
{callout("info", "<code>t</code> یک شورتکات تایپوگرافی است و می‌تواند رنگ، اندازه، وزن و فونت را با هم بگیرد. برای رنگ خالص از <code>t-color</code> استفاده کنید. جزئیات در بخش <a href='text.html'>متن و تایپوگرافی</a>.")}
{h2("examples", "مثال‌ها")}
<p>سه پله از یک رنگ:</p>
{ex(
    '<div class="bg=blue-2 p=12px br=6px">blue-2 روشن</div>\n'
    '<div class="bg=blue-10 p=12px br=6px mt=8px">blue-10 میانی</div>\n'
    '<div class="bg=blue-18 p=12px br=6px mt=8px t-color=#fff">blue-18 تیره</div>',
    '<div class="bg=blue-2 p=12px br=6px">blue-2 روشن</div>'
    '<div class="bg=blue-10 p=12px br=6px mt=8px">blue-10 میانی</div>'
    '<div class="bg=blue-18 p=12px br=6px mt=8px t-color=#fff">blue-18 تیره</div>',
)}
<p>رنگ متن:</p>
{ex(
    '<p class="t-color=green-12 t-size=18px m=0">متن سبز</p>\n'
    '<p class="t-color=red-14 t-size=18px m=0">متن قرمز</p>\n'
    '<p class="t-color=slate-8 t-size=18px m=0">متن خاکستری</p>',
    '<p class="t-color=green-12 t-size=18px m=0">متن سبز</p>'
    '<p class="t-color=red-14 t-size=18px m=0">متن قرمز</p>'
    '<p class="t-color=slate-8 t-size=18px m=0">متن خاکستری</p>',
)}
{h2("other", "fill، stroke، caret و accent")}
<p>چهار کلاس رنگ دیگر برای موارد خاص:</p>
<ul>
  <li><code>fill</code> و <code>stroke</code> رنگ داخل و خط دور شکل‌های SVG را تنظیم می‌کنند.</li>
  <li><code>caret</code> رنگ نشانگر متن در ورودی‌هاست.</li>
  <li><code>accent</code> رنگ چک‌باکس، رادیو و نوار لغزنده را عوض می‌کند.</li>
</ul>
{ex(
    '<input class="caret=red-10 border=1px p=6px br=6px" value="متن نمونه">\n'
    '<label class="d=inline-flex flex-items=center flex-gap=6px m=0 mr=12px">\n'
    '  <input type="checkbox" class="accent=blue-8" checked> فعال\n'
    '</label>\n'
    '<svg width="54" height="54" viewBox="0 0 54 54" class="fill=teal-5 stroke=navy-12">\n'
    '  <circle cx="27" cy="27" r="20" stroke-width="3"></circle>\n'
    '</svg>',
    '<input class="caret=red-10 border=1px p=6px br=6px" value="متن نمونه">'
    '<label class="d=inline-flex flex-items=center flex-gap=6px m=0 mr=12px">'
    '<input type="checkbox" class="accent=blue-8" checked> فعال</label>'
    '<svg width="54" height="54" viewBox="0 0 54 54" class="fill=teal-5 stroke=navy-12">'
    '<circle cx="27" cy="27" r="20" stroke-width="3"></circle></svg>',
)}

{h2("svg-color", "رنگ‌آمیزی SVG با svg-color")}
<p>اگر SVG را با <code>&lt;img&gt;</code> لود کنید، <code>fill</code> روی آن
اثر ندارد چون SVG داخل <code>img</code> یک سند جداست. برای آیکون‌های SVG
از <code>svg-url</code> یا <code>svg-color</code> استفاده کنید؛ این‌ها SVG را
به‌صورت mask می‌کشند و رنگش را از <code>currentColor</code> می‌گیرند:</p>
{ex(
    '<span class="svg-color=/static/icon/home.svg svg-size=30px t-color=red"></span>\n'
    '<span class="svg-color=* svg-size=30px t-color=blue-8"\n'
    '      style="--svg-url:url(\'/static/icon/home.svg\')"></span>',
    '<span class="svg-color=/static/icon/home.svg svg-size=30px t-color=red"></span>'
    '<span class="svg-color=* svg-size=30px t-color=blue-8" '
    'style="--svg-url:url(\'/static/icon/home.svg\')"></span>',
)}
{callout("info", "برای مسیر داینامیک (مثل <code>f\"/static/icon/{{i[2]}}\"</code>) از <code>svg-color=*</code> استفاده کنید و آدرس را در <code>style</code> با متغیر <code>--svg-url</code> بدهید؛ چون <code>Class</code> ثابت می‌ماند و اسکنر QuickDesign آن را می‌بیند.")}

{h2("transparent", "پس‌زمینه‌ی شفاف (bg=none)")}
<p>مقدار ویژه‌ی <code>none</code> پس‌زمینه را کاملاً شفاف می‌کند
(<code>background-color:transparent</code>). برای دکمه‌های شفاف، کارت‌های روی تصویر
یا حذف پس‌زمینه‌ی پیش‌فرض به کار می‌رود:</p>
{ex(
    '<div class="bg=slate-3 p=14px br=8px">\n'
    '  <div class="bg=none border=1px|dashed|slate-10 p=10px br=6px">پس‌زمینه شفاف</div>\n'
    '</div>',
    '<div class="bg=slate-3 p=14px br=8px">'
    '<div class="bg=none border=1px|dashed|slate-10 p=10px br=6px">پس‌زمینه شفاف</div>'
    '</div>',
)}
{h2("raw", "رنگ خام (بدون پالت)")}
<p>هر مقدار رنگی CSS هم مستقیم پذیرفته می‌شود. اگر مقدار در پالت نباشد،
همان‌طور که نوشته‌اید در CSS قرار می‌گیرد:</p>
{ex(
    '<div class="bg=#0d6efd t=#fff p=12px br=6px">bg=#0d6efd</div>\n'
    '<div class="bg=rgb(111,66,193) t=#fff p=12px br=6px mt=8px">bg=rgb(111,66,193)</div>\n'
    '<div class="bg=hsl(176,62%,45%) t=#fff p=12px br=6px mt=8px">bg=hsl(176,62%,45%)</div>',
    '<div class="bg=#0d6efd t=#fff p=12px br=6px">bg=#0d6efd</div>'
    '<div class="bg=rgb(111,66,193) t=#fff p=12px br=6px mt=8px">bg=rgb(111,66,193)</div>'
    '<div class="bg=hsl(176,62%,45%) t=#fff p=12px br=6px mt=8px">bg=hsl(176,62%,45%)</div>',
)}
{callout("tip", "برای طراحی سریع و یکدست، اول از پالت استفاده کنید. رنگ خام را برای برند یا مقدار دقیق نگه دارید.")}
{callout("info", "علاوه بر پالت، توکن‌های تم مثل <code>bg</code>، <code>fg</code>، <code>surface</code> و <code>line</code> هم به‌عنوان رنگ پذیرفته می‌شوند. صفحه‌ی <a href='theme.html'>تم روشن/تاریک</a> را ببینید.")}
"""
    return {
        "slug": "colors",
        "title": "رنگ‌ها",
        "heading": "رنگ‌ها",
        "lead": "پانزده رنگ، هر کدام بیست پله؛ به‌علاوه‌ی امکان نوشتن هر رنگ CSS.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: sizing
# --------------------------------------------------------------------------
def page_sizing():
    body = f"""
{h2("box", "عرض و ارتفاع")}
<p>اندازه‌ها مقدار خام می‌گیرند؛ واحد را خودتان می‌نویسید.</p>
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("w"), "width", c("w=240px")],
        [c("h"), "height", c("h=50%")],
        [c("mw"), "max-width", c("mw=48rem")],
        [c("mh"), "max-height", c("mh=90vh")],
        [c("min-w"), "min-width", c("min-w=320px")],
        [c("min-h"), "min-height", c("min-h=100vh")],
    ],
)}
{ex(
    '<div class="bg=sky-3 w=240px h=60px br=6px">w=240px h=60px</div>\n'
    '<div class="bg=violet-3 w=50% h=60px br=6px mt=10px">w=50%</div>\n'
    '<div class="bg=green-3 mw=320px h=60px br=6px mt=10px">mw=320px</div>',
    '<div class="bg=sky-3 w=240px h=60px br=6px">w=240px h=60px</div>'
    '<div class="bg=violet-3 w=50% h=60px br=6px mt=10px">w=50%</div>'
    '<div class="bg=green-3 mw=320px h=60px br=6px mt=10px">mw=320px</div>',
)}
<p><code>min-w</code> و <code>min-h</code> کف اندازه را تعیین می‌کنند و
<code>mh</code> سقف ارتفاع است. کادر زیر با <code>min-w=220px</code> از این
عرض کوچک‌تر نمی‌شود:</p>
{ex(
    '<div class="bg=orange-3 min-w=220px min-h=70px p=10px br=6px">min-w=220px min-h=70px</div>\n'
    '<div class="bg=slate-3 mh=60px overflow=auto p=10px br=6px mt=10px t-leading=1.8">mh=60px<br>خط دوم<br>خط سوم<br>خط چهارم</div>',
    '<div class="bg=orange-3 min-w=220px min-h=70px p=10px br=6px">min-w=220px min-h=70px</div>'
    '<div class="bg=slate-3 mh=60px overflow=auto p=10px br=6px mt=10px t-leading=1.8">mh=60px<br>خط دوم<br>خط سوم<br>خط چهارم</div>',
)}
{callout("info", "اندازه‌ی فونت و فاصله‌ی خط حالا بخشی از کلاس‌های متن هستند: <code>t-size</code> و <code>t-leading</code>. جزئیات در <a href='text.html'>متن و تایپوگرافی</a>.")}
{h2("radius", "گردی گوشه‌ها")}
{ex(
    '<div class="bg=teal-4 w=120px h=70px br=0">br=0</div>\n'
    '<div class="bg=teal-4 w=120px h=70px br=12px mt=10px">br=12px</div>\n'
    '<div class="bg=teal-4 w=120px h=70px br=999px mt=10px">br=999px</div>',
    '<div class="bg=teal-4 w=120px h=70px br=0">br=0</div>'
    '<div class="bg=teal-4 w=120px h=70px br=12px mt=10px">br=12px</div>'
    '<div class="bg=teal-4 w=120px h=70px br=999px mt=10px">br=999px</div>',
)}
<p>هر گوشه را هم می‌توان جدا داد: <code>br-tl</code>، <code>br-tr</code>،
<code>br-br</code> و <code>br-bl</code>. فرم چهارمقداری با <code>|</code>
هم پذیرفته می‌شود:</p>
{ex(
    '<div class="bg=orange-4 w=120px h=70px br-tl=24px br-br=24px">tl و br</div>\n'
    '<div class="bg=orange-6 w=120px h=70px br=4px|16px|4px|16px mt=10px">br=4|16|4|16</div>',
    '<div class="bg=orange-4 w=120px h=70px br-tl=24px br-br=24px">tl و br</div>'
    '<div class="bg=orange-6 w=120px h=70px br=4px|16px|4px|16px mt=10px">br=4|16|4|16</div>',
)}
{h2("flex-gap", "فاصله‌ی بین آیتم‌ها")}
<p><code>flex-gap</code> فاصله‌ی بین فرزندان یک فلکس را تنظیم می‌کند:</p>
{ex(
    '<div class="d=flex flex-gap=16px">\n'
    '  <div class="bg=blue-3 p=12px br=6px">یک</div>\n'
    '  <div class="bg=blue-3 p=12px br=6px">دو</div>\n'
    '  <div class="bg=blue-3 p=12px br=6px">سه</div>\n'
    '</div>',
    '<div class="d=flex flex-gap=16px">'
    '<div class="bg=blue-3 p=12px br=6px">یک</div>'
    '<div class="bg=blue-3 p=12px br=6px">دو</div>'
    '<div class="bg=blue-3 p=12px br=6px">سه</div>'
    "</div>",
)}
{h2("space", "فاصله با space-x و space-y")}
<p><code>flex-gap</code> فقط در فلکس/گرید کار می‌کند، اما <code>space-x</code> و
<code>space-y</code> به هر فرزندی بعد از اولی margin می‌دهند و روی هر کانتینری
کار می‌کنند:</p>
{ex(
    '<div class="space-x=12px bg=slate-2 p=10px br=6px">\n'
    '  <span class="bg=green-4 p=8px br=4px">یک</span>\n'
    '  <span class="bg=green-4 p=8px br=4px">دو</span>\n'
    '  <span class="bg=green-4 p=8px br=4px">سه</span>\n'
    '</div>\n'
    '<div class="space-y=8px bg=slate-2 p=10px br=6px mt=8px">\n'
    '  <div class="bg=teal-4 p=8px br=4px">ردیف ۱</div>\n'
    '  <div class="bg=teal-4 p=8px br=4px">ردیف ۲</div>\n'
    '</div>',
    '<div class="space-x=12px bg=slate-2 p=10px br=6px">'
    '<span class="bg=green-4 p=8px br=4px">یک</span>'
    '<span class="bg=green-4 p=8px br=4px">دو</span>'
    '<span class="bg=green-4 p=8px br=4px">سه</span>'
    '</div>'
    '<div class="space-y=8px bg=slate-2 p=10px br=6px mt=8px">'
    '<div class="bg=teal-4 p=8px br=4px">ردیف ۱</div>'
    '<div class="bg=teal-4 p=8px br=4px">ردیف ۲</div>'
    '</div>',
)}
{callout("tip", "برای فاصله‌ی بین فرزندان فلکس/گرید، <code>flex-gap</code> ساده‌تر است. وقتی کانتینر فلکس نیست یا می‌خواهید فقط یک جهت فاصله بگیرد، <code>space-x</code> یا <code>space-y</code> را انتخاب کنید.")}
"""
    return {
        "slug": "sizing",
        "title": "اندازه‌ها",
        "heading": "اندازه‌ها",
        "lead": "عرض، ارتفاع، فونت، گردی گوشه و فاصله‌ی بین آیتم‌ها.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: spacing
# --------------------------------------------------------------------------
def page_spacing():
    body = f"""
{h2("margin-padding", "margin و padding چه تفاوتی دارند؟")}
<p><strong>padding</strong> فاصله‌ی <em>داخل</em> کادر است (بین محتوا و حاشیه).
<strong>margin</strong> فاصله‌ی <em>بیرون</em> کادر است (بین این کادر و بقیه).</p>
{ex(
    '<div class="bg=slate-2 p=16px br=6px">\n'
    '  <div class="bg=yellow-4 p=24px br=6px">padding=24px</div>\n'
    '</div>',
    '<div class="bg=slate-2 p=16px br=6px">'
    '<div class="bg=yellow-4 p=24px br=6px">padding=24px</div>'
    "</div>",
)}
{h2("utilities", "کلاس‌های فاصله")}
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("m"), "margin", c("m=24px")],
        [c("mt"), "margin-top", c("mt=8px")],
        [c("mr"), "margin-right", c("mr=auto")],
        [c("mb"), "margin-bottom", c("mb=2rem")],
        [c("ml"), "margin-left", c("ml=0")],
        [c("p"), "padding", c("p=1.5rem")],
        [c("pt"), "padding-top", c("pt=12px")],
        [c("pr"), "padding-right", c("pr=2%")],
        [c("pb"), "padding-bottom", c("pb=3vh")],
        [c("pl"), "padding-left", c("pl=4vw")],
    ],
)}
{h2("shorthand", "میان‌برهای دوطرفه")}
<p>این کلاس‌ها هم‌زمان دو طرف را تنظیم می‌کنند:</p>
{table(
    ["کلاس", "معادل", "مثال"],
    [
        [c("mx"), "margin-left + margin-right", c("mx=16px")],
        [c("my"), "margin-top + margin-bottom", c("my=8px")],
        [c("px"), "padding-left + padding-right", c("px=24px")],
        [c("py"), "padding-top + padding-bottom", c("py=10px")],
    ],
)}
{ex(
    '<div class="bg=green-2 px=28px py=14px br=6px">px=28px py=14px</div>',
    '<div class="bg=green-2 px=28px py=14px br=6px">px=28px py=14px</div>',
)}
<p>هر طرف را هم می‌توان جدا تنظیم کرد. کادر زیر <code>pt</code>، <code>pr</code> و
<code>pb</code> متفاوت دارد و با <code>my</code> از بالا و پایین فاصله گرفته است:</p>
{ex(
    '<div class="bg=sky-2 pt=28px pr=8px pb=8px pl=8px br=6px">pt=28px pr=8px pb=8px</div>\n'
    '<div class="bg=sky-4 my=16px p=10px br=6px">my=16px</div>\n'
    '<div class="bg=sky-2 p=10px br=6px">کادر بعدی</div>',
    '<div class="bg=sky-2 pt=28px pr=8px pb=8px pl=8px br=6px">pt=28px pr=8px pb=8px</div>'
    '<div class="bg=sky-4 my=16px p=10px br=6px">my=16px</div>'
    '<div class="bg=sky-2 p=10px br=6px">کادر بعدی</div>',
)}
{h2("gap", "فاصله‌ی بین آیتم‌های فلکس/گرید")}
<p><code>gap</code> هم‌زمان فاصله‌ی افقی و عمودی می‌دهد؛ <code>gap-x</code> فقط
فاصله‌ی ستون‌ها و <code>gap-y</code> فقط فاصله‌ی ردیف‌ها را تنظیم می‌کند:</p>
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("gap"), "gap", c("gap=12px")],
        [c("gap-x"), "column-gap", c("gap-x=16px")],
        [c("gap-y"), "row-gap", c("gap-y=8px")],
    ],
)}
{ex(
    '<div class="d=flex flex-wrap=wrap gap-x=12px gap-y=8px bg=slate-2 p=12px br=6px">\n'
    '  <div class="bg=teal-4 p=8px br=4px">یک</div>\n'
    '  <div class="bg=teal-4 p=8px br=4px">دو</div>\n'
    '  <div class="bg=teal-4 p=8px br=4px">سه</div>\n'
    '</div>',
    '<div class="d=flex flex-wrap=wrap gap-x=12px gap-y=8px bg=slate-2 p=12px br=6px">'
    '<div class="bg=teal-4 p=8px br=4px">یک</div>'
    '<div class="bg=teal-4 p=8px br=4px">دو</div>'
    '<div class="bg=teal-4 p=8px br=4px">سه</div>'
    '</div>',
)}
{h2("center", "وسط‌چین کردن با margin")}
<p>برای وسط‌چین افقی یک کادر با عرض مشخص، از <code>mx=auto</code> استفاده کنید:</p>
{ex(
    '<div class="bg=navy-3 w=220px mx=auto p=14px br=6px t=navy-16">وسط‌چین</div>',
    '<div class="bg=navy-3 w=220px mx=auto p=14px br=6px t=navy-16">وسط‌چین</div>',
)}
{callout("tip", "برای فاصله‌گذاری بین بخش‌ها معمولاً <code>mb</code> روی هر بخش کافی است. برای فاصله‌ی داخلی کارت‌ها از <code>p</code> استفاده کنید.")}
"""
    return {
        "slug": "spacing",
        "title": "فاصله‌ها",
        "heading": "فاصله‌ها",
        "lead": "margin بیرون کادر و padding داخل کادر؛ به‌همراه میان‌برهای دوطرفه.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: text
# --------------------------------------------------------------------------
def page_text():
    body = f"""
<p>کلاس‌های <code>t-*</code> همه‌ی کارهای مربوط به متن را پوشش می‌دهند:
اندازه، وزن، فونت، تراز، تزئین، شکستن خط، جهت و سایه. بیشترشان مقدار خام
می‌گیرند؛ یعنی مقدار را همان‌طور که در CSS می‌نویسید وارد می‌کنید.</p>
{callout("info", "<strong>نکته:</strong> <code>t</code> یک شورتکات است و می‌تواند اندازه، رنگ، وزن و خانواده‌ی فونت را با هم بگیرد. اگر فقط رنگ می‌خواهید از <code>t-color</code> و اگر فقط اندازه می‌خواهید از <code>t-size</code> استفاده کنید.")}

{h2("shorthand", "شورتکات t")}
<p>در <code>t=...</code> بخش‌ها را با <code>|</code> جدا کنید. ترتیب مهم نیست و
QuickDesign خودش هر بخش را تشخیص می‌دهد:</p>
{table(
    ["بخش", "چه چیزی می‌نویسید", "مثال"],
    [
        ["اندازه", "عدد + واحد", c("t=20px")],
        ["رنگ", "نام پالت یا رنگ CSS", c("t=navy")],
        ["وزن", "عدد", c("t=700")],
        ["خانواده", "نام فونت", c("t=monospace")],
        ["ترکیب", "بخش‌ها با |", c("t=18px|700|navy")],
    ],
)}
{ex(
    '<p class="t=28px m=0">تیتر با اندازه‌ی ۲۸ پیکسل</p>\n'
    '<p class="t=16px|700|navy m=0 mt=6px">۱۶ پیکسل، ضخیم، سرمه‌ای</p>\n'
    '<p class="t=14px|slate-12 m=0 mt=6px">۱۴ پیکسل خاکستری</p>',
    '<p class="t=28px m=0">تیتر با اندازه‌ی ۲۸ پیکسل</p>'
    '<p class="t=16px|700|navy m=0 mt=6px">۱۶ پیکسل، ضخیم، سرمه‌ای</p>'
    '<p class="t=14px|slate-12 m=0 mt=6px">۱۴ پیکسل خاکستری</p>',
)}

{h2("font", "فونت، اندازه و وزن")}
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("t-font"), "font-family", c("t-font=monospace")],
        [c("t-size"), "font-size", c("t-size=20px")],
        [c("t-weight"), "font-weight", c("t-weight=700")],
        [c("t-style"), "font-style", c("t-style=italic")],
        [c("t-variant"), "font-variant", c("t-variant=small-caps")],
        [c("t-stretch"), "font-stretch", c("t-stretch=condensed")],
    ],
)}
{ex(
    '<p class="t-size=24px t-weight=700 m=0">اندازه و وزن</p>\n'
    '<p class="t-style=italic m=0 mt=6px">This is italic English text.</p>\n'
    '<p class="t-variant=small-caps m=0 mt=6px">Quick Design</p>\n'
    '<p class="t-font=monospace m=0 mt=6px">const x = 1;</p>',
    '<p class="t-size=24px t-weight=700 m=0">اندازه و وزن</p>'
    '<p class="t-style=italic m=0 mt=6px">This is italic English text.</p>'
    '<p class="t-variant=small-caps m=0 mt=6px">Quick Design</p>'
    '<p class="t-font=monospace m=0 mt=6px">const x = 1;</p>',
)}

{h2("spacing", "فاصله‌ی خطوط و حروف")}
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("t-leading"), "line-height", c("t-leading=1.8")],
        [c("t-tracking"), "letter-spacing", c("t-tracking=2px")],
        [c("t-word-spacing"), "word-spacing", c("t-word-spacing=8px")],
        [c("t-indent"), "text-indent", c("t-indent=24px")],
    ],
)}
{ex(
    '<p class="t-leading=2 m=0">این پاراگراف فاصله‌ی خط بیشتری دارد و خواندنش راحت‌تر است.</p>\n'
    '<p class="t-tracking=3px m=0 mt=6px">QuickDesign</p>\n'
    '<p class="t-word-spacing=10px m=0 mt=6px">Quick Design Learning</p>\n'
    '<p class="t-indent=28px m=0 mt=6px">خط اول این پاراگراف تو رفته است.</p>',
    '<p class="t-leading=2 m=0">این پاراگراف فاصله‌ی خط بیشتری دارد و خواندنش راحت‌تر است.</p>'
    '<p class="t-tracking=3px m=0 mt=6px">QuickDesign</p>'
    '<p class="t-word-spacing=10px m=0 mt=6px">Quick Design Learning</p>'
    '<p class="t-indent=28px m=0 mt=6px">خط اول این پاراگراف تو رفته است.</p>',
)}

{h2("align", "تراز متن")}
<p><code>t-align=x-y</code> هم‌زمان تراز افقی (X) و عمودی (Y) را می‌گیرد.
توکن اول X است و توکن دوم Y؛ مثل بقیه‌ی QuickDesign.</p>
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("t-align"), "text-align + vertical-align", c("t-align=center-middle")],
        [c("t-align-x"), "text-align", c("t-align-x=center")],
        [c("t-align-y"), "vertical-align", c("t-align-y=middle")],
        [c("t-valign"), "vertical-align", c("t-valign=bottom")],
        [c("t-align-last"), "text-align-last", c("t-align-last=center")],
    ],
)}
{ex(
    '<div class="bg=slate-2 p=10px br=6px t-align=center">وسط‌چین</div>\n'
    '<div class="bg=slate-2 p=10px br=6px t-align=left mt=6px">چپ‌چین</div>\n'
    '<div class="bg=slate-2 p=10px br=6px t-size=18px t-leading=5rem mt=6px">\n'
    '  <span class="t-leading=normal t-valign=top bg=blue-3">بالا</span>\n'
    '  <span class="t-leading=normal t-valign=center bg=blue-4">وسط</span>\n'
    '  <span class="t-leading=normal t-valign=bottom bg=blue-5">پایین</span>\n'
    '</div>',
    '<div class="bg=slate-2 p=10px br=6px t-align=center">وسط‌چین</div>'
    '<div class="bg=slate-2 p=10px br=6px t-align=left mt=6px">چپ‌چین</div>'
    '<div class="bg=slate-2 p=10px br=6px t-size=18px t-leading=5rem mt=6px">'
    '<span class="t-leading=normal t-valign=top bg=blue-3">بالا</span>'
    '<span class="t-leading=normal t-valign=center bg=blue-4">وسط</span>'
    '<span class="t-leading=normal t-valign=bottom bg=blue-5">پایین</span>'
    "</div>",
)}
{callout("warn", "<strong>چرا <code>vertical-align</code> گاهی اثری ندارد؟</strong> این ویژگی فقط روی عناصر <code>inline</code> یا <code>table-cell</code> اثر می‌گذارد و نسبت به ارتفاع خط (line box) تراز می‌کند. اگر همه‌ی عناصر هم‌ارتفاع باشند یا خط به اندازه‌ی خودشان باشد، تفاوتی دیده نمی‌شود. در مثال بالا خط کانتینر را با <code>t-leading=5rem</code> بلند کرده‌ایم و <code>line-height</code> خود spanها را <code>normal</code> گذاشته‌ایم تا تفاوت دیده شود. ضمناً <code>height</code> روی یک span معمولی (inline) اثری ندارد.")}
<p>با <code>t-align-last</code> می‌توانید فقط خط آخر را تراز کنید:</p>
{ex(
    '<p class="t-align=justify t-align-last=center w=280px m=0">این یک متن چندخطی است که خطوط آن دو طرف تراز شده‌اند اما خط آخر وسط‌چین می‌شود.</p>',
    '<p class="t-align=justify t-align-last=center w=280px m=0">این یک متن چندخطی است که خطوط آن دو طرف تراز شده‌اند اما خط آخر وسط‌چین می‌شود.</p>',
)}

{h2("transform", "تبدیل حروف و تزئین")}
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("t-transform"), "text-transform", c("t-transform=uppercase")],
        [c("t-decoration"), "line|style|color|thickness", c("t-decoration=underline|wavy|red-10|2px")],
        [c("t-decoration-line"), "text-decoration-line", c("t-decoration-line=line-through")],
        [c("t-decoration-style"), "text-decoration-style", c("t-decoration-style=dotted")],
        [c("t-decoration-color"), "text-decoration-color", c("t-decoration-color=blue-8")],
        [c("t-decoration-thickness"), "text-decoration-thickness", c("t-decoration-thickness=2px")],
        [c("t-underline"), "position|color|offset", c("t-underline=under|blue-8|4px")],
        [c("t-underline-position"), "text-underline-position", c("t-underline-position=under")],
        [c("t-underline-color"), "text-decoration-color", c("t-underline-color=red-8")],
        [c("t-underline-offset"), "text-underline-offset", c("t-underline-offset=3px")],
    ],
)}
{ex(
    '<p class="t-transform=uppercase m=0">quick design</p>\n'
    '<p class="t-decoration=underline|wavy|red-10|2px m=0 mt=8px">خط موجی قرمز</p>\n'
    '<p class="t-decoration=line-through m=0 mt=8px">خط‌خورده</p>\n'
    '<p class="t-underline=under|blue-8|4px m=0 mt=8px">زیرخط آبی با فاصله</p>',
    '<p class="t-transform=uppercase m=0">quick design</p>'
    '<p class="t-decoration=underline|wavy|red-10|2px m=0 mt=8px">خط موجی قرمز</p>'
    '<p class="t-decoration=line-through m=0 mt=8px">خط‌خورده</p>'
    '<p class="t-underline=under|blue-8|4px m=0 mt=8px">زیرخط آبی با فاصله</p>',
)}
<p>هر بخش تزئین را هم می‌توان جدا داد:</p>
{ex(
    '<p class="t-decoration-line=underline t-decoration-style=dotted t-decoration-color=blue-8 t-decoration-thickness=3px m=0">زیرخط نقطه‌چین آبی ضخیم</p>\n'
    '<p class="t-decoration-line=underline t-underline-position=under t-underline-color=red-8 t-underline-offset=6px m=0 mt=8px">زیرخط قرمز با فاصله‌ی ۶px</p>',
    '<p class="t-decoration-line=underline t-decoration-style=dotted t-decoration-color=blue-8 t-decoration-thickness=3px m=0">زیرخط نقطه‌چین آبی ضخیم</p>'
    '<p class="t-decoration-line=underline t-underline-position=under t-underline-color=red-8 t-underline-offset=6px m=0 mt=8px">زیرخط قرمز با فاصله‌ی ۶px</p>',
)}

{h2("overflow", "شکستن و سرریز متن")}
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("t-overflow"), "text-overflow", c("t-overflow=ellipsis")],
        [c("t-white-space"), "white-space", c("t-white-space=nowrap")],
        [c("t-break"), "word-break", c("t-break=break-all")],
        [c("t-wrap"), "text-wrap", c("t-wrap=balance")],
        [c("t-overflow-wrap"), "overflow-wrap", c("t-overflow-wrap=anywhere")],
        [c("t-hyphens"), "hyphens", c("t-hyphens=auto")],
    ],
)}
{ex(
    '<div class="bg=slate-2 p=8px br=6px w=220px t-white-space=nowrap t-overflow=ellipsis" style="overflow:hidden">یک متن خیلی طولانی که باید با سه‌نقطه کوتاه شود</div>\n'
    '<div class="bg=slate-2 p=8px br=6px w=180px t-break=break-all mt=8px">Supercalifragilisticexpialidocious</div>',
    '<div class="bg=slate-2 p=8px br=6px w=220px t-white-space=nowrap t-overflow=ellipsis" style="overflow:hidden">یک متن خیلی طولانی که باید با سه‌نقطه کوتاه شود</div>'
    '<div class="bg=slate-2 p=8px br=6px w=180px t-break=break-all mt=8px">Supercalifragilisticexpialidocious</div>',
)}
{callout("tip", "برای اینکه <code>t-overflow=ellipsis</code> کار کند، عنصر باید عرض محدود، <code>t-white-space=nowrap</code> و <code>overflow:hidden</code> داشته باشد.")}

{h2("direction", "جهت و حالت نوشتار")}
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("t-dir"), "direction", c("t-dir=rtl")],
        [c("t-bidi"), "unicode-bidi", c("t-bidi=isolate")],
        [c("t-writing"), "writing-mode", c("t-writing=vertical-rl")],
        [c("t-orient"), "text-orientation", c("t-orient=upright")],
    ],
)}
{ex(
    '<div class="t-dir=ltr bg=slate-2 p=8px br=6px">English text, left to right.</div>\n'
    '<div class="t-writing=vertical-rl t-orient=upright bg=slate-2 p=8px br=6px h=140px mt=8px">متن عمودی</div>',
    '<div class="t-dir=ltr bg=slate-2 p=8px br=6px">English text, left to right.</div>'
    '<div class="t-writing=vertical-rl t-orient=upright bg=slate-2 p=8px br=6px h=140px mt=8px">متن عمودی</div>',
)}

{h2("truncate", "کوتاه‌سازی و برش متن")}
<p><code>t-truncate</code> یک خط را با سه‌نقطه کوتاه می‌کند و
<code>t-clamp</code> تعداد خط را محدود می‌کند:</p>
{table(
    ["کلاس", "نتیجه"],
    [
        [c("t-truncate=1"), "یک خط، با سه‌نقطه"],
        [c("t-clamp=2"), "حداکثر ۲ خط، بقیه بریده"],
    ],
)}
{ex(
    '<div class="t-truncate=1 bg=slate-2 p=8px br=6px w=240px">این یک متن خیلی طولانی است که در یک خط با سه‌نقطه کوتاه می‌شود.</div>\n'
    '<div class="t-clamp=2 bg=slate-2 p=8px br=6px w=240px mt=8px">این یک متن چندخطی است که فقط دو خط اول آن نمایش داده می‌شود و بقیه‌ی متن بریده می‌شود تا ارتفاع کادر ثابت بماند.</div>',
    '<div class="t-truncate=1 bg=slate-2 p=8px br=6px w=240px">این یک متن خیلی طولانی است که در یک خط با سه‌نقطه کوتاه می‌شود.</div>'
    '<div class="t-clamp=2 bg=slate-2 p=8px br=6px w=240px mt=8px">این یک متن چندخطی است که فقط دو خط اول آن نمایش داده می‌شود و بقیه‌ی متن بریده می‌شود تا ارتفاع کادر ثابت بماند.</div>',
)}
{callout("tip", "برای <code>t-truncate</code> و <code>t-clamp</code> عنصر باید عرض محدود داشته باشد؛ وگرنه متنی برای کوتاه‌کردن باقی نمی‌ماند.")}

{h2("selection", "رنگ انتخاب متن (t-selection)")}
<p>رنگ پس‌زمینه‌ی متنی که با ماوس انتخاب می‌شود را تعیین می‌کند و رنگ متن را
خودکار با کنتراست مناسب انتخاب می‌کند. متن زیر را انتخاب کنید:</p>
{ex(
    '<p class="t-selection=blue-5 m=0">این متن را با ماوس انتخاب کنید تا رنگ انتخاب را ببینید.</p>\n'
    '<p class="t-selection=pink-10 m=0 mt=8px">انتخاب با رنگ صورتی.</p>',
    '<p class="t-selection=blue-5 m=0">این متن را با ماوس انتخاب کنید تا رنگ انتخاب را ببینید.</p>'
    '<p class="t-selection=pink-10 m=0 mt=8px">انتخاب با رنگ صورتی.</p>',
)}

{h2("numeric", "اعداد جدولی (text-numeric)")}
<p><code>t-numeric=tabular-nums</code> عرض ارقام را یکسان می‌کند تا اعداد
در ستون‌ها هم‌تراز شوند:</p>
{ex(
    '<div class="t-numeric=tabular-nums t-size=18px t-leading=1.6 d=inline-block bg=slate-2 p=10px br=6px">\n'
    '  1111<br>9999<br>1000<br>8888\n'
    '</div>',
    '<div class="t-numeric=tabular-nums t-size=18px t-leading=1.6 d=inline-block bg=slate-2 p=10px br=6px">'
    '1111<br>9999<br>1000<br>8888</div>',
)}

{h2("columns", "متن چندستونی (text-column)")}
<p>فرم <code>تعداد|فاصله</code>؛ متن بین ستون‌ها تقسیم می‌شود:</p>
{ex(
    '<div class="t-column=2|16px bg=slate-2 p=10px br=6px">این متن به دو ستون تقسیم می‌شود و فاصله‌ی بین ستون‌ها ۱۶ پیکسل است. محتوای بیشتر باعث می‌شود ستون‌ها پرتر شوند و خواندن متن‌های طولانی راحت‌تر شود.</div>',
    '<div class="t-column=2|16px bg=slate-2 p=10px br=6px">این متن به دو ستون تقسیم می‌شود و فاصله‌ی بین ستون‌ها ۱۶ پیکسل است. محتوای بیشتر باعث می‌شود ستون‌ها پرتر شوند و خواندن متن‌های طولانی راحت‌تر شود.</div>',
)}
<p>برای کنترل جداگانه‌ی تعداد و عرض ستون‌ها:</p>
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("t-column-count"), "column-count", c("t-column-count=3")],
        [c("t-column-width"), "column-width", c("t-column-width=200px")],
    ],
)}

{h2("select", "انتخاب متن")}
<p><code>t-select</code> کنترل می‌کند کاربر بتواند متن را با ماوس انتخاب کند یا نه.
این ویژگی در CSS با نام <code>user-select</code> شناخته می‌شود.</p>
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("t-select"), "user-select", c("t-select=none")],
    ],
)}
<p>مقدارهای رایج: <code>auto</code>، <code>text</code>، <code>none</code>،
<code>all</code> و <code>contain</code>.</p>
{ex(
    '<div class="bg=slate-2 p=10px br=6px t-select=none">این متن قابل انتخاب نیست.</div>\n'
    '<div class="bg=slate-2 p=10px br=6px t-select=all mt=6px">با یک کلیک کل این متن انتخاب می‌شود.</div>\n'
    '<div class="bg=slate-2 p=10px br=6px t-select=text mt=6px">این متن مثل معمول قابل انتخاب است.</div>',
    '<div class="bg=slate-2 p=10px br=6px t-select=none">این متن قابل انتخاب نیست.</div>'
    '<div class="bg=slate-2 p=10px br=6px t-select=all mt=6px">با یک کلیک کل این متن انتخاب می‌شود.</div>'
    '<div class="bg=slate-2 p=10px br=6px t-select=text mt=6px">این متن مثل معمول قابل انتخاب است.</div>',
)}
{callout("tip", "برای دکمه‌ها، برچسب‌ها و متن‌هایی که انتخاب‌شدنشان مزاحم است از <code>t-select=none</code> استفاده کنید.")}

{h2("color", "رنگ و سایه‌ی متن")}
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("t-color"), "color", c("t-color=navy")],
        [c("t-shadow"), "text-shadow", c("t-shadow=red-10")],
    ],
)}
{ex(
    '<p class="t-color=navy t-size=24px t-weight=700 m=0">متن سرمه‌ای</p>\n'
    '<p class="t-shadow=red-10 t-size=28px t-weight=700 m=0 mt=8px">سایه‌ی رنگی</p>\n'
    '<p class="t-shadow=0|1px|2px|rgba(0,0,0,0.45) t-size=28px m=0 mt=8px">سایه‌ی دقیق</p>',
    '<p class="t-color=navy t-size=24px t-weight=700 m=0">متن سرمه‌ای</p>'
    '<p class="t-shadow=red-10 t-size=28px t-weight=700 m=0 mt=8px">سایه‌ی رنگی</p>'
    '<p class="t-shadow=0|1px|2px|rgba(0,0,0,0.45) t-size=28px m=0 mt=8px">سایه‌ی دقیق</p>',
)}

{h2("advanced", "موارد پیشرفته")}
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("t-rendering"), "text-rendering", c("t-rendering=optimizeLegibility")],
        [c("t-feature"), "font-feature-settings", c("t-feature=liga")],
        [c("t-tab"), "tab-size", c("t-tab=8")],
    ],
)}
<p>این سه مورد برای کنترل دقیق رندر فونت و فاصله‌ی تب استفاده می‌شوند و در
بیشتر صفحه‌ها لازم نیستند.</p>
<p>مثال <code>t-tab</code> روی متن دارای tab:</p>
{ex(
    '<pre class="t-tab=4 bg=slate-2 p=10px br=6px m=0" style="white-space:pre">a\tb\tc</pre>\n'
    '<pre class="t-tab=12 bg=slate-2 p=10px br=6px m=0 mt=8px" style="white-space:pre">a\tb\tc</pre>',
    '<pre class="t-tab=4 bg=slate-2 p=10px br=6px m=0" style="white-space:pre">a\tb\tc</pre>'
    '<pre class="t-tab=12 bg=slate-2 p=10px br=6px m=0 mt=8px" style="white-space:pre">a\tb\tc</pre>',
)}

{h2("summary", "خلاصه")}
<ul>
  <li><code>t=...</code> شورتکات اندازه، رنگ، وزن و خانواده‌ی فونت است.</li>
  <li>برای هر ویژگی، کلاس اختصاصی همان ویژگی را داریم: <code>t-size</code>، <code>t-weight</code>، <code>t-align</code> و... .</li>
  <li>مقادیر چندبخشی با <code>|</code> جدا می‌شوند.</li>
  <li>در <code>t-align=x-y</code> اول محور X و بعد محور Y می‌آید.</li>
</ul>
"""
    return {
        "slug": "text",
        "title": "متن و تایپوگرافی",
        "heading": "متن و تایپوگرافی",
        "lead": "اندازه، وزن، فونت، تراز، تزئین، شکستن خط، جهت و سایه‌ی متن.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: borders
# --------------------------------------------------------------------------
def page_borders():
    body = f"""
{h2("forms", "سه شکل نوشتن حاشیه")}
<p><code>border</code> و <code>outline</code> می‌توانند رنگ، ضخامت، نوع خط، یا ترکیب
<code>ضخامت|نوع|رنگ</code> بگیرند. ترتیب بخش‌ها در حالت ترکیبی مهم نیست.</p>
{table(
    ["مقدار", "نتیجه"],
    [
        [c("border=slate-20"), "رنگ حاشیه + خط solid"],
        [c("border=3px"), "ضخامت ۳ پیکسل + خط solid"],
        [c("border=dashed"), "فقط نوع خط"],
        [c("border=1px|solid|slate-20"), "ضخامت + نوع + رنگ"],
        [c("border=slate-20|dashed|2px"), "همان ترکیب، با ترتیب دلخواه"],
        [c("outline=2px|dashed|blue-5"), "خط دور آبی خط‌چین"],
    ],
)}
{callout("info", "اگر فقط رنگ یا ضخامت بدهید، QuickDesign خودش <code>solid</code> را اضافه می‌کند. چون در CSS اگر نوع خط <code>none</code> باشد، حاشیه دیده نمی‌شود.")}
{h2("sides", "حاشیه‌ی یک‌طرفه")}
<p>همان گرامر <code>border</code> برای هر لبه هم هست: <code>border-t</code>،
<code>border-r</code>، <code>border-b</code>، <code>border-l</code> و برای دو لبه‌ی
یک محور <code>border-x</code> و <code>border-y</code>.</p>
{table(
    ["کلاس", "نتیجه"],
    [
        [c("border-b=1px|solid|slate-6"), "فقط حاشیه‌ی پایین"],
        [c("border-t=red-8"), "فقط رنگ بالای کادر + solid"],
        [c("border-x=1px"), "چپ و راست"],
        [c("border-y=2px"), "بالا و پایین"],
    ],
)}
{h2("longhands", "تک‌پراپرتی‌ها برای ترکیب")}
<p>وقتی می‌خواهید ضخامت، نوع و رنگ را در چند کلاس جدا بدهید، از نسخه‌های
تک‌پراپرتی استفاده کنید تا ترتیب کلاس‌ها نتیجه را عوض نکند:</p>
{table(
    ["کلاس", "ویژگی CSS"],
    [
        [c("border-width=1px"), "border-width"],
        [c("border-style=dashed"), "border-style"],
        [c("border-color=line"), "border-color"],
        [c("border-width-t=1px"), "border-top-width"],
        [c("border-color-x=line"), "border-left-color + border-right-color"],
        [c("outline-width=2px"), "outline-width"],
        [c("outline-style=dashed"), "outline-style"],
        [c("outline-color=blue-6"), "outline-color"],
    ],
)}
{ex(
    '<div class="border-width=1px border-style=solid border-color=teal-8 p=12px br=6px">سه کلاس تک‌پراپرتی</div>\n'
    '<div class="border-width-b=3px border-style-b=solid border-color-b=red-8 p=12px br=6px mt=10px">فقط زیر کادر</div>',
    '<div class="border-width=1px border-style=solid border-color=teal-8 p=12px br=6px">سه کلاس تک‌پراپرتی</div>'
    '<div class="border-width-b=3px border-style-b=solid border-color-b=red-8 p=12px br=6px mt=10px">فقط زیر کادر</div>',
)}
{h2("examples", "مثال‌ها")}
{ex(
    '<div class="border=slate-12 p=12px br=6px">border=slate-12</div>\n'
    '<div class="border=3px p=12px br=6px mt=10px">border=3px</div>\n'
    '<div class="border=dashed p=12px br=6px mt=10px">border=dashed</div>\n'
    '<div class="border=2px|dotted|teal-10 p=12px br=6px mt=10px">border=2px|dotted|teal-10</div>',
    '<div class="border=slate-12 p=12px br=6px">border=slate-12</div>'
    '<div class="border=3px p=12px br=6px mt=10px">border=3px</div>'
    '<div class="border=dashed p=12px br=6px mt=10px">border=dashed</div>'
    '<div class="border=2px|dotted|teal-10 p=12px br=6px mt=10px">border=2px|dotted|teal-10</div>',
)}
{h2("outline", "خط دور (outline)")}
<p><code>outline</code> بیرون از کادر رسم می‌شود و روی چیدمان اثر نمی‌گذارد؛
برای حالت فوکوس یا برجسته‌کردن مناسب است:</p>
{ex(
    '<div class="outline=3px|solid|blue-8 p=12px br=6px">outline=3px|solid|blue-8</div>\n'
    '<div class="outline=2px|dashed|red-8 p=12px br=6px mt=10px">outline=2px|dashed|red-8</div>',
    '<div class="outline=3px|solid|blue-8 p=12px br=6px">outline=3px|solid|blue-8</div>'
    '<div class="outline=2px|dashed|red-8 p=12px br=6px mt=10px">outline=2px|dashed|red-8</div>',
)}
<p><code>outline-offset</code> فاصله‌ی خط دور از کادر را تعیین می‌کند:</p>
{ex(
    '<div class="outline=3px|solid|blue-8 outline-offset=4px p=12px br=6px">outline-offset=4px</div>\n'
    '<div class="outline=3px|solid|green-8 outline-offset=-4px p=12px br=6px mt=14px">outline-offset=-4px</div>',
    '<div class="outline=3px|solid|blue-8 outline-offset=4px p=12px br=6px">outline-offset=4px</div>'
    '<div class="outline=3px|solid|green-8 outline-offset=-4px p=12px br=6px mt=14px">outline-offset=-4px</div>',
)}
{h2("styles", "نوع‌های خط")}
<p>مقادیر مجاز برای نوع خط: <code>solid</code>، <code>dashed</code>، <code>dotted</code>،
<code>double</code>، <code>groove</code>، <code>ridge</code>، <code>inset</code>،
<code>outset</code>، <code>none</code>، <code>hidden</code>.</p>
{ex(
    '<div class="border=3px|double|violet-10 p=10px mb=8px">double</div>\n'
    '<div class="border=3px|groove|green-10 p=10px mb=8px">groove</div>\n'
    '<div class="border=3px|ridge|orange-10 p=10px">ridge</div>',
    '<div class="border=3px|double|violet-10 p=10px mb=8px">double</div>'
    '<div class="border=3px|groove|green-10 p=10px mb=8px">groove</div>'
    '<div class="border=3px|ridge|orange-10 p=10px">ridge</div>',
)}
"""
    return {
        "slug": "borders",
        "title": "حاشیه و خط دور",
        "heading": "حاشیه و خط دور",
        "lead": "رنگ، ضخامت و نوع خط را با border و outline بسازید.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: shadows
# --------------------------------------------------------------------------
def page_shadows():
    body = f"""
{h2("forms", "سه شکل سایه")}
<p><code>sh</code> سه حالت دارد:</p>
{table(
    ["نوع مقدار", "رفتار", "مثال"],
    [
        ["یک رنگ", "سایه‌ی پیش‌فرض با همان رنگ", c("sh=slate-20")],
        ["یک طول", "همان مقدار به‌عنوان فاصله‌ی عمودی (Y)", c("sh=8px")],
        ["لیست با |", "کنترل کامل: x|y|blur|spread|color", c("sh=0|2px|4px|rgba(0,0,0,0.3)")],
    ],
)}
{h2("simple", "سایه‌ی ساده")}
{ex(
    '<div class="bg=#fff sh=slate-20 p=16px br=8px">sh=slate-20</div>\n'
    '<div class="bg=#fff sh=8px p=16px br=8px mt=16px">sh=8px</div>',
    '<div class="bg=#fff sh=slate-20 p=16px br=8px">sh=slate-20</div>'
    '<div class="bg=#fff sh=8px p=16px br=8px mt=16px">sh=8px</div>',
)}
{h2("compact", "سایه‌ی دقیق با لیست")}
<p>ترتیب مقادیر مثل CSS است: <code>offset-x | offset-y | blur | spread | color</code>.
آخرین مقدار می‌تواند نام رنگ پالت باشد. عددهای خالی واحد <code>px</code> می‌گیرند:</p>
{ex(
    '<div class="bg=#fff sh=0|2px|8px|rgba(0,0,0,0.15) p=16px br=8px">سایه‌ی نرم</div>\n'
    '<div class="bg=#fff sh=2px|2px|6px|2px|rgb(0,0,0) p=16px br=8px mt=16px">سایه‌ی پررنگ</div>\n'
    '<div class="bg=#fff sh=5px|4px|16px|1px|orange-13 p=16px br=8px mt=16px">سایه‌ی نارنجی</div>',
    '<div class="bg=#fff sh=0|2px|8px|rgba(0,0,0,0.15) p=16px br=8px">سایه‌ی نرم</div>'
    '<div class="bg=#fff sh=2px|2px|6px|2px|rgb(0,0,0) p=16px br=8px mt=16px">سایه‌ی پررنگ</div>'
    '<div class="bg=#fff sh=5px|4px|16px|1px|orange-13 p=16px br=8px mt=16px">سایه‌ی نارنجی</div>',
)}
{h2("multi", "چند سایه‌ی هم‌زمان")}
<p>CSS اجازه می‌دهد چند سایه را با کاما روی یک عنصر بگذارید. چون <code>|</code>
درون یک سایه فیلدها را جدا می‌کند و <code>,</code> با <code>rgb()</code> قاطی
می‌شود، QuickDesign لایه‌ها را با <code>;</code> از هم جدا می‌کند و خودش آن‌ها
را با کاما در خروجی می‌نویسد. این همان الگوی نئومورفیسم است: یک سایه‌ی تیره
پایین‌راست و یک هایلایت روشن بالا‌چپ:</p>
{ex(
    '<div class="bg=#e0e5ec br=16px p=24px t=#263447"\n'
    '     sh=7px|7px|14px|0|#c6cbd0;-7px|-7px|14px|0|#ffffff">نئومورفیسم</div>',
    '<div class="bg=#e0e5ec br=16px p=24px t=#263447 '
    'sh=7px|7px|14px|0|#c6cbd0;-7px|-7px|14px|0|#ffffff">نئومورفیسم</div>',
)}
{callout("tip", "همین شکل برای <code>text-shadow</code> هم کار می‌کند و برای <code>bg-gradient</code> چند لایه‌ی گرادیانت می‌سازد.")}
{h2("parts", "اجزای سایه")}
<p>CSS برای <code>box-shadow</code> و <code>text-shadow</code> longhand ندارد؛
QuickDesign هر جزء را جدا می‌دهد و همان سایه‌ی ترکیبی را دوباره می‌نویسد.
بنابراین ترتیب کلاس‌ها مهم نیست:</p>
{table(
    ["کلاس", "جزء"],
    [
        [c("sh-x=2px"), "فاصله‌ی افقی"],
        [c("sh-y=6px"), "فاصله‌ی عمودی"],
        [c("sh-blur=12px"), "میزان محو شدن"],
        [c("sh-spread=1px"), "گسترش"],
        [c("sh-color=line"), "رنگ سایه (توکن تم هم می‌گیرد)"],
        [c("t-shadow-x/y/blur/color"), "همان اجزا برای سایه‌ی متن"],
    ],
)}
{ex(
    '<div class="bg=#fff sh-x=0 sh-y=6px sh-blur=18px sh-color=slate-12 p=16px br=8px">سایه‌ی ترکیبی</div>\n'
    '<p class="t-size=22px t-weight=700 t-shadow-x=1px t-shadow-y=2px t-shadow-blur=3px t-shadow-color=slate-12 mt=16px mb=0">سایه‌ی متن</p>',
    '<div class="bg=#fff sh-x=0 sh-y=6px sh-blur=18px sh-color=slate-12 p=16px br=8px">سایه‌ی ترکیبی</div>'
    '<p class="t-size=22px t-weight=700 t-shadow-x=1px t-shadow-y=2px t-shadow-blur=3px t-shadow-color=slate-12 mt=16px mb=0">سایه‌ی متن</p>',
)}
{callout("warn", "این اجزا را با <code>sh=</code> یا <code>t-shadow=</code> روی همان عنصر ترکیب نکنید؛ شورت‌هند مستقیم مقدار نهایی را می‌نویسد و برنده می‌شود.")}
{h2("ring", "حلقه‌ی دور (ring)")}
<p>اگر blur و spread را طوری بدهید که سایه‌ی صاف دور عنصر بیفتد، یک «حلقه» می‌سازید:</p>
{ex(
    '<div class="bg=#fff sh=0|0|0|3px|blue-5 p=16px br=8px">sh=0|0|0|3px|blue-5</div>',
    '<div class="bg=#fff sh=0|0|0|3px|blue-5 p=16px br=8px">sh=0|0|0|3px|blue-5</div>',
)}
{h2("none", "حذف سایه")}
{ex(
    '<div class="bg=#fff sh=none border=1px p=16px br=8px">sh=none</div>',
    '<div class="bg=#fff sh=none border=1px p=16px br=8px">sh=none</div>',
)}
{callout("tip", "برای کارت‌ها یک سایه‌ی نرم و کم‌رنگ بهتر از سایه‌ی تیره است: <code>sh=0|2px|8px|rgba(0,0,0,0.12)</code>.")}
"""
    return {
        "slug": "shadows",
        "title": "سایه",
        "heading": "سایه",
        "lead": "از یک سایه‌ی ساده تا کنترل کامل box-shadow.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: gradients
# --------------------------------------------------------------------------
def page_gradients():
    def g(cls, label=""):
        return (
            f'<div class="{cls} h=96px br=10px flex=row-center-center '
            f't=#fff t-weight=700 t-shadow=0|1px|2px|rgba(0,0,0,0.35)">{label}</div>'
        )

    def tg(cls, label):
        return (
            '<div class="bg=slate-1 p=18px br=10px t-align=center">'
            f'<span class="{cls} t-size=44px t-weight=800">{label}</span></div>'
        )

    def bg(cls, label):
        return (
            f'<div class="{cls} bg=#fff br=14px p=18px t=slate-14">{label}</div>'
        )

    body = f"""
<p>گرادیانت یک گذار پیوسته بین چند رنگ است. QuickDesign سه کلاس برای آن دارد:
پس‌زمینه، متن و حاشیه. هر سه یک ساختار مشترک دارند و با پالت رنگ کار می‌کنند.</p>
{callout("info", "<strong>ساختار مشترک:</strong> ابتدا نوع گرادیانت، بعد جهت، بعد رنگ‌ها. بخش‌ها را با <code>|</code> جدا کنید. برای تعیین موقعیت یک رنگ از <code>موقعیت:رنگ</code> استفاده کنید.")}

{h2("classes", "سه کلاس گرادیانت")}
{table(
    ["کلاس", "چه چیزی را رنگ می‌کند", "مثال"],
    [
        [c("bg-gradient"), "پس‌زمینه", c("bg-gradient=linear|to-right|teal-4|teal-12")],
        [c("t-gradient"), "متن", c("t-gradient=linear|to-right|teal-4|teal-12")],
        [c("border-gradient"), "حاشیه", c("border-gradient=3px|linear|to-right|teal-4|teal-12")],
    ],
)}

{h2("syntax", "ساختار مقدار")}
{ex(
    "type|direction|stop:color|color|...",
    "<p style='margin:0;color:#495057'>نوع، جهت، و دست‌کم دو رنگ.</p>",
    lang="SYNTAX",
    plain=True,
)}
{table(
    ["بخش", "مثال", "توضیح"],
    [
        ["نوع", c("linear") + " / " + c("radial") + " / " + c("conic"), "نوع گرادیانت"],
        ["جهت", c("to-right") + " / " + c("45deg") + " / " + c("circle") + " / " + c("at-center"), "هر بخش غیررنگ و غیرموقعیت، جهت است"],
        ["رنگ", c("teal-4") + " / " + c("#0d6efd"), "نام پالت یا رنگ CSS"],
        ["موقعیت رنگ", c("0%:teal-4") + " / " + c("10px:red-5"), "موقعیت:رنگ"],
    ],
)}
{callout("warn", "برای رنگ خام همیشه <code>#</code> یا <code>rgb()</code> بنویسید. کلمه‌هایی مثل <code>white</code> در پالت نیستند و به‌عنوان جهت تفسیر می‌شوند؛ به‌جای آن از <code>#fff</code> یا <code>slate-1</code> استفاده کنید.")}

{h2("linear", "گرادیانت خطی")}
<p>ساده‌ترین حالت: یک جهت و دو رنگ.</p>
{ex(
    '<div class="bg-gradient=linear|to-right|teal-4|teal-12 h=96px br=10px"></div>',
    g("bg-gradient=linear|to-right|teal-4|teal-12", "to-right"),
)}
<p>جهت‌های مختلف:</p>
{ex(
    '<div class="bg-gradient=linear|to-bottom|blue-3|blue-12 h=96px br=10px"></div>\n'
    '<div class="bg-gradient=linear|to-bottom-right|pink-3|pink-12 h=96px br=10px mt=8px"></div>',
    g("bg-gradient=linear|to-bottom|blue-3|blue-12", "to-bottom")
    + g("bg-gradient=linear|to-bottom-right|pink-3|pink-12 mt=8px", "to-bottom-right"),
)}
<p>با زاویه:</p>
{ex(
    '<div class="bg-gradient=linear|45deg|orange-3|red-10 h=96px br=10px"></div>',
    g("bg-gradient=linear|45deg|orange-3|red-10", "45deg"),
)}
<p>بیش از دو رنگ:</p>
{ex(
    '<div class="bg-gradient=linear|to-right|red-5|yellow-5|green-5|blue-5 h=96px br=10px"></div>',
    g("bg-gradient=linear|to-right|red-5|yellow-5|green-5|blue-5", "چهار رنگ"),
)}
<p>موقعیت دقیق رنگ‌ها:</p>
{ex(
    '<div class="bg-gradient=linear|45deg|0%:teal-4|100%:teal-12 h=96px br=10px"></div>\n'
    '<div class="bg-gradient=linear|to-right|0%:red-5|50%:yellow-5|100%:blue-5 h=96px br=10px mt=8px"></div>',
    g("bg-gradient=linear|45deg|0%:teal-4|100%:teal-12", "0% → 100%")
    + g("bg-gradient=linear|to-right|0%:red-5|50%:yellow-5|100%:blue-5 mt=8px", "سه موقعیت"),
)}
<p>توقف سخت (دو نیمه‌ی کاملاً جدا):</p>
{ex(
    '<div class="bg-gradient=linear|to-right|0%:red-5|50%:red-5|50%:blue-5|100%:blue-5 h=96px br=10px"></div>',
    g("bg-gradient=linear|to-right|0%:red-5|50%:red-5|50%:blue-5|100%:blue-5", "توقف سخت"),
)}

{h2("radial", "گرادیانت شعاعی")}
<p>از یک نقطه به بیرون پخش می‌شود. شکل و موقعیت مرکز را می‌توانید تعیین کنید:</p>
{ex(
    '<div class="bg-gradient=radial|circle|at-center|orange-3|orange-13 h=96px br=10px"></div>\n'
    '<div class="bg-gradient=radial|ellipse|at-top|purple-3|purple-13 h=96px br=10px mt=8px"></div>',
    g("bg-gradient=radial|circle|at-center|orange-3|orange-13", "circle")
    + g("bg-gradient=radial|ellipse|at-top|purple-3|purple-13 mt=8px", "ellipse / at-top"),
)}
{ex(
    '<div class="bg-gradient=radial|circle|at-bottom-right|sky-2|navy-14 h=96px br=10px"></div>\n'
    '<div class="bg-gradient=radial|circle|at-center|0%:slate-1|70%:blue-8|100%:navy-16 h=96px br=10px mt=8px"></div>',
    g("bg-gradient=radial|circle|at-bottom-right|sky-2|navy-14", "at-bottom-right")
    + g("bg-gradient=radial|circle|at-center|0%:slate-1|70%:blue-8|100%:navy-16 mt=8px", "موقعیت رنگ"),
)}

{h2("conic", "گرادیانت مخروطی")}
<p>رنگ‌ها دور یک مرکز می‌چرخند؛ برای نمودار دایره‌ای و افکت‌های چرخشی عالی است:</p>
{ex(
    '<div class="bg-gradient=conic|from-45deg|at-center|red-5|yellow-5|blue-5 h=96px br=10px"></div>',
    g("bg-gradient=conic|from-45deg|at-center|red-5|yellow-5|blue-5", "from-45deg"),
)}
{ex(
    '<div class="bg-gradient=conic|from-0deg|at-center|0%:red-5|25%:yellow-5|50%:green-5|75%:blue-5|100%:red-5 h=140px br=999px"></div>',
    g("bg-gradient=conic|from-0deg|at-center|0%:red-5|25%:yellow-5|50%:green-5|75%:blue-5|100%:red-5 h=140px br=999px", "نمودار دایره‌ای"),
)}
{ex(
    '<div class="bg-gradient=conic|from-90deg|at-center|teal-4|teal-12|teal-4 h=140px br=999px"></div>',
    g("bg-gradient=conic|from-90deg|at-center|teal-4|teal-12|teal-4 h=140px br=999px", "from-90deg"),
)}

{h2("repeat", "گرادیانت تکرارشونده")}
<p>با <code>repeat-linear</code>، <code>repeat-radial</code> و <code>repeat-conic</code>
الگو تکرار می‌شود. برای راه‌راه‌شدن، موقعیت‌ها را دقیق بدهید:</p>
{ex(
    '<div class="bg-gradient=repeat-linear|to-right|0:teal-4|10px:teal-4|10px:teal-12|20px:teal-12 h=96px br=10px"></div>',
    g("bg-gradient=repeat-linear|to-right|0:teal-4|10px:teal-4|10px:teal-12|20px:teal-12", "راه‌راه"),
)}
{ex(
    '<div class="bg-gradient=repeat-radial|circle|at-center|0:blue-3|10px:blue-3|10px:blue-10|20px:blue-10 h=140px br=999px"></div>',
    g("bg-gradient=repeat-radial|circle|at-center|0:blue-3|10px:blue-3|10px:blue-10|20px:blue-10 h=140px br=999px", "حلقه‌ها"),
)}
{ex(
    '<div class="bg-gradient=repeat-conic|from-0deg|at-center|0:red-5|45deg:red-5|45deg:yellow-5|90deg:yellow-5|90deg:green-5|135deg:green-5|135deg:blue-5|180deg:blue-5|180deg:red-5 h=140px br=999px"></div>',
    g("bg-gradient=repeat-conic|from-0deg|at-center|0:red-5|45deg:red-5|45deg:yellow-5|90deg:yellow-5|90deg:green-5|135deg:green-5|135deg:blue-5|180deg:blue-5|180deg:red-5 h=140px br=999px", "فطیر مخروطی"),
)}

{h2("text", "متن گرادیانی")}
<p><code>t-gradient</code> گرادیانت را روی خودِ حروف می‌اندازد. متن باید
به‌اندازه‌ی کافی بزرگ و پررنگ باشد تا دیده شود:</p>
{ex(
    '<span class="t-gradient=linear|to-right|teal-4|teal-12 t-size=44px t-weight=800">QuickDesign</span>',
    tg("t-gradient=linear|to-right|teal-4|teal-12", "QuickDesign"),
)}
{ex(
    '<span class="t-gradient=linear|45deg|red-5|yellow-5|blue-5 t-size=44px t-weight=800">Gradient</span>',
    tg("t-gradient=linear|45deg|red-5|yellow-5|blue-5", "Gradient"),
)}
{ex(
    '<span class="t-gradient=radial|circle|at-center|orange-3|orange-13 t-size=44px t-weight=800">Radial Text</span>',
    tg("t-gradient=radial|circle|at-center|orange-3|orange-13", "Radial Text"),
)}
{ex(
    '<span class="t-gradient=conic|from-45deg|at-center|red-5|yellow-5|blue-5 t-size=44px t-weight=800">Conic Text</span>',
    tg("t-gradient=conic|from-45deg|at-center|red-5|yellow-5|blue-5", "Conic Text"),
)}

{h2("border", "حاشیه‌ی گرادیانی")}
<p>اول ضخامت حاشیه (اختیاری، پیش‌فرض <code>2px</code>)، بعد نوع و رنگ‌ها.
برای گوشه‌ی گرد، <code>br</code> بدهید:</p>
{ex(
    '<div class="border-gradient=3px|linear|to-right|teal-4|teal-12 br=14px p=18px bg=#fff">کارت با حاشیه‌ی گرادیانی</div>',
    bg("border-gradient=3px|linear|to-right|teal-4|teal-12", "کارت با حاشیه‌ی گرادیانی"),
)}
{ex(
    '<div class="border-gradient=4px|linear|45deg|red-5|yellow-5|blue-5 br=14px p=18px bg=#fff">حاشیه‌ی سه‌رنگ</div>',
    bg("border-gradient=4px|linear|45deg|red-5|yellow-5|blue-5", "حاشیه‌ی سه‌رنگ"),
)}
{ex(
    '<div class="border-gradient=2px|radial|circle|at-center|purple-3|purple-13 br=14px p=18px bg=#fff">حاشیه‌ی شعاعی</div>',
    bg("border-gradient=2px|radial|circle|at-center|purple-3|purple-13", "حاشیه‌ی شعاعی"),
)}
{ex(
    '<div class="border-gradient=5px|conic|from-45deg|at-center|red-5|yellow-5|blue-5 br=999px p=24px bg=#fff">دایره</div>',
    bg("border-gradient=5px|conic|from-45deg|at-center|red-5|yellow-5|blue-5 br=999px p=24px", "دایره"),
)}
{ex(
    '<div class="border-gradient=linear|to-right|teal-4|teal-12 br=14px p=18px bg=#fff">بدون ضخامت (پیش‌فرض 2px)</div>',
    bg("border-gradient=linear|to-right|teal-4|teal-12", "بدون ضخامت (پیش‌فرض 2px)"),
)}
{callout("warn", "<code>outline-gradient</code>، <code>shadow-gradient</code> و <code>text-shadow-gradient</code> وجود ندارند، چون CSS رنگ گرادیانی برای این ویژگی‌ها ندارد. اگر حاشیه‌ی گرادیانی می‌خواهید از <code>border-gradient</code> استفاده کنید.")}

{h2("combine", "ترکیب با بقیه‌ی کلاس‌ها")}
<p>گرادیانت را با گوشه‌ی گرد، سایه، فاصله و بقیه‌ی کلاس‌ها ترکیب کنید:</p>
{ex(
    '<div class="bg-gradient=linear|135deg|navy-16|navy-20 br=14px p=24px sh=0|10px|30px|rgba(0,0,0,0.25)">\n'
    '  <h3 class="t=#fff t-size=22px t-weight=700 m=0 mb=8px">کارت گرادیانی</h3>\n'
    '  <p class="t=slate-4 t-size=14px m=0">پس‌زمینه‌ی گرادیانی + گوشه‌ی گرد + سایه.</p>\n'
    '</div>',
    '<div class="bg-gradient=linear|135deg|navy-16|navy-20 br=14px p=24px sh=0|10px|30px|rgba(0,0,0,0.25)">'
    '<h3 class="t=#fff t-size=22px t-weight=700 m=0 mb=8px">کارت گرادیانی</h3>'
    '<p class="t=slate-4 t-size=14px m=0">پس‌زمینه‌ی گرادیانی + گوشه‌ی گرد + سایه.</p>'
    "</div>",
)}
{ex(
    '<button class="bg-gradient=linear|to-right|blue-6|violet-8 t=#fff border=none px=22px py=11px br=8px hover:bg-gradient=linear|to-right|violet-8|blue-6">دکمه‌ی گرادیانی</button>',
    '<button class="bg-gradient=linear|to-right|blue-6|violet-8 t=#fff border=none px=22px py=11px br=8px hover:bg-gradient=linear|to-right|violet-8|blue-6">دکمه‌ی گرادیانی</button>',
)}
{ex(
    '<div class="border-gradient=3px|linear|45deg|teal-4|violet-8 br=16px p=24px bg=slate-1 t-align=center">\n'
    '  <span class="t-gradient=linear|to-right|teal-8|violet-10 t-size=34px t-weight=800">QuickDesign</span>\n'
    '</div>',
    '<div class="border-gradient=3px|linear|45deg|teal-4|violet-8 br=16px p=24px bg=slate-1 t-align=center">'
    '<span class="t-gradient=linear|to-right|teal-8|violet-10 t-size=34px t-weight=800">QuickDesign</span>'
    "</div>",
)}

{h2("tips", "نکات")}
<ul>
  <li>گرادیانت به‌دست‌کم دو رنگ نیاز دارد.</li>
  <li>جهت‌ها با خط تیره نوشته می‌شوند و QuickDesign آن‌ها را به فاصله تبدیل می‌کند: <code>to-right</code> → <code>to right</code>.</li>
  <li>برای موقعیت رنگ از <code>0%:teal-4</code> یا <code>10px:red-5</code> استفاده کنید.</li>
  <li><code>t-gradient</code> در مرورگرهای مدرن کار می‌کند و به متن بزرگ‌تر بهتر می‌آید.</li>
  <li><code>border-gradient</code> با یک شبه‌عنصر ساخته می‌شود؛ برای گوشه‌ی گرد، <code>br</code> بدهید.</li>
</ul>
"""
    return {
        "slug": "gradient",
        "title": "گرادیانت",
        "heading": "گرادیانت",
        "lead": "پس‌زمینه، متن و حاشیه‌ی گرادیانی؛ خطی، شعاعی، مخروطی و تکرارشونده.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: lists
# --------------------------------------------------------------------------
def page_lists():
    def ul(cls, items):
        lis = "".join(f"<li>{item}</li>" for item in items)
        return f'<ul class="{cls} pl=20px m=0">{lis}</ul>'

    body = f"""
<p>کلاس‌های لیست ظاهر <code>ul</code> و <code>ol</code> را کنترل می‌کنند:
نوع نشانگر، موقعیت آن و حتی تصویر نشانگر.</p>

{h2("list", "شورتکات list")}
<p><code>list</code> یک شورتکات است و ترتیب بخش‌ها مهم نیست. QuickDesign خودش
تشخیص می‌دهد هر بخش چیست:</p>
{table(
    ["بخش", "چطور تشخیص داده می‌شود", "مثال"],
    [
        ["موقعیت", "مقدار <code>inside</code> یا <code>outside</code>", c("list=inside")],
        ["تصویر", "شروع با <code>url(</code> یا داشتن <code>/</code> یا <code>.</code>", c("list=star.svg")],
        ["نوع", "هر مقدار دیگر", c("list=disc")],
    ],
)}
{ex(
    '<ul class="list=disc|inside pl=20px m=0">\n'
    '  <li>آیتم اول</li>\n'
    '  <li>آیتم دوم</li>\n'
    '  <li>آیتم سوم</li>\n'
    '</ul>',
    ul("list=disc|inside", ["آیتم اول", "آیتم دوم", "آیتم سوم"]),
)}
{ex(
    '<ul class="list=square|inside pl=20px m=0">\n'
    '  <li>مربع</li>\n'
    '  <li>مربع</li>\n'
    '</ul>',
    ul("list=square|inside", ["مربع", "مربع"]),
)}
{ex(
    '<ul class="list=decimal|inside pl=20px m=0">\n'
    '  <li>اول</li>\n'
    '  <li>دوم</li>\n'
    '</ul>',
    ul("list=decimal|inside", ["اول", "دوم"]),
)}
{ex(
    '<ul class="list=star.svg|inside pl=20px m=0">\n'
    '  <li>نشانگر تصویری</li>\n'
    '  <li>نشانگر تصویری</li>\n'
    '</ul>',
    ul("list=star.svg|inside", ["نشانگر تصویری", "نشانگر تصویری"]),
)}

{h2("type", "نوع نشانگر (list-type)")}
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("list-type"), "list-style-type", c("list-type=square")],
    ],
)}
<p>مقدارهای پرکاربرد: <code>disc</code>، <code>circle</code>، <code>square</code>،
<code>decimal</code>، <code>lower-roman</code>، <code>upper-alpha</code> و <code>none</code>.</p>
{ex(
    '<ul class="list-type=circle pl=20px m=0">\n'
    '  <li>دایره</li>\n'
    '  <li>دایره</li>\n'
    '</ul>',
    ul("list-type=circle", ["دایره", "دایره"]),
)}
{ex(
    '<ul class="list-type=lower-roman pl=20px m=0">\n'
    '  <li>رومی</li>\n'
    '  <li>رومی</li>\n'
    '</ul>',
    ul("list-type=lower-roman", ["رومی", "رومی"]),
)}
{ex(
    '<ul class="list-type=none pl=20px m=0">\n'
    '  <li>بدون نشانگر</li>\n'
    '  <li>بدون نشانگر</li>\n'
    '</ul>',
    ul("list-type=none", ["بدون نشانگر", "بدون نشانگر"]),
)}

{h2("position", "موقعیت نشانگر (list-position)")}
<p><code>outside</code> (پیش‌فرض) نشانگر را بیرون از متن می‌گذارد و
<code>inside</code> آن را داخل کادر متن می‌آورد. تفاوت در خطوط دوم به بعد دیده می‌شود:</p>
{ex(
    '<ul class="list=disc|outside pl=20px m=0" style="max-width:280px">\n'
    '  <li>این یک آیتم طولانی است که به خط دوم می‌رود تا تفاوت موقعیت نشانگر دیده شود.</li>\n'
    '</ul>\n'
    '<ul class="list=disc|inside pl=20px m=0 mt=10px" style="max-width:280px">\n'
    '  <li>این یک آیتم طولانی است که به خط دوم می‌رود تا تفاوت موقعیت نشانگر دیده شود.</li>\n'
    '</ul>',
    '<ul class="list=disc|outside pl=20px m=0" style="max-width:280px">'
    '<li>این یک آیتم طولانی است که به خط دوم می‌رود تا تفاوت موقعیت نشانگر دیده شود.</li></ul>'
    '<ul class="list=disc|inside pl=20px m=0 mt=10px" style="max-width:280px">'
    '<li>این یک آیتم طولانی است که به خط دوم می‌رود تا تفاوت موقعیت نشانگر دیده شود.</li></ul>',
)}
<p>همین کار با کلاس مستقل <code>list-position</code> هم انجام می‌شود:</p>
{ex(
    '<ul class="list-type=square list-position=inside pl=20px m=0">\n'
    '  <li>مربع داخل متن</li>\n'
    '  <li>مربع داخل متن</li>\n'
    '</ul>',
    ul("list-type=square list-position=inside", ["مربع داخل متن", "مربع داخل متن"]),
)}

{h2("image", "تصویر نشانگر (list-img)")}
<p>اگر مسیر خالی بدهید، خودکار داخل <code>url(...)</code> قرار می‌گیرد.
مسیر نسبت به فایل CSS تولیدشده (پوشه‌ی <code>assets</code>) حساب می‌شود.</p>
{ex(
    '<ul class="list-img=star.svg pl=20px m=0">\n'
    '  <li>ستاره</li>\n'
    '  <li>ستاره</li>\n'
    '</ul>',
    ul("list-img=star.svg", ["ستاره", "ستاره"]),
)}
{ex(
    '<ul class="list-img=none pl=20px m=0">\n'
    '  <li>بدون تصویر</li>\n'
    '</ul>',
    ul("list-img=none", ["بدون تصویر"]),
)}
{callout("tip", "برای حذف کامل نشانگر از <code>list-type=none</code> یا <code>list=none</code> استفاده کنید.")}
"""
    return {
        "slug": "lists",
        "title": "لیست‌ها",
        "heading": "لیست‌ها",
        "lead": "نوع، موقعیت و تصویر نشانگر لیست‌ها.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: inheritance
# --------------------------------------------------------------------------
def page_inheritance():
    body = f"""
{h2("what", "ارث‌بری چیست؟")}
<p>در CSS بعضی ویژگی‌ها به‌طور طبیعی از والد به فرزند <strong>ارث می‌رسند</strong>
(مثل <code>color</code> و <code>font-size</code>) و بعضی نه (مثل <code>margin</code>،
<code>border</code> و <code>background-color</code>).</p>
<p>QuickDesign دو کلاس دارد که این رفتار را به‌صورت دستی کنترل می‌کند:</p>
<ul>
  <li><code>inherit=...</code> → مقدار ویژگی را <code>inherit</code> می‌کند؛ یعنی «همان مقدار والد».</li>
  <li><code>no-inherit=...</code> → مقدار ویژگی را <code>initial</code> می‌کند؛ یعنی «مقدار پیش‌فرض CSS».</li>
</ul>
{callout("info", "مقدار این دو کلاس، <strong>نام ویژگی‌های QuickDesign</strong> است، نه نام ویژگی CSS. مثلاً <code>t-color</code>، <code>bg</code>، <code>m</code>، <code>sh</code> و <code>border</code>. QuickDesign خودش نام ویژگی CSS هرکدام را پیدا می‌کند.")}
{h2("table", "فهرست")}
{table(
    ["کلاس", "نتیجه"],
    [
        [c("inherit=*") + " یا " + c("inherit=all"), c("all:inherit")],
        [c("no-inherit=*") + " یا " + c("no-inherit=all"), c("all:initial")],
        [c("inherit=t-color|bg|m|sh|border"), "همان ویژگی‌ها با مقدار <code>inherit</code>"],
        [c("no-inherit=bg|m"), "همان ویژگی‌ها با مقدار <code>initial</code>"],
    ],
)}
{h2("named", "حالت فهرستی (پیشنهادی)")}
<p>چند نام را با <code>|</code> جدا کنید تا فقط همان ویژگی‌ها ارث‌بری کنند.
در مثال زیر رنگ متن از والد به فرزند می‌رسد:</p>
{ex(
    '<div class="t=blue-12 t-size=20px bg=blue-1 p=14px br=8px">\n'
    '  <p class="m=0">این متن رنگ والد را دارد (ارث‌بری طبیعی).</p>\n'
    '  <p class="m=0 t=red-10 inherit=t-color">این یکی با inherit=t-color هم رنگ والد را می‌گیرد.</p>\n'
    '  <p class="m=0 t=red-10">این یکی بدون inherit قرمز می‌ماند.</p>\n'
    '</div>',
    '<div class="t=blue-12 t-size=20px bg=blue-1 p=14px br=8px">'
    '<p class="m=0">این متن رنگ والد را دارد (ارث‌بری طبیعی).</p>'
    '<p class="m=0 t=red-10 inherit=t-color">این یکی با inherit=t-color هم رنگ والد را می‌گیرد.</p>'
    '<p class="m=0 t=red-10">این یکی بدون inherit قرمز می‌ماند.</p>'
    "</div>",
)}
<p>پس‌زمینه هم می‌تواند ارث‌بری شود، هرچند در CSS به‌طور طبیعی ارث نمی‌رسد.
با <code>inherit=bg</code> فرزند همان پس‌زمینه‌ی والد را می‌گیرد:</p>
{ex(
    '<div class="bg=teal-4 p=14px br=8px">\n'
    '  <div class="inherit=bg p=10px br=6px">پس‌زمینه‌ی ارث‌بری‌شده</div>\n'
    '</div>',
    '<div class="bg=teal-4 p=14px br=8px">'
    '<div class="inherit=bg p=10px br=6px">پس‌زمینه‌ی ارث‌بری‌شده</div>'
    "</div>",
)}
{h2("reset", "برگرداندن به مقدار پیش‌فرض")}
<p><code>no-inherit</code> مقدار را به <code>initial</code> برمی‌گرداند. یعنی حتی اگر
ویژگی به‌طور طبیعی ارث می‌رسید، دیگر ارث نمی‌رسد:</p>
{ex(
    '<div class="t=blue-12 t-size=20px bg=slate-2 p=14px br=8px">\n'
    '  <p class="m=0">رنگ آبی از والد.</p>\n'
    '  <p class="m=0 no-inherit=t-color">این متن با no-inherit=t-color به مشکی پیش‌فرض برمی‌گردد.</p>\n'
    '</div>',
    '<div class="t=blue-12 t-size=20px bg=slate-2 p=14px br=8px">'
    '<p class="m=0">رنگ آبی از والد.</p>'
    '<p class="m=0 no-inherit=t-color">این متن با no-inherit=t-color به مشکی پیش‌فرض برمی‌گردد.</p>'
    "</div>",
)}
<p>همین کار برای پس‌زمینه و فاصله هم ممکن است:</p>
{ex(
    '<div class="bg=orange-2 p=14px br=8px">\n'
    '  <div class="bg=red-5 no-inherit=bg p=10px br=6px">no-inherit=bg پس‌زمینه را شفاف می‌کند</div>\n'
    '</div>',
    '<div class="bg=orange-2 p=14px br=8px">'
    '<div class="bg=red-5 no-inherit=bg p=10px br=6px">no-inherit=bg پس‌زمینه را شفاف می‌کند</div>'
    "</div>",
)}
{h2("all", "حالت همه‌چیز: * و all")}
<p>اگر <code>*</code> یا <code>all</code> بنویسید، به‌جای فهرست کردن نام‌ها از
شورت‌هند CSS یعنی <code>all</code> استفاده می‌شود. این کار روی <strong>همه‌ی</strong>
ویژگی‌ها اثر می‌گذارد:</p>
{ex(
    '<div class="t=purple-12 t-size=22px bg=purple-1 p=14px br=8px">\n'
    '  <span class="inherit=*">inherit=* همه‌چیز را از والد می‌گیرد</span>\n'
    '</div>',
    '<div class="t=purple-12 t-size=22px bg=purple-1 p=14px br=8px">'
    '<span class="inherit=*">inherit=* همه‌چیز را از والد می‌گیرد</span>'
    "</div>",
)}
{callout("warn", "<strong>احتیاط:</strong> <code>no-inherit=*</code> معادل <code>all:initial</code> است و <code>display</code> و بقیه‌ی ویژگی‌ها را هم بازنشانی می‌کند. اگر فقط می‌خواهید چند ویژگی را برگردانید، از حالت فهرستی مثل <code>no-inherit=bg|m</code> استفاده کنید.")}
{ex(
    '<div class="t=green-12 bg=green-1 p=14px br=8px">\n'
    '  <span class="t=green-12 bg=green-3 p=6px br=4px no-inherit=*">no-inherit=*</span>\n'
    '</div>',
    '<div class="t=green-12 bg=green-1 p=14px br=8px">'
    '<span class="t=green-12 bg=green-3 p=6px br=4px no-inherit=*">no-inherit=*</span>'
    "</div>",
)}
{h2("summary", "خلاصه")}
<ul>
  <li><code>inherit=...</code> مقدار ویژگی را از والد می‌گیرد.</li>
  <li><code>no-inherit=...</code> مقدار ویژگی را به پیش‌فرض CSS برمی‌گرداند.</li>
  <li>مقدار را با <code>|</code> جدا کنید؛ نام‌ها همان نام ویژگی‌های QuickDesign هستند.</li>
  <li><code>*</code> و <code>all</code> همه‌ی ویژگی‌ها را با شورت‌هند <code>all</code> تنظیم می‌کنند.</li>
</ul>
"""
    return {
        "slug": "inheritance",
        "title": "ارث‌بری",
        "heading": "ارث‌بری",
        "lead": "کنترل این‌که یک ویژگی از والد ارث برسد یا به مقدار پیش‌فرض برگردد.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: background images
# --------------------------------------------------------------------------
def page_bg_image():
    body = f"""
<p>شش کلاس برای کنترل تصویر پس‌زمینه داریم: آدرس تصویر، اندازه، موقعیت، تکرار،
چسبیدن و برش. این‌ها با هم یک پس‌زمینه‌ی کامل می‌سازند.</p>
{callout("info", "مسیر تصویر نسبت به فایل CSS تولیدشده (پوشه‌ی <code>assets</code>) حساب می‌شود. در این آموزش از <code>pattern.svg</code> استفاده می‌کنیم.")}

{h2("utilities", "کلاس‌های تصویر پس‌زمینه")}
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("bg-img-url"), "background-image", c("bg-img-url=pattern.svg")],
        [c("bg-img-size"), "background-size", c("bg-img-size=cover")],
        [c("bg-img-pos"), "background-position", c("bg-img-pos=center")],
        [c("bg-img-repeat"), "background-repeat", c("bg-img-repeat=no-repeat")],
        [c("bg-img-attach"), "background-attachment", c("bg-img-attach=fixed")],
        [c("bg-img-clip"), "background-clip", c("bg-img-clip=content-box")],
    ],
)}

{h2("url", "آدرس تصویر (bg-img-url)")}
<p>اگر مسیر خالی بدهید، خودکار داخل <code>url(...)</code> قرار می‌گیرد.
<code>none</code> هم تصویر را حذف می‌کند:</p>
{ex(
    '<div class="bg-img-url=pattern.svg w=260px h=150px br=10px"></div>',
    '<div class="bg-img-url=pattern.svg w=260px h=150px br=10px"></div>',
)}
{ex(
    '<div class="bg-img-url=url(pattern.svg) w=260px h=150px br=10px"></div>',
    '<div class="bg-img-url=url(pattern.svg) w=260px h=150px br=10px"></div>',
)}

{h2("size", "اندازه (bg-img-size)")}
<p><code>cover</code> کل کادر را پر می‌کند، <code>contain</code> کل تصویر را
داخل کادر جا می‌دهد و یک طول مثل <code>60px</code> هم پذیرفته می‌شود:</p>
{ex(
    '<div class="bg-img-url=pattern.svg bg-img-size=cover bg-img-repeat=no-repeat w=200px h=120px br=8px"></div>\n'
    '<div class="bg-img-url=pattern.svg bg-img-size=contain bg-img-repeat=no-repeat w=200px h=120px br=8px bg=slate-2"></div>',
    '<div class="d=flex flex-wrap=wrap flex-gap=12px">'
    '<div class="bg-img-url=pattern.svg bg-img-size=cover bg-img-repeat=no-repeat w=200px h=120px br=8px"></div>'
    '<div class="bg-img-url=pattern.svg bg-img-size=contain bg-img-repeat=no-repeat w=200px h=120px br=8px bg=slate-2"></div>'
    "</div>",
)}

{h2("pos", "موقعیت (bg-img-pos)")}
<p>مقدارهای ساده مثل <code>center</code>، <code>top</code>، <code>left</code>
یا یک درصد/طول:</p>
{ex(
    '<div class="bg-img-url=pattern.svg bg-img-size=60px bg-img-repeat=no-repeat bg-img-pos=center w=110px h=90px br=8px bg=slate-2"></div>\n'
    '<div class="bg-img-url=pattern.svg bg-img-size=60px bg-img-repeat=no-repeat bg-img-pos=top w=110px h=90px br=8px bg=slate-2"></div>\n'
    '<div class="bg-img-url=pattern.svg bg-img-size=60px bg-img-repeat=no-repeat bg-img-pos=left w=110px h=90px br=8px bg=slate-2"></div>\n'
    '<div class="bg-img-url=pattern.svg bg-img-size=60px bg-img-repeat=no-repeat bg-img-pos=20% w=110px h=90px br=8px bg=slate-2"></div>',
    '<div class="d=flex flex-wrap=wrap flex-gap=10px">'
    '<div class="bg-img-url=pattern.svg bg-img-size=60px bg-img-repeat=no-repeat bg-img-pos=center w=110px h=90px br=8px bg=slate-2"></div>'
    '<div class="bg-img-url=pattern.svg bg-img-size=60px bg-img-repeat=no-repeat bg-img-pos=top w=110px h=90px br=8px bg=slate-2"></div>'
    '<div class="bg-img-url=pattern.svg bg-img-size=60px bg-img-repeat=no-repeat bg-img-pos=left w=110px h=90px br=8px bg=slate-2"></div>'
    '<div class="bg-img-url=pattern.svg bg-img-size=60px bg-img-repeat=no-repeat bg-img-pos=20% w=110px h=90px br=8px bg=slate-2"></div>'
    "</div>",
)}

{h2("repeat", "تکرار (bg-img-repeat)")}
{table(
    ["مقدار", "نتیجه"],
    [
        [c("no-repeat"), "بدون تکرار"],
        [c("repeat"), "تکرار در هر دو جهت"],
        [c("repeat-x"), "تکرار افقی"],
        [c("repeat-y"), "تکرار عمودی"],
        [c("space"), "فاصله بین تکرارها"],
        [c("round"), "کشیدن تصویر تا تکرار کامل"],
    ],
)}
{ex(
    '<div class="bg-img-url=pattern.svg bg-img-size=40px bg-img-repeat=no-repeat w=110px h=90px br=8px bg=slate-2"></div>\n'
    '<div class="bg-img-url=pattern.svg bg-img-size=40px bg-img-repeat=repeat w=110px h=90px br=8px bg=slate-2"></div>\n'
    '<div class="bg-img-url=pattern.svg bg-img-size=40px bg-img-repeat=repeat-x w=110px h=90px br=8px bg=slate-2"></div>\n'
    '<div class="bg-img-url=pattern.svg bg-img-size=40px bg-img-repeat=repeat-y w=110px h=90px br=8px bg=slate-2"></div>',
    '<div class="d=flex flex-wrap=wrap flex-gap=10px">'
    '<div class="bg-img-url=pattern.svg bg-img-size=40px bg-img-repeat=no-repeat w=110px h=90px br=8px bg=slate-2"></div>'
    '<div class="bg-img-url=pattern.svg bg-img-size=40px bg-img-repeat=repeat w=110px h=90px br=8px bg=slate-2"></div>'
    '<div class="bg-img-url=pattern.svg bg-img-size=40px bg-img-repeat=repeat-x w=110px h=90px br=8px bg=slate-2"></div>'
    '<div class="bg-img-url=pattern.svg bg-img-size=40px bg-img-repeat=repeat-y w=110px h=90px br=8px bg=slate-2"></div>'
    "</div>",
)}

{h2("attach", "چسبیدن (bg-img-attach)")}
<p><code>scroll</code> (پیش‌فرض)، <code>fixed</code> و <code>local</code>.
تفاوت <code>fixed</code> وقتی دیده می‌شود که صفحه اسکرول شود:</p>
{ex(
    '<div class="bg-img-url=pattern.svg bg-img-size=cover bg-img-attach=fixed w=100% h=140px br=10px"></div>',
    '<div class="bg-img-url=pattern.svg bg-img-size=cover bg-img-attach=fixed w=100% h=140px br=10px"></div>',
)}

{h2("clip", "برش (bg-img-clip)")}
<p><code>border-box</code>، <code>padding-box</code>، <code>content-box</code> و
<code>text</code>. برای دیدن تفاوت، حاشیه و فاصله‌ی داخلی اضافه کرده‌ایم:</p>
{ex(
    '<div class="bg-img-url=pattern.svg bg-img-size=cover bg-img-clip=content-box border=10px|solid|slate-3 p=16px w=200px h=140px br=8px"></div>\n'
    '<div class="bg-img-url=pattern.svg bg-img-size=cover bg-img-clip=padding-box border=10px|solid|slate-3 p=16px w=200px h=140px br=8px"></div>',
    '<div class="d=flex flex-wrap=wrap flex-gap=12px">'
    '<div class="bg-img-url=pattern.svg bg-img-size=cover bg-img-clip=content-box border=10px|solid|slate-3 p=16px w=200px h=140px br=8px"></div>'
    '<div class="bg-img-url=pattern.svg bg-img-size=cover bg-img-clip=padding-box border=10px|solid|slate-3 p=16px w=200px h=140px br=8px"></div>'
    "</div>",
)}
<p>با <code>text</code> تصویر داخل حروف می‌افتد:</p>
{ex(
    '<span class="bg-img-url=pattern.svg bg-img-size=cover bg-img-clip=text t-color=transparent t-size=48px t-weight=800">QuickDesign</span>',
    '<span class="bg-img-url=pattern.svg bg-img-size=cover bg-img-clip=text t-color=transparent t-size=48px t-weight=800">QuickDesign</span>',
)}

{h2("combine", "ترکیب کامل")}
{ex(
    '<div class="bg-img-url=pattern.svg bg-img-size=cover bg-img-pos=center bg-img-repeat=no-repeat w=100% h=180px br=14px d=flex flex-items=center flex-justify=center">\n'
    '  <span class="t=#fff t-size=26px t-weight=800 t-shadow=0|2px|6px|rgba(0,0,0,0.5)">پس‌زمینه‌ی تصویری</span>\n'
    '</div>',
    '<div class="bg-img-url=pattern.svg bg-img-size=cover bg-img-pos=center bg-img-repeat=no-repeat w=100% h=180px br=14px d=flex flex-items=center flex-justify=center">'
    '<span class="t=#fff t-size=26px t-weight=800 t-shadow=0|2px|6px|rgba(0,0,0,0.5)">پس‌زمینه‌ی تصویری</span>'
    "</div>",
)}
"""
    return {
        "slug": "bg-image",
        "title": "تصویر پس‌زمینه",
        "heading": "تصویر پس‌زمینه",
        "lead": "آدرس، اندازه، موقعیت، تکرار، چسبیدن و برش تصویر پس‌زمینه.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: filters
# --------------------------------------------------------------------------
def page_filters():
    def fbox(cls, label):
        return (
            '<div class="w=120px h=90px br=10px bg-gradient=linear|135deg|blue-5|violet-8 '
            f'd=flex flex-items=center flex-justify=center t=#fff t-weight=700 {cls}">{label}</div>'
        )

    def row(*boxes):
        return '<div class="d=flex flex-wrap=wrap flex-gap=14px">' + "".join(boxes) + "</div>"

    body = f"""
<p>فیلترها ظاهر عنصر را بدون تغییر ساختارش عوض می‌کنند: تار کردن، روشن/تیره کردن،
سیاه‌وسفید کردن و... . دو کلاس داریم: فیلتر روی خود عنصر و فیلتر روی پس‌زمینه‌ی پشت آن.</p>

{h2("classes", "دو کلاس فیلتر")}
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("filter"), "filter", c("filter=blur-4px")],
        [c("backdrop-filter"), "backdrop-filter", c("backdrop-filter=blur-8px")],
    ],
)}
{callout("info", "<strong>سینتکس:</strong> <code>name-value|name-value</code>. مثلاً <code>blur-4px|brightness-1.2</code>. اگر فقط نام تابع را بنویسید، مقدار <code>1</code> می‌گیرد: <code>grayscale</code> → <code>grayscale(1)</code>.")}

{h2("functions", "تابع‌های پرکاربرد")}
{table(
    ["تابع", "مثال"],
    [
        ["blur", c("filter=blur-4px")],
        ["brightness", c("filter=brightness-1.2")],
        ["contrast", c("filter=contrast-1.5")],
        ["grayscale", c("filter=grayscale")],
        ["sepia", c("filter=sepia")],
        ["hue-rotate", c("filter=hue-rotate-90deg")],
        ["invert", c("filter=invert")],
        ["opacity", c("filter=opacity-0.5")],
        ["saturate", c("filter=saturate-2")],
        ["drop-shadow", c("filter=drop-shadow-2px-2px-4px-#000")],
    ],
)}

{h2("examples", "مثال‌ها")}
<p>تار کردن:</p>
{ex(
    '<div class="filter=blur-0 ...">blur-0</div>\n'
    '<div class="filter=blur-2px ...">blur-2px</div>\n'
    '<div class="filter=blur-5px ...">blur-5px</div>',
    row(fbox("filter=blur-0", "blur-0"), fbox("filter=blur-2px", "blur-2px"), fbox("filter=blur-5px", "blur-5px")),
)}
<p>روشنایی:</p>
{ex(
    '<div class="filter=brightness-0.6 ...">0.6</div>\n'
    '<div class="filter=brightness-1.2 ...">1.2</div>\n'
    '<div class="filter=brightness-1.6 ...">1.6</div>',
    row(fbox("filter=brightness-0.6", "0.6"), fbox("filter=brightness-1.2", "1.2"), fbox("filter=brightness-1.6", "1.6")),
)}
<p>کنتراست:</p>
{ex(
    '<div class="filter=contrast-0.6 ...">0.6</div>\n'
    '<div class="filter=contrast-1.5 ...">1.5</div>',
    row(fbox("filter=contrast-0.6", "0.6"), fbox("filter=contrast-1.5", "1.5")),
)}
<p>سیاه‌وسفید و قهوه‌ای:</p>
{ex(
    '<div class="filter=grayscale ...">grayscale</div>\n'
    '<div class="filter=grayscale-0.5 ...">grayscale-0.5</div>\n'
    '<div class="filter=sepia ...">sepia</div>',
    row(fbox("filter=grayscale", "grayscale"), fbox("filter=grayscale-0.5", "grayscale-0.5"), fbox("filter=sepia", "sepia")),
)}
<p>چرخش رنگ:</p>
{ex(
    '<div class="filter=hue-rotate-45deg ...">45</div>\n'
    '<div class="filter=hue-rotate-90deg ...">90</div>\n'
    '<div class="filter=hue-rotate--45 ...">-45</div>\n'
    '<div class="filter=hue-rotate-180deg ...">180</div>',
    row(fbox("filter=hue-rotate-45deg", "45"), fbox("filter=hue-rotate-90deg", "90"), fbox("filter=hue-rotate--45", "-45"), fbox("filter=hue-rotate-180deg", "180")),
)}
{callout("info", "عدد خالی خودکار به <code>deg</code> تبدیل می‌شود: <code>filter=hue-rotate-90</code> → <code>hue-rotate(90deg)</code> و <code>filter=hue-rotate--45</code> → <code>hue-rotate(-45deg)</code>. فرم تابعی <code>filter=hue-rotate(90deg)</code> هم پذیرفته می‌شود.")}
<p>معکوس و اشباع:</p>
{ex(
    '<div class="filter=invert ...">invert</div>\n'
    '<div class="filter=invert-0.6 ...">invert-0.6</div>\n'
    '<div class="filter=saturate-2 ...">saturate-2</div>\n'
    '<div class="filter=saturate-0.3 ...">saturate-0.3</div>',
    row(fbox("filter=invert", "invert"), fbox("filter=invert-0.6", "invert-0.6"), fbox("filter=saturate-2", "saturate-2"), fbox("filter=saturate-0.3", "saturate-0.3")),
)}

{h2("multi", "ترکیب فیلترها")}
{ex(
    '<div class="filter=blur-2px|brightness-1.2|saturate-1.3 ...">ترکیب</div>',
    row(fbox("filter=blur-2px|brightness-1.2|saturate-1.3", "ترکیب")),
)}

{h2("drop", "سایه‌ی افتاده (drop-shadow)")}
{ex(
    '<div class="bg=#fff w=110px h=80px br=10px filter=drop-shadow-2px-2px-4px-#000 d=flex flex-items=center flex-justify=center t=slate-14">drop-shadow</div>',
    '<div class="bg=#fff w=110px h=80px br=10px filter=drop-shadow-2px-2px-4px-#000 d=flex flex-items=center flex-justify=center t=slate-14">drop-shadow</div>',
)}
{callout("warn", "در <code>drop-shadow</code> رنگ را با <code>#</code> بنویسید. فرم <code>rgba(...)</code> داخل سینتکس compact به‌درستی تبدیل نمی‌شود.")}

{h2("backdrop", "فیلتر پس‌زمینه (backdrop-filter)")}
<p><code>backdrop-filter</code> چیزی را که پشت عنصر است تار یا تغییر می‌دهد.
برای دیدنش، یک کارت نیمه‌شفاف روی تصویر گذاشته‌ایم:</p>
{ex(
    '<div class="bg-img-url=pattern.svg bg-img-size=cover bg-img-pos=center p=24px br=14px">\n'
    '  <div class="bg=rgba(255,255,255,0.2) backdrop-filter=blur-8px p=20px br=10px t=#fff t-weight=700">شیشه‌ی مات</div>\n'
    '</div>',
    '<div class="bg-img-url=pattern.svg bg-img-size=cover bg-img-pos=center p=24px br=14px">'
    '<div class="bg=rgba(255,255,255,0.2) backdrop-filter=blur-8px p=20px br=10px t=#fff t-weight=700">شیشه‌ی مات</div>'
    "</div>",
)}
{ex(
    '<div class="bg-img-url=pattern.svg bg-img-size=cover bg-img-pos=center p=24px br=14px mt=12px">\n'
    '  <div class="bg=rgba(255,255,255,0.15) backdrop-filter=blur-4px|brightness-0.8|saturate-1.5 p=20px br=10px t=#fff t-weight=700">ترکیب backdrop</div>\n'
    '</div>',
    '<div class="bg-img-url=pattern.svg bg-img-size=cover bg-img-pos=center p=24px br=14px mt=12px">'
    '<div class="bg=rgba(255,255,255,0.15) backdrop-filter=blur-4px|brightness-0.8|saturate-1.5 p=20px br=10px t=#fff t-weight=700">ترکیب backdrop</div>'
    "</div>",
)}

{h2("hover", "فیلتر در hover")}
{ex(
    '<div class="bg-gradient=linear|135deg|blue-5|violet-8 t=#fff p=18px br=10px filter=grayscale hover:filter=grayscale-0 cursor=pointer">روی من برو</div>',
    '<div class="bg-gradient=linear|135deg|blue-5|violet-8 t=#fff p=18px br=10px filter=grayscale hover:filter=grayscale-0 cursor=pointer">روی من برو</div>',
)}

{h2("none", "حذف فیلتر")}
{ex(
    '<div class="bg-gradient=linear|135deg|blue-5|violet-8 t=#fff p=18px br=10px filter=none">filter=none</div>',
    '<div class="bg-gradient=linear|135deg|blue-5|violet-8 t=#fff p=18px br=10px filter=none">filter=none</div>',
)}
"""
    return {
        "slug": "filters",
        "title": "فیلترها",
        "heading": "فیلترها",
        "lead": "تار کردن، روشن/تیره کردن، سیاه‌وسفید کردن و فیلتر پس‌زمینه.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: transforms
# --------------------------------------------------------------------------
def page_transforms():
    def tbox(cls, label=""):
        return (
            '<div class="w=90px h=70px br=8px bg=blue-4 d=flex flex-items=center '
            f'flex-justify=center t=#fff t-weight=700 {cls}">{label}</div>'
        )

    def row(*boxes):
        return '<div class="d=flex flex-wrap=wrap flex-gap=16px">' + "".join(boxes) + "</div>"

    body = f"""
<p>تبدیل‌ها ظاهر عنصر را عوض می‌کنند بدون اینکه جای واقعی‌اش در چیدمان تغییر کند:
چرخش، بزرگ‌نمایی، جابه‌جایی و کج‌شدن.</p>
{callout("info", "<code>rotate</code>، <code>scale</code> و <code>translate</code> از ویژگی‌های مستقل CSS استفاده می‌کنند و با هم ترکیب می‌شوند. <code>skew</code> از <code>transform</code> استفاده می‌کند. برای چرخش سه‌بعدی، روی والد <code>perspective</code> بگذارید.")}

{h2("rotate", "چرخش (rotate)")}
<p>عدد خالی خودکار به <code>deg</code> تبدیل می‌شود:</p>
{ex(
    '<div class="rotate=0 ...">0</div>\n'
    '<div class="rotate=15 ...">15</div>\n'
    '<div class="rotate=45 ...">45</div>\n'
    '<div class="rotate=-30 ...">-30</div>',
    row(
        tbox("rotate=0", "0"),
        tbox("rotate=15", "15"),
        tbox("rotate=45", "45"),
        tbox("rotate=-30", "-30"),
    ),
)}
<p>با واحدهای دیگر هم می‌شود:</p>
{ex(
    '<div class="rotate=0.25turn ...">0.25turn</div>',
    row(tbox("rotate=0.25turn", "0.25turn")),
)}
{h2("rotate3d", "چرخش سه‌بعدی (rotate-x، rotate-y، rotate-z)")}
<p>سه کلاس جدا برای چرخش حول محورهای X، Y و Z. برای دیدن چرخش X و Y،
روی والد <code>perspective</code> بگذارید:</p>
{ex(
    '<div class="d=flex flex-gap=20px perspective=500px">\n'
    '  <div class="rotate-x=45 ...">x</div>\n'
    '  <div class="rotate-y=45 ...">y</div>\n'
    '  <div class="rotate-z=45 ...">z</div>\n'
    '</div>',
    '<div class="d=flex flex-wrap=wrap flex-gap=20px perspective=500px">'
    + tbox("rotate-x=45", "x")
    + tbox("rotate-y=45", "y")
    + tbox("rotate-z=45", "z")
    + "</div>",
)}
{ex(
    '<div class="d=flex flex-gap=20px perspective=500px">\n'
    '  <div class="rotate-x=-30 ...">x -30</div>\n'
    '  <div class="rotate-y=60 ...">y 60</div>\n'
    '  <div class="rotate-z=-45 ...">z -45</div>\n'
    '</div>',
    '<div class="d=flex flex-wrap=wrap flex-gap=20px perspective=500px">'
    + tbox("rotate-x=-30", "x -30")
    + tbox("rotate-y=60", "y 60")
    + tbox("rotate-z=-45", "z -45")
    + "</div>",
)}
<p>شورت‌هند <code>rotate=axis|angle</code> همین کار را با یک کلاس انجام می‌دهد
(<code>axis</code> یکی از <code>x</code>، <code>y</code> یا <code>z</code> است).
فرم کامل <code>rotate=x|y|z|angle</code> هم پذیرفته می‌شود:</p>
{ex(
    '<div class="d=flex flex-gap=20px perspective=500px">\n'
    '  <div class="rotate=x|45 ...">x|45</div>\n'
    '  <div class="rotate=y|45 ...">y|45</div>\n'
    '  <div class="rotate=z|45 ...">z|45</div>\n'
    '</div>',
    '<div class="d=flex flex-wrap=wrap flex-gap=20px perspective=500px">'
    + tbox("rotate=x|45", "x|45")
    + tbox("rotate=y|45", "y|45")
    + tbox("rotate=z|45", "z|45")
    + "</div>",
)}

{h2("scale", "بزرگ‌نمایی (scale)")}
<p>یک مقدار برای هر دو محور، یا فرم <code>x|y</code>:</p>
{ex(
    '<div class="scale=1 ...">1</div>\n'
    '<div class="scale=1.2 ...">1.2</div>\n'
    '<div class="scale=0.8 ...">0.8</div>\n'
    '<div class="scale=1.3|0.7 ...">1.3|0.7</div>',
    row(
        tbox("scale=1", "1"),
        tbox("scale=1.2", "1.2"),
        tbox("scale=0.8", "0.8"),
        tbox("scale=1.3|0.7", "1.3|0.7"),
    ),
)}

{h2("zoom", "بزرگ‌نمایی واقعی (zoom)")}
<p><code>zoom</code> بزرگ‌نمایی واقعی عنصر را کنترل می‌کند. برخلاف
<code>scale</code> که فقط ظاهر را با <code>transform</code> تغییر می‌دهد،
<code>zoom</code> اندازه‌ی واقعی عنصر را عوض می‌کند و مرورگر چیدمان را
دوباره محاسبه می‌کند. یعنی عنصر فضای بیشتری (یا کمتری) در صفحه اشغال
می‌کند و عناصر کناری‌اش جابه‌جا می‌شوند.</p>

<p>مقدار می‌تواند عدد خالی، درصد یا <code>normal</code> باشد:</p>
{table(
    ["مقدار", "معنی"],
    [
        [c("zoom=1"), "اندازه‌ی عادی (۱۰۰٪)"],
        [c("zoom=1.2"), "۲۰٪ بزرگ‌تر از اندازه‌ی واقعی"],
        [c("zoom=0.8"), "۲۰٪ کوچک‌تر از اندازه‌ی واقعی"],
        [c("zoom=120%"), "معادل درصدی <code>zoom=1.2</code>"],
        [c("zoom=normal"), "معادل <code>1</code> (اندازه‌ی عادی)"],
    ],
)}

<h3 id="zoom-behavior">رفتار دقیق</h3>
<ul>
  <li><strong>روی چیدمان اثر دارد:</strong> عرض و ارتفاع واقعی عنصر تغییر
  می‌کند، عناصر کناری جابه‌جا می‌شوند و نوار اسکرول هم ممکن است عوض شود.</li>
  <li><strong>محتوای داخل را هم بزرگ می‌کند:</strong> متن، فرزندان، پدینگ،
  بوردر و فاصله‌های داخلی همگی متناسب با <code>zoom</code> مقیاس می‌شوند.</li>
  <li><strong>ارث‌بری ندارد:</strong> خود ویژگی <code>zoom</code> به فرزند
  ارث نمی‌رسد، اما چون عنصر والد بزرگ‌نمایی می‌شود، محتوای داخلش هم بزرگ
  دیده می‌شود. اگر روی فرزند هم <code>zoom</code> بگذارید، مقیاس‌ها روی هم
  اعمال می‌شوند (مثلاً والد <code>zoom=2</code> و فرزند <code>zoom=2</code>
  یعنی ۴ برابر).</li>
  <li><strong>با واریانت‌ها کار می‌کند:</strong> مثل
  <code>hover:zoom=1.05</code> یا <code>md:zoom=1.2</code>.</li>
  <li><strong>با <code>response-scale</code>:</strong> عدد خالی و درصد
  دست‌نخورده می‌مانند؛ <code>response-scale</code> فقط طول‌های
  <code>px</code>/<code>rem</code> را مقیاس می‌کند.</li>
</ul>

<p>نمونه‌ها:</p>
{ex(
    '<div class="zoom=1.2 ...">zoom=1.2</div>\n'
    '<div class="zoom=0.8 ...">zoom=0.8</div>\n'
    '<div class="zoom=90% ...">zoom=90%</div>',
    row(
        tbox("zoom=1.2", "zoom=1.2"),
        tbox("zoom=0.8", "zoom=0.8"),
        tbox("zoom=90%", "zoom=90%"),
    ),
)}

<h3 id="zoom-vs-scale">تفاوت <code>zoom</code> و <code>scale</code></h3>
{table(
    ["ویژگی", "zoom", "scale"],
    [
        ["روی چیدمان", "اثر دارد؛ عناصر جابه‌جا می‌شوند", "اثر ندارد؛ جای عنصر ثابت است"],
        ["فضای اشغال‌شده", "واقعاً تغییر می‌کند", "تغییر نمی‌کند"],
        ["احتمال هم‌پوشانی", "کم", "زیاد (عنصر روی بقیه می‌افتد)"],
        ["کیفیت متن", "متن در اندازه‌ی جدید رندر می‌شود", "ممکن است در مقیاس‌های غیرصحیح تار شود"],
        ["کاربرد", "کوچک/بزرگ کردن واقعی کارت، فرم، بخشی از صفحه", "افکت بصری، انیمیشن hover"],
    ],
)}
{callout("info", "اگر می‌خواهید فقط ظاهر بزرگ شود و چیدمان به‌هم نریزد از <code>scale</code> استفاده کنید؛ اگر می‌خواهید عنصر واقعاً فضای بیشتری بگیرد از <code>zoom</code>.")}

{h2("zoom-support", "پشتیبانی مرورگرها (zoom)")}
<p><code>zoom</code> امروز در همه‌ی مرورگرهای مدرن پشتیبانی می‌شود و در
ماژول استاندارد <strong>CSS Viewport Module Level 1</strong> تعریف شده است.
با این حال، فایرفاکس تا نسخه‌ی نسبتاً جدیدی آن را پشتیبانی نمی‌کرد:</p>
{table(
    ["مرورگر", "از نسخه", "توضیح"],
    [
        ["Chrome", "1", "بدون پیشوند"],
        ["Edge (Chromium)", "79", "بدون پیشوند"],
        ["Safari", "3.1", "نسخه‌های قدیمی با پیشوند <code>-webkit-zoom</code>؛ نسخه‌های جدید بدون پیشوند"],
        ["Firefox", "126 (مه 2024)", "قبل از ۱۲۶ کاملاً نادیده گرفته می‌شود"],
        ["Opera", "15", "بر پایه‌ی Chromium"],
        ["Internet Explorer", "5.5", "پشتیبانی قدیمی"],
    ],
)}
{callout("warn", "در Firefox نسخه‌ی ۱۲۶ و قبل‌تر <code>zoom</code> پشتیبانی نمی‌شود و مرورگر آن را نادیده می‌گیرد. اگر باید در این نسخه‌ها هم بزرگ‌نمایی داشته باشید، از <code>scale</code> استفاده کنید یا با <code>@supports (zoom: 1)</code> پشتیبانی را بررسی کنید.")}

{h2("translate", "جابه‌جایی (translate)")}
<p>فرم <code>x|y</code>؛ واحد لازم است:</p>
{ex(
    '<div class="translate=20px|0 ...">20px|0</div>\n'
    '<div class="translate=0|15px ...">0|15px</div>\n'
    '<div class="translate=-20px|10px ...">-20px|10px</div>',
    row(
        tbox("translate=20px|0", "20px|0"),
        tbox("translate=0|15px", "0|15px"),
        tbox("translate=-20px|10px", "-20px|10px"),
    ),
)}

{h2("skew", "کج‌شدن (skew)")}
<p>عدد خالی به <code>deg</code> تبدیل می‌شود؛ فرم <code>x|y</code> هم پشتیبانی می‌شود:</p>
{ex(
    '<div class="skew=10 ...">10</div>\n'
    '<div class="skew=10|5 ...">10|5</div>\n'
    '<div class="skew=-15|0 ...">-15|0</div>',
    row(
        tbox("skew=10", "10"),
        tbox("skew=10|5", "10|5"),
        tbox("skew=-15|0", "-15|0"),
    ),
)}

{h2("origin", "مرکز تبدیل (origin)")}
<p><code>origin</code> نقطه‌ای را تعیین می‌کند که تبدیل حول آن انجام می‌شود.
یک مقدار می‌گیرد: <code>center</code>، <code>left</code>، <code>right</code>،
<code>top</code>، <code>bottom</code>، یا یک درصد/طول.</p>
{ex(
    '<div class="rotate=20 origin=center ...">center</div>\n'
    '<div class="rotate=20 origin=left ...">left</div>\n'
    '<div class="rotate=20 origin=right ...">right</div>\n'
    '<div class="rotate=20 origin=top ...">top</div>',
    row(
        tbox("rotate=20 origin=center", "center"),
        tbox("rotate=20 origin=left", "left"),
        tbox("rotate=20 origin=right", "right"),
        tbox("rotate=20 origin=top", "top"),
    ),
)}

{h2("combine", "ترکیب تبدیل‌ها")}
<p>چند تبدیل را می‌شود روی یک عنصر گذاشت:</p>
{ex(
    '<div class="rotate=15 scale=1.1 translate=10px|0 ...">ترکیب</div>',
    row(tbox("rotate=15 scale=1.1 translate=10px|0", "ترکیب")),
)}

{h2("hover", "تبدیل در حالت hover")}
{ex(
    '<div class="bg=blue-6 t=#fff p=18px br=10px cursor=pointer hover:scale=1.05 hover:rotate=2">روی من برو</div>',
    '<div class="bg=blue-6 t=#fff p=18px br=10px cursor=pointer hover:scale=1.05 hover:rotate=2">روی من برو</div>',
)}
{callout("warn", "برای اینکه تغییر نرم باشد به <code>transition</code> نیاز دارید که فعلاً کلاس اختصاصی ندارد؛ می‌توانید با استایل درون‌خطی اضافه کنید.")}
"""
    return {
        "slug": "transforms",
        "title": "تبدیل‌ها",
        "heading": "تبدیل‌ها",
        "lead": "چرخش، بزرگ‌نمایی، جابه‌جایی، کج‌شدن و مرکز تبدیل.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: interaction
# --------------------------------------------------------------------------
def page_interaction():
    body = f"""
<p>دو کلاس برای رفتار تعاملی: نشانگر ماوس و شفافیت. انتخاب متن
(<code>t-select</code>) در بخش <a href="text.html">متن و تایپوگرافی</a> و
بزرگ‌نمایی واقعی (<code>zoom</code>) در بخش <a href="transforms.html#zoom">تبدیل‌ها</a>
توضیح داده شده است.</p>

{h2("cursor", "نشانگر ماوس (cursor)")}
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("cursor"), "cursor", c("cursor=pointer")],
    ],
)}
<p>مقدارهای پرکاربرد: <code>pointer</code>، <code>default</code>، <code>text</code>،
<code>move</code>، <code>grab</code>، <code>grabbing</code>، <code>not-allowed</code>،
<code>wait</code>، <code>help</code>، <code>crosshair</code>، <code>zoom-in</code>،
<code>zoom-out</code> و <code>none</code>.</p>
{ex(
    '<div class="cursor=pointer bg=blue-3 p=10px br=6px">pointer</div>\n'
    '<div class="cursor=default bg=blue-3 p=10px br=6px">default</div>\n'
    '<div class="cursor=text bg=blue-3 p=10px br=6px">text</div>\n'
    '<div class="cursor=move bg=blue-3 p=10px br=6px">move</div>\n'
    '<div class="cursor=grab bg=blue-3 p=10px br=6px">grab</div>\n'
    '<div class="cursor=not-allowed bg=blue-3 p=10px br=6px">not-allowed</div>',
    '<div class="d=flex flex-wrap=wrap flex-gap=10px">'
    '<div class="cursor=pointer bg=blue-3 p=10px br=6px">pointer</div>'
    '<div class="cursor=default bg=blue-3 p=10px br=6px">default</div>'
    '<div class="cursor=text bg=blue-3 p=10px br=6px">text</div>'
    '<div class="cursor=move bg=blue-3 p=10px br=6px">move</div>'
    '<div class="cursor=grab bg=blue-3 p=10px br=6px">grab</div>'
    '<div class="cursor=not-allowed bg=blue-3 p=10px br=6px">not-allowed</div>'
    "</div>",
)}
{callout("tip", "برای دکمه‌ها <code>cursor=pointer</code> و برای عناصر غیرفعال <code>cursor=not-allowed</code> مناسب است.")}

{h2("opacity", "شفافیت (opacity)")}
<p>عددی بین <code>0</code> و <code>1</code>. روی کل عنصر و فرزندانش اثر می‌گذارد:</p>
{ex(
    '<div class="bg=navy-14 t=#fff p=14px br=8px opacity=1">opacity=1</div>\n'
    '<div class="bg=navy-14 t=#fff p=14px br=8px opacity=0.75">opacity=0.75</div>\n'
    '<div class="bg=navy-14 t=#fff p=14px br=8px opacity=0.5">opacity=0.5</div>\n'
    '<div class="bg=navy-14 t=#fff p=14px br=8px opacity=0.25">opacity=0.25</div>',
    '<div class="d=flex flex-wrap=wrap flex-gap=10px">'
    '<div class="bg=navy-14 t=#fff p=14px br=8px opacity=1">opacity=1</div>'
    '<div class="bg=navy-14 t=#fff p=14px br=8px opacity=0.75">opacity=0.75</div>'
    '<div class="bg=navy-14 t=#fff p=14px br=8px opacity=0.5">opacity=0.5</div>'
    '<div class="bg=navy-14 t=#fff p=14px br=8px opacity=0.25">opacity=0.25</div>'
    "</div>",
)}

{h2("hover", "شفافیت در hover")}
{ex(
    '<div class="bg=blue-6 t=#fff p=16px br=8px opacity=1 hover:opacity=0.6">روی من برو</div>',
    '<div class="bg=blue-6 t=#fff p=16px br=8px opacity=1 hover:opacity=0.6">روی من برو</div>',
)}
{callout("info", "اگر می‌خواهید فقط پس‌زمینه شفاف شود و متن نه، از رنگ <code>rgba()</code> استفاده کنید: <code>bg=rgba(13,110,253,0.5)</code>.")}

{h2("zoom", "بزرگ‌نمایی واقعی (zoom)")}
<p><code>zoom</code> اندازه‌ی واقعی عنصر را تغییر می‌دهد و چیدمان را دوباره
محاسبه می‌کند. جزئیات کامل، تفاوت با <code>scale</code> و جدول پشتیبانی
مرورگرها در بخش <a href="transforms.html#zoom">تبدیل‌ها</a> آمده است.</p>
"""
    return {
        "slug": "interaction",
        "title": "تعامل و شفافیت",
        "heading": "تعامل و شفافیت",
        "lead": "نشانگر ماوس و شفافیت عناصر.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: containers
# --------------------------------------------------------------------------
def page_containers():
    body = f"""
{h2("what", "کانتینر چیست؟")}
<p><code>container</code> یک کادر وسط‌چین با عرض محدود می‌سازد. به‌طور خودکار
<code>margin-left:auto</code> و <code>margin-right:auto</code> می‌گیرد تا در صفحه وسط بیفتد.
این همان کاری است که <code>.container</code> در Bootstrap می‌کند.</p>
{h2("tokens", "اندازه‌های آماده")}
{table(
    ["مقدار", "عرض بیشینه"],
    [
        [c("container=100%"), "بدون محدودیت (تمام عرض)"],
        [c("container=sm"), "640px"],
        [c("container=md"), "768px"],
        [c("container=lg"), "1024px"],
        [c("container=ws"), "1280px"],
        [c("container=ul"), "1536px"],
        [c("container=uw"), "1920px"],
        [c("container=800px"), "هر مقدار خام دیگر"],
    ],
)}
{ex(
    '<div class="container=sm bg=blue-2 p=10px mb=8px">container=sm (640px)</div>\n'
    '<div class="container=md bg=blue-3 p=10px mb=8px">container=md (768px)</div>\n'
    '<div class="container=lg bg=blue-4 p=10px">container=lg (1024px)</div>',
    '<div class="container=sm bg=blue-2 p=10px mb=8px">container=sm (640px)</div>'
    '<div class="container=md bg=blue-3 p=10px mb=8px">container=md (768px)</div>'
    '<div class="container=lg bg=blue-4 p=10px">container=lg (1024px)</div>',
)}
{callout("info", "این نام‌ها همان نام و عرض بریک‌پوینت‌ها هستند؛ پس <code>container=lg</code> دقیقاً از عرض ۱۰۲۴px به بالا معنا پیدا می‌کند. جزئیات بریک‌پوینت‌ها در صفحه‌ی <a href='variants.html'>واریانت‌ها</a>.")}
{h2("responsive", "کانتینر واکنش‌گرا")}
<p>می‌توانید کانتینر را فقط از یک اندازه‌ی صفحه به بالا محدود کنید. مثلاً تمام‌عرض باشد
و از <code>md</code> به بالا حداکثر ۹۶۰ پیکسل:</p>
{ex(
    '<div class="container=100% md:container=lg bg=teal-2 p=12px">تمام عرض، از md به بالا 1024px</div>',
    '<div class="container=100% md:container=lg bg=teal-2 p=12px">تمام عرض، از md به بالا 1024px</div>',
)}
{h2("usage", "استفاده‌ی معمول")}
<p>معمولاً یک کانتینر دور کل محتوای صفحه می‌گذارید و داخلش بخش‌ها را می‌چینید:</p>
{ex(
    '<div class="container=lg p=20px bg=slate-1">\n'
    '  <h2 class="t-size=24px m=0 mb=12px">عنوان صفحه</h2>\n'
    '  <p class="t=slate-12 m=0">محتوای صفحه اینجا قرار می‌گیرد.</p>\n'
    '</div>',
    '<div class="container=lg p=20px bg=slate-1">'
    '<h2 class="t-size=24px m=0 mb=12px">عنوان صفحه</h2>'
    '<p class="t=slate-12 m=0">محتوای صفحه اینجا قرار می‌گیرد.</p>'
    "</div>",
)}
"""
    return {
        "slug": "containers",
        "title": "کانتینر",
        "heading": "کانتینر",
        "lead": "کادر وسط‌چین با عرض محدود، برای نگه‌داشتن محتوا در یک ستون خوانا.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: layout
# --------------------------------------------------------------------------
def page_layout():
    body = f"""
<p>این صفحه ابزارهای جای‌گذاری و لایه‌بندی را جمع می‌کند: موقعیت عنصر، ترتیب
لایه‌ها، سرریز، فاصله از لبه‌ها، نسبت ابعاد، شناور شدن، برش و ترکیب رنگ.
این‌ها معمولاً با هم استفاده می‌شوند.</p>

{h2("classes", "کلاس‌های این بخش")}
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("pos"), "position", c("pos=absolute")],
        [c("z"), "z-index", c("z=10")],
        [c("top / right / bottom / left"), "top/right/bottom/left", c("top=0")],
        [c("inset"), "inset", c("inset=0|0|0|0")],
        [c("inset-x / inset-y"), "left+right / top+bottom", c("inset-x=0")],
        [c("overflow / overflow-x / overflow-y"), "overflow", c("overflow=hidden")],
        [c("visible"), "visibility", c("visible=hidden")],
        [c("aspect"), "aspect-ratio", c("aspect=16/9")],
        [c("float / clear"), "float / clear", c("float=left")],
        [c("clip"), "clip-path", c("clip=circle-50%")],
        [c("blend"), "mix-blend-mode", c("blend=multiply")],
        [c("isolate"), "isolation", c("isolate=1")],
        [c("object / object-pos"), "object-fit / object-position", c("object=cover-center")],
        [c("reader"), "پنهان بصری برای screen reader", c("reader=screen-only")],
    ],
)}

{h2("pos", "موقعیت (pos)")}
<p>پنج مقدار: <code>static</code>، <code>relative</code>، <code>absolute</code>،
<code>fixed</code> و <code>sticky</code>. برای <code>absolute</code> باید والد
<code>relative</code> باشد تا نسبت به آن جا بگیرد:</p>
{ex(
    '<div class="pos=relative h=120px bg=slate-2 br=8px p=8px">\n'
    '  <div class="pos=absolute top=8px right=8px bg=blue-8 t=#fff p=6px br=6px">absolute</div>\n'
    '  <div class="pos=absolute bottom=8px left=8px bg=teal-8 t=#fff p=6px br=6px">absolute</div>\n'
    '</div>',
    '<div class="pos=relative h=120px bg=slate-2 br=8px p=8px">'
    '<div class="pos=absolute top=8px right=8px bg=blue-8 t=#fff p=6px br=6px">absolute</div>'
    '<div class="pos=absolute bottom=8px left=8px bg=teal-8 t=#fff p=6px br=6px">absolute</div>'
    '</div>',
)}
<p><code>sticky</code> هنگام اسکرول می‌چسبد. کادر زیر را اسکرول کنید:</p>
{ex(
    '<div class="overflow=auto h=140px border=1px|solid|slate-4 br=8px">\n'
    '  <div class="pos=sticky top=0 bg=blue-8 t=#fff p=8px">سربرگ چسبیده</div>\n'
    '  <div class="p=8px t-leading=1.8">خط اول<br>خط دوم<br>خط سوم<br>خط چهارم<br>خط پنجم<br>خط ششم<br>خط هفتم</div>\n'
    '</div>',
    '<div class="overflow=auto h=140px border=1px|solid|slate-4 br=8px">'
    '<div class="pos=sticky top=0 bg=blue-8 t=#fff p=8px">سربرگ چسبیده</div>'
    '<div class="p=8px t-leading=1.8">خط اول<br>خط دوم<br>خط سوم<br>خط چهارم<br>خط پنجم<br>خط ششم<br>خط هفتم</div>'
    '</div>',
)}

{h2("z", "ترتیب لایه (z)")}
<p>عدد بزرگ‌تر بالاتر می‌نشیند. دو کادر روی هم را ببینید:</p>
{ex(
    '<div class="pos=relative h=100px">\n'
    '  <div class="pos=absolute top=10px left=10px w=120px h=80px bg=blue-6 br=8px z=1"></div>\n'
    '  <div class="pos=absolute top=30px left=60px w=120px h=80px bg=pink-8 br=8px z=2 t=#fff p=6px">z=2</div>\n'
    '</div>',
    '<div class="pos=relative h=100px">'
    '<div class="pos=absolute top=10px left=10px w=120px h=80px bg=blue-6 br=8px z=1"></div>'
    '<div class="pos=absolute top=30px left=60px w=120px h=80px bg=pink-8 br=8px z=2 t=#fff p=6px">z=2</div>'
    '</div>',
)}

{h2("edges", "فاصله از لبه‌ها (top، right، bottom، left)")}
<p>هر لبه جداگانه، یا با <code>inset</code> برای هر چهار جهت. فرم
<code>inset=top|right|bottom|left</code> است و <code>inset-x</code> چپ/راست و
<code>inset-y</code> بالا/پایین را می‌گیرد:</p>
{ex(
    '<div class="pos=relative h=110px bg=slate-2 br=8px">\n'
    '  <div class="pos=absolute inset=0 bg=blue-4 br=8px opacity=0.4"></div>\n'
    '  <div class="pos=absolute inset-y=0|0 inset-x=20px bg=teal-6 br=8px"></div>\n'
    '</div>',
    '<div class="pos=relative h=110px bg=slate-2 br=8px">'
    '<div class="pos=absolute inset=0 bg=blue-4 br=8px opacity=0.4"></div>'
    '<div class="pos=absolute inset-y=0|0 inset-x=20px bg=teal-6 br=8px"></div>'
    '</div>',
)}

{h2("overflow", "سرریز (overflow)")}
<p><code>visible</code>، <code>hidden</code>، <code>scroll</code>، <code>auto</code>.
با <code>overflow-x</code> و <code>overflow-y</code> هر جهت را جدا کنترل می‌کنید:</p>
{ex(
    '<div class="overflow=hidden w=180px h=70px bg=slate-2 br=8px p=8px">این متن طولانی‌تر از کادر است و بخش اضافه‌ی آن بریده می‌شود.</div>\n'
    '<div class="overflow=auto w=180px h=70px bg=slate-2 br=8px p=8px mt=8px">این متن طولانی‌تر از کادر است و نوار اسکرول نمایش داده می‌شود.</div>',
    '<div class="overflow=hidden w=180px h=70px bg=slate-2 br=8px p=8px">این متن طولانی‌تر از کادر است و بخش اضافه‌ی آن بریده می‌شود.</div>'
    '<div class="overflow=auto w=180px h=70px bg=slate-2 br=8px p=8px mt=8px">این متن طولانی‌تر از کادر است و نوار اسکرول نمایش داده می‌شود.</div>',
)}
{ex(
    '<div class="overflow-x=auto overflow-y=hidden w=180px h=70px bg=slate-2 br=8px p=8px">\n'
    '  <div class="w=320px">این خط عریض است و فقط افقی اسکرول می‌شود.</div>\n'
    '</div>',
    '<div class="overflow-x=auto overflow-y=hidden w=180px h=70px bg=slate-2 br=8px p=8px">'
    '<div class="w=320px">این خط عریض است و فقط افقی اسکرول می‌شود.</div>'
    '</div>',
)}

{h2("visible", "پنهان‌سازی (visible)")}
<p><code>visible=hidden</code> عنصر را نامرئی می‌کند ولی جای آن در چیدمان می‌ماند
(برخلاف <code>d=none</code> که جا را هم برمی‌دارد):</p>
{ex(
    '<span class="bg=blue-4 p=6px br=6px">قبل</span>\n'
    '<span class="visible=hidden bg=red-4 p=6px br=6px">نامرئی</span>\n'
    '<span class="bg=blue-4 p=6px br=6px">بعد</span>',
    '<span class="bg=blue-4 p=6px br=6px">قبل</span>'
    '<span class="visible=hidden bg=red-4 p=6px br=6px">نامرئی</span>'
    '<span class="bg=blue-4 p=6px br=6px">بعد</span>',
)}
{h2("reader", "پنهان برای چشم، دیده برای screen reader (reader)")}
<p><code>reader=screen-only</code> محتوا را بصری پنهان می‌کند ولی برای
screen readerها باقی می‌ماند (الگوی sr-only). <code>reader=visible</code> آن را
برمی‌گرداند. برای متن‌های توضیحی که فقط باید خوانده شوند مفید است:</p>
{ex(
    '<button class="btn=blue-8">\n'
    '  <span class="reader=screen-only">ذخیره‌ی تغییرات</span>\n'
    '  💾\n'
    '</button>\n'
    '<span class="reader=visible bg=green-3 p=6px br=6px ml=10px">متن قابل دیدن</span>',
    '<button class="btn=blue-8"><span class="reader=screen-only">ذخیره‌ی تغییرات</span>💾</button>'
    '<span class="reader=visible bg=green-3 p=6px br=6px ml=10px">متن قابل دیدن</span>',
)}

{h2("aspect", "نسبت ابعاد (aspect)")}
<p>ارتفاع خودکار از عرض محاسبه می‌شود:</p>
{ex(
    '<div class="aspect=16/9 bg=blue-6 br=8px w=220px"></div>\n'
    '<div class="aspect=1/1 bg=teal-6 br=8px w=120px mt=8px"></div>',
    '<div class="aspect=16/9 bg=blue-6 br=8px w=220px"></div>'
    '<div class="aspect=1/1 bg=teal-6 br=8px w=120px mt=8px"></div>',
)}

{h2("float", "شناور شدن (float و clear)")}
<p><code>float=left/right</code> عنصر را کنار می‌چسباند و متن دورش می‌پیچد.
<code>clear=both</code> پیچیدن را متوقف می‌کند. <code>d=flow-root</code> هم
ارتفاع والد را با شناورها نگه می‌دارد:</p>
{ex(
    '<div class="d=flow-root">\n'
    '  <div class="float=left w=70px h=70px bg=blue-6 br=8px mr=10px"></div>\n'
    '  <p class="m=0">این متن دور کادر شناور می‌پیچد و ادامه پیدا می‌کند تا ارتفاع کادر تمام شود.</p>\n'
    '</div>\n'
    '<div class="clear=both"></div>',
    '<div class="d=flow-root">'
    '<div class="float=left w=70px h=70px bg=blue-6 br=8px mr=10px"></div>'
    '<p class="m=0">این متن دور کادر شناور می‌پیچد و ادامه پیدا می‌کند تا ارتفاع کادر تمام شود.</p>'
    '</div>',
)}
<p>اگر بخواهید عنصر بعدی زیر شناورها بیاید، از <code>clear</code> استفاده کنید:</p>
{ex(
    '<div class="float=left w=60px h=60px bg=blue-6 br=8px mr=8px"></div>\n'
    '<div class="float=right w=60px h=60px bg=pink-6 br=8px ml=8px"></div>\n'
    '<div class="clear=both bg=teal-4 p=8px br=6px">این کادر بعد از پاک‌شدن شناورها می‌آید.</div>',
    '<div class="float=left w=60px h=60px bg=blue-6 br=8px mr=8px"></div>'
    '<div class="float=right w=60px h=60px bg=pink-6 br=8px ml=8px"></div>'
    '<div class="clear=both bg=teal-4 p=8px br=6px">این کادر بعد از پاک‌شدن شناورها می‌آید.</div>',
)}

{h2("clip", "برش شکل (clip)")}
<p>با <code>clip-path</code> شکل عنصر را می‌برید. فرم compact با خط تیره و فرم
جداکننده‌ی <code>|</code> هر دو پذیرفته می‌شوند:</p>
{ex(
    '<div class="clip=polygon-0-0-100%-0-100%-80%-0-100% w=160px h=110px bg-gradient=linear|135deg|blue-5|violet-8"></div>\n'
    '<div class="clip=polygon|50%|0|100%|100%|0|100% w=120px h=110px bg-gradient=linear|135deg|teal-5|green-8 ml=12px"></div>',
    '<div class="d=flex flex-gap=12px flex-wrap=wrap">'
    '<div class="clip=polygon-0-0-100%-0-100%-80%-0-100% w=160px h=110px bg-gradient=linear|135deg|blue-5|violet-8"></div>'
    '<div class="clip=polygon|50%|0|100%|100%|0|100% w=120px h=110px bg-gradient=linear|135deg|teal-5|green-8"></div>'
    '</div>',
)}
{ex(
    '<div class="clip=circle-50% w=110px h=110px bg-gradient=linear|135deg|pink-5|red-10"></div>\n'
    '<div class="clip=inset-0|round|16px w=140px h=110px bg-gradient=linear|135deg|orange-5|yellow-10 ml=12px"></div>',
    '<div class="d=flex flex-gap=12px flex-wrap=wrap flex-items=center">'
    '<div class="clip=circle-50% w=110px h=110px bg-gradient=linear|135deg|pink-5|red-10"></div>'
    '<div class="clip=inset-0|round|16px w=140px h=110px bg-gradient=linear|135deg|orange-5|yellow-10"></div>'
    '</div>',
)}

{h2("blend", "ترکیب رنگ (blend و isolate)")}
<p><code>blend</code> نحوه‌ی ترکیب عنصر با لایه‌ی زیرین را تعیین می‌کند
(<code>multiply</code>، <code>screen</code>، <code>overlay</code> و...).
<code>isolate=1</code> یک لایه‌ی جدا می‌سازد تا ترکیب بیرون نزند:</p>
{ex(
    '<div class="pos=relative h=100px bg=slate-2 br=8px isolate=1">\n'
    '  <div class="pos=absolute top=15px left=20px w=80px h=70px bg=blue-8 br=8px"></div>\n'
    '  <div class="pos=absolute top=15px left=70px w=80px h=70px bg=yellow-8 br=8px blend=multiply"></div>\n'
    '</div>',
    '<div class="pos=relative h=100px bg=slate-2 br=8px isolate=1">'
    '<div class="pos=absolute top=15px left=20px w=80px h=70px bg=blue-8 br=8px"></div>'
    '<div class="pos=absolute top=15px left=70px w=80px h=70px bg=yellow-8 br=8px blend=multiply"></div>'
    '</div>',
)}

{h2("object", "تناسب تصویر (object و object-pos)")}
<p><code>object</code> ترکیبی از <code>object-fit</code> و <code>object-position</code>
است: <code>cover-center</code>، <code>contain</code>، <code>cover-center-30%</code>.
<code>object-fit</code> فقط تناسب و <code>object-pos</code> فقط موقعیت را تنظیم می‌کند:</p>
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("object"), "object-fit + object-position", c("object=cover-center")],
        [c("object-fit"), "object-fit", c("object-fit=cover")],
        [c("object-pos"), "object-position", c("object-pos=center")],
    ],
)}
{ex(
    '<img src="assets/pattern.svg" class="object=cover-center w=150px h=100px br=8px">\n'
    '<img src="assets/pattern.svg" class="object=contain w=150px h=100px br=8px bg=slate-2 ml=10px">\n'
    '<img src="assets/pattern.svg" class="object=cover-center-30% w=150px h=100px br=8px ml=10px">',
    '<div class="d=flex flex-gap=10px flex-wrap=wrap">'
    '<img src="assets/pattern.svg" class="object=cover-center w=150px h=100px br=8px">'
    '<img src="assets/pattern.svg" class="object=contain w=150px h=100px br=8px bg=slate-2">'
    '<img src="assets/pattern.svg" class="object=cover-center-30% w=150px h=100px br=8px">'
    '</div>',
)}
{ex(
    '<img src="assets/pattern.svg" class="object=cover object-pos=top w=150px h=100px br=8px">\n'
    '<img src="assets/pattern.svg" class="object=cover object-pos=bottom w=150px h=100px br=8px ml=10px">',
    '<div class="d=flex flex-gap=10px flex-wrap=wrap">'
    '<img src="assets/pattern.svg" class="object=cover object-pos=top w=150px h=100px br=8px">'
    '<img src="assets/pattern.svg" class="object=cover object-pos=bottom w=150px h=100px br=8px">'
    '</div>',
)}
{callout("tip", "برای وسط‌چین کردن یک عنصر داخل والد، ترکیب <code>pos=absolute inset=0 m=auto</code> با عرض و ارتفاع مشخص هم کار می‌کند؛ اما برای چیدمان روزمره معمولاً <a href='flex.html'>فلکس</a> ساده‌تر است.")}
"""
    return {
        "slug": "layout",
        "title": "جای‌گذاری و لایه‌ها",
        "heading": "جای‌گذاری و لایه‌ها",
        "lead": "موقعیت، لایه، سرریز، نسبت ابعاد، برش، ترکیب رنگ و تناسب تصویر.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: flex
# --------------------------------------------------------------------------
def page_flex():
    body = f"""
{h2("intro", "فلکس چیست؟")}
<p>فلکس (Flexbox) روش استاندارد چیدن عناصر در یک ردیف یا ستون است.
در QuickDesign با یک کلاس <code>flex=...</code> هم جهت و هم ترازبندی را تنظیم می‌کنید.</p>
<p>دو خانواده داریم:</p>
<ul>
  <li><strong>ردیف:</strong> <code>flex=row</code> یا <code>flex=row-x-y</code></li>
  <li><strong>ستون:</strong> <code>flex=col</code> یا <code>flex=col-x-y</code></li>
</ul>
<p>عرض ستون بخشی از <code>flex=</code> نیست؛ برای شبکه‌ی ۱۲ ستونی از
<code>col=شماره</code> استفاده کنید و آن را کنار <code>flex=col-*</code> بگذارید.</p>
{callout("warn", "<strong>ترتیب محورها در QuickDesign برعکس Bootstrap است:</strong> همیشه توکن اول محور <strong>X</strong> (افقی) و توکن دوم محور <strong>Y</strong> (عمودی) را تنظیم می‌کند.")}
{h2("row", "ردیف‌ها")}
<p>در ردیف، محور اصلی افقی است؛ پس X مقدارهای <code>justify-content</code> و
Y مقدارهای <code>align-items</code> را می‌گیرد.</p>
{table(
    ["مقدار", "X (افقی)", "Y (عمودی)"],
    [
        [c("flex=row"), "start", "start"],
        [c("flex=row-start-start"), "start", "start"],
        [c("flex=row-center-center"), "center", "center"],
        [c("flex=row-center-end"), "center", "end"],
        [c("flex=row-between-center"), "between", "center"],
        [c("flex=row-evenly-end"), "evenly", "end"],
    ],
)}
<p>مقدارهای X: <code>start</code>، <code>center</code>، <code>end</code>،
<code>between</code>، <code>around</code>، <code>evenly</code>.
مقدارهای Y: <code>start</code>، <code>center</code>، <code>end</code>.</p>
{ex(
    '<div class="flex=row-between-center bg=slate-2 p=12px br=6px">\n'
    '  <div class="bg=blue-4 p=10px br=4px">چپ</div>\n'
    '  <div class="bg=blue-4 p=10px br=4px">وسط</div>\n'
    '  <div class="bg=blue-4 p=10px br=4px">راست</div>\n'
    '</div>',
    '<div class="flex=row-between-center bg=slate-2 p=12px br=6px">'
    '<div class="bg=blue-4 p=10px br=4px">چپ</div>'
    '<div class="bg=blue-4 p=10px br=4px">وسط</div>'
    '<div class="bg=blue-4 p=10px br=4px">راست</div>'
    "</div>",
)}
{h2("col", "ستون‌ها")}
<p>در ستون، محور اصلی عمودی است؛ اما توکن اول همچنان X است و به
<code>align-items</code> می‌رود. توکن دوم Y است و به <code>justify-content</code> می‌رود.</p>
{table(
    ["مقدار", "X", "Y"],
    [
        [c("flex=col"), "start", "start"],
        [c("flex=col-start-start"), "start", "start"],
        [c("flex=col-center-between"), "center", "between"],
        [c("flex=col-start-end"), "start", "end"],
        [c("flex=col-center-center"), "center", "center"],
        [c("flex=col-end-evenly"), "end", "evenly"],
    ],
)}
{callout("info", "عرض ستون با <code>col=شماره</code> تعیین می‌شود: <code>col=6</code> نصف عرض، <code>col=4</code> یک‌سوم و <code>col=12</code> تمام‌عرض است. عدد بعد از <code>col</code> در <code>flex=</code> حذف شده است.")}
{h2("grid", "شبکه‌ی ۱۲ ستونی")}
<p>سه ستون <code>col=4</code> کنار هم یک ردیف کامل می‌سازند. برای اینکه کنار هم بنشینند،
داخل یک <code>flex=row</code> قرار بگیرند:</p>
{ex(
    '<div class="flex=row">\n'
    '  <div class="col=4 bg=green-3 p=12px br=6px">col=4</div>\n'
    '  <div class="col=4 bg=green-4 p=12px br=6px">col=4</div>\n'
    '  <div class="col=4 bg=green-5 p=12px br=6px">col=4</div>\n'
    '</div>',
    '<div class="flex=row">'
    '<div class="col=4 bg=green-3 p=12px br=6px">col=4</div>'
    '<div class="col=4 bg=green-4 p=12px br=6px">col=4</div>'
    '<div class="col=4 bg=green-5 p=12px br=6px">col=4</div>'
    "</div>",
)}
<p>یک ستون نصف‌عرض و یک ستون نصف‌عرض:</p>
{ex(
    '<div class="flex=row">\n'
    '  <div class="col=6 bg=violet-3 p=12px br=6px">col=6</div>\n'
    '  <div class="col=6 bg=violet-5 p=12px br=6px">col=6</div>\n'
    '</div>',
    '<div class="flex=row">'
    '<div class="col=6 bg=violet-3 p=12px br=6px">col=6</div>'
    '<div class="col=6 bg=violet-5 p=12px br=6px">col=6</div>'
    "</div>",
)}
{h2("nest", "ترکیب ردیف و ستون")}
<p>برای چیدمان‌های واقعی، ردیف و ستون را داخل هم می‌گذارید. مثال: یک ستون کنار و
یک محتوای اصلی:</p>
{ex(
    '<div class="flex=row">\n'
    '  <div class="col=4 bg=orange-2 p=12px br=6px">کنار</div>\n'
    '  <div class="col=8 bg=orange-4 p=12px br=6px">محتوا</div>\n'
    '</div>',
    '<div class="flex=row">'
    '<div class="col=4 bg=orange-2 p=12px br=6px">کنار</div>'
    '<div class="col=8 bg=orange-4 p=12px br=6px">محتوا</div>'
    "</div>",
)}
{callout("warn", "<strong>نکته‌ی مهم:</strong> <code>flex=row</code> به‌طور پیش‌فرض <code>flex-wrap:wrap</code> دارد. اگر به ستون‌های <code>col=*</code> گپ اضافه کنید، مجموع عرض‌ها از ۱۰۰٪ بیشتر می‌شود و ردیف می‌شکند. برای فاصله، از <code>padding</code> داخل ستون‌ها استفاده کنید یا به‌جای <code>flex=row</code> از <code>d=flex</code> با <code>flex-gap</code> استفاده کنید.")}
"""
    return {
        "slug": "flex",
        "title": "فلکس",
        "heading": "فلکس",
        "lead": "ردیف‌ها، ستون‌ها و شبکه‌ی ۱۲ ستونی؛ ستون فقرات چیدمان.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: flex properties
# --------------------------------------------------------------------------
def page_flex_properties():
    body = f"""
{h2("why", "چرا ویژگی‌های جدا؟")}
<p><code>flex=...</code> حالت‌های پرکاربرد را پوشش می‌دهد. برای کنترل دقیق‌تر
(مثل رشد، کوچک‌شدن، ترتیب یا فاصله‌ی متفاوت) از کلاس‌های تک‌ویژگی استفاده کنید.</p>
{h2("table", "فهرست ویژگی‌ها")}
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("flex-short"), "flex", c("flex-short=1|1|auto")],
        [c("flex-grow"), "flex-grow", c("flex-grow=1")],
        [c("flex-shrink"), "flex-shrink", c("flex-shrink=0")],
        [c("flex-basis"), "flex-basis", c("flex-basis=240px")],
        [c("flex-order"), "order", c("flex-order=-1")],
        [c("flex-self"), "align-self", c("flex-self=center")],
        [c("flex-content"), "align-content", c("flex-content=between")],
        [c("flex-justify"), "justify-content", c("flex-justify=between")],
        [c("flex-items"), "align-items", c("flex-items=center")],
        [c("flex-dir"), "flex-direction", c("flex-dir=row-reverse")],
        [c("flex-wrap"), "flex-wrap", c("flex-wrap=nowrap")],
        [c("flex-flow"), "flex-flow", c("flex-flow=row|nowrap")],
        [c("flex-gap"), "gap", c("flex-gap=12px")],
        [c("flex-gap-x"), "column-gap", c("flex-gap-x=12px")],
        [c("flex-gap-y"), "row-gap", c("flex-gap-y=8px")],
    ],
)}
{h2("tokens", "نام‌های کوتاه")}
<ul>
  <li><code>flex-dir</code>: <code>row</code>، <code>col</code>، <code>row-reverse</code>، <code>col-reverse</code>.</li>
  <li><code>flex-wrap</code>: <code>wrap</code>، <code>nowrap</code>، <code>reverse</code>.</li>
  <li><code>flex-justify</code> / <code>flex-content</code>: <code>start</code>، <code>center</code>، <code>end</code>، <code>between</code>، <code>around</code>، <code>evenly</code>.</li>
  <li><code>flex-items</code> / <code>flex-self</code>: <code>start</code>، <code>center</code>، <code>end</code>، <code>stretch</code>، <code>baseline</code>.</li>
</ul>
{h2("grow", "رشد و کوچک‌شدن")}
<p>با <code>flex-grow=1</code> یک آیتم فضای اضافی را پر می‌کند:</p>
{ex(
    '<div class="d=flex flex-gap=10px bg=slate-2 p=10px br=6px">\n'
    '  <div class="bg=blue-4 p=10px br=4px">ثابت</div>\n'
    '  <div class="bg=blue-6 p=10px br=4px flex-grow=1">رشد می‌کند</div>\n'
    '  <div class="bg=blue-4 p=10px br=4px">ثابت</div>\n'
    '</div>',
    '<div class="d=flex flex-gap=10px bg=slate-2 p=10px br=6px">'
    '<div class="bg=blue-4 p=10px br=4px">ثابت</div>'
    '<div class="bg=blue-6 p=10px br=4px flex-grow=1">رشد می‌کند</div>'
    '<div class="bg=blue-4 p=10px br=4px">ثابت</div>'
    "</div>",
)}
{h2("dir", "جهت و شکستن خط")}
{ex(
    '<div class="d=flex flex-dir=col flex-gap=8px bg=slate-2 p=10px br=6px">\n'
    '  <div class="bg=teal-4 p=8px br=4px">آیتم ۱</div>\n'
    '  <div class="bg=teal-5 p=8px br=4px">آیتم ۲</div>\n'
    '  <div class="bg=teal-6 p=8px br=4px">آیتم ۳</div>\n'
    '</div>',
    '<div class="d=flex flex-dir=col flex-gap=8px bg=slate-2 p=10px br=6px">'
    '<div class="bg=teal-4 p=8px br=4px">آیتم ۱</div>'
    '<div class="bg=teal-5 p=8px br=4px">آیتم ۲</div>'
    '<div class="bg=teal-6 p=8px br=4px">آیتم ۳</div>'
    "</div>",
)}
{h2("self", "تراز یک آیتم خاص")}
<p><code>flex-self</code> تراز یک آیتم را جدا از بقیه تنظیم می‌کند:</p>
{ex(
    '<div class="d=flex flex-items=start flex-gap=10px bg=slate-2 p=10px br=6px" style="height:110px">\n'
    '  <div class="bg=pink-4 p=8px br=4px">بالا</div>\n'
    '  <div class="bg=pink-6 p=8px br=4px flex-self=center">وسط</div>\n'
    '  <div class="bg=pink-4 p=8px br=4px flex-self=end">پایین</div>\n'
    '</div>',
    '<div class="d=flex flex-items=start flex-gap=10px bg=slate-2 p=10px br=6px" style="height:110px">'
    '<div class="bg=pink-4 p=8px br=4px">بالا</div>'
    '<div class="bg=pink-6 p=8px br=4px flex-self=center">وسط</div>'
    '<div class="bg=pink-4 p=8px br=4px flex-self=end">پایین</div>'
    "</div>",
)}
{h2("order", "ترتیب نمایش")}
<p><code>flex-order</code> ترتیب دیده‌شدن آیتم‌ها را عوض می‌کند، بدون تغییر ترتیب کد:</p>
{ex(
    '<div class="d=flex flex-gap=8px bg=slate-2 p=10px br=6px">\n'
    '  <div class="flex-order=2 bg=blue-4 p=8px br=4px">اول در کد</div>\n'
    '  <div class="flex-order=1 bg=blue-6 p=8px br=4px">دوم در کد</div>\n'
    '</div>',
    '<div class="d=flex flex-gap=8px bg=slate-2 p=10px br=6px">'
    '<div class="flex-order=2 bg=blue-4 p=8px br=4px">اول در کد</div>'
    '<div class="flex-order=1 bg=blue-6 p=8px br=4px">دوم در کد</div>'
    "</div>",
)}
{h2("basis", "عرض پایه")}
<p><code>flex-basis</code> اندازه‌ی اولیه‌ی آیتم را تعیین می‌کند و
<code>flex-grow</code> فضای باقی‌مانده را پر می‌کند:</p>
{ex(
    '<div class="d=flex flex-gap=8px bg=slate-2 p=10px br=6px">\n'
    '  <div class="flex-basis=180px bg=green-4 p=8px br=4px">basis=180px</div>\n'
    '  <div class="flex-grow=1 bg=green-6 p=8px br=4px">grow=1</div>\n'
    '</div>',
    '<div class="d=flex flex-gap=8px bg=slate-2 p=10px br=6px">'
    '<div class="flex-basis=180px bg=green-4 p=8px br=4px">basis=180px</div>'
    '<div class="flex-grow=1 bg=green-6 p=8px br=4px">grow=1</div>'
    "</div>",
)}
{h2("wrap", "شکستن خط")}
<p>با <code>flex-wrap=wrap</code> آیتم‌ها وقتی جا نشوند به خط بعد می‌روند:</p>
{ex(
    '<div class="d=flex flex-wrap=wrap flex-gap=8px bg=slate-2 p=10px br=6px" style="max-width:260px">\n'
    '  <div class="bg=orange-4 p=8px br=4px">آیتم ۱</div>\n'
    '  <div class="bg=orange-5 p=8px br=4px">آیتم ۲</div>\n'
    '  <div class="bg=orange-6 p=8px br=4px">آیتم ۳</div>\n'
    '  <div class="bg=orange-7 p=8px br=4px">آیتم ۴</div>\n'
    '  <div class="bg=orange-8 p=8px br=4px">آیتم ۵</div>\n'
    '</div>',
    '<div class="d=flex flex-wrap=wrap flex-gap=8px bg=slate-2 p=10px br=6px" style="max-width:260px">'
    '<div class="bg=orange-4 p=8px br=4px">آیتم ۱</div>'
    '<div class="bg=orange-5 p=8px br=4px">آیتم ۲</div>'
    '<div class="bg=orange-6 p=8px br=4px">آیتم ۳</div>'
    '<div class="bg=orange-7 p=8px br=4px">آیتم ۴</div>'
    '<div class="bg=orange-8 p=8px br=4px">آیتم ۵</div>'
    "</div>",
)}
{h2("shrink", "کوچک نشدن (flex-shrink)")}
<p><code>flex-shrink=0</code> مانع کوچک‌شدن آیتم می‌شود. کادر را باریک کنید:</p>
{ex(
    '<div class="d=flex flex-gap=8px bg=slate-2 p=10px br=6px" style="max-width:260px">\n'
    '  <div class="flex-basis=160px flex-shrink=0 bg=red-4 p=8px br=4px">shrink=0</div>\n'
    '  <div class="flex-basis=160px bg=red-6 p=8px br=4px">عادی</div>\n'
    '</div>',
    '<div class="d=flex flex-gap=8px bg=slate-2 p=10px br=6px" style="max-width:260px">'
    '<div class="flex-basis=160px flex-shrink=0 bg=red-4 p=8px br=4px">shrink=0</div>'
    '<div class="flex-basis=160px bg=red-6 p=8px br=4px">عادی</div>'
    "</div>",
)}
{h2("flow", "جهت و شکستن با هم (flex-flow)")}
<p><code>flex-flow</code> ترکیب <code>dir|wrap</code> است:</p>
{ex(
    '<div class="d=flex flex-flow=col|wrap flex-gap=8px bg=slate-2 p=10px br=6px" style="height:120px">\n'
    '  <div class="bg=violet-4 p=8px br=4px">۱</div>\n'
    '  <div class="bg=violet-5 p=8px br=4px">۲</div>\n'
    '  <div class="bg=violet-6 p=8px br=4px">۳</div>\n'
    '  <div class="bg=violet-7 p=8px br=4px">۴</div>\n'
    '</div>',
    '<div class="d=flex flex-flow=col|wrap flex-gap=8px bg=slate-2 p=10px br=6px" style="height:120px">'
    '<div class="bg=violet-4 p=8px br=4px">۱</div>'
    '<div class="bg=violet-5 p=8px br=4px">۲</div>'
    '<div class="bg=violet-6 p=8px br=4px">۳</div>'
    '<div class="bg=violet-7 p=8px br=4px">۴</div>'
    "</div>",
)}
{h2("content", "تراز خطوط (flex-content)")}
<p>وقتی آیتم‌ها به چند خط می‌روند، <code>flex-content</code> خطوط را تراز می‌کند:</p>
{ex(
    '<div class="d=flex flex-wrap=wrap flex-content=between flex-gap=8px bg=slate-2 p=10px br=6px" style="height:150px;max-width:240px">\n'
    '  <div class="bg=teal-4 p=8px br=4px">۱</div>\n'
    '  <div class="bg=teal-5 p=8px br=4px">۲</div>\n'
    '  <div class="bg=teal-6 p=8px br=4px">۳</div>\n'
    '  <div class="bg=teal-7 p=8px br=4px">۴</div>\n'
    '</div>',
    '<div class="d=flex flex-wrap=wrap flex-content=between flex-gap=8px bg=slate-2 p=10px br=6px" style="height:150px;max-width:240px">'
    '<div class="bg=teal-4 p=8px br=4px">۱</div>'
    '<div class="bg=teal-5 p=8px br=4px">۲</div>'
    '<div class="bg=teal-6 p=8px br=4px">۳</div>'
    '<div class="bg=teal-7 p=8px br=4px">۴</div>'
    "</div>",
)}
{h2("gap-axes", "فاصله‌ی افقی و عمودی جدا (flex-gap-x و flex-gap-y)")}
{ex(
    '<div class="d=flex flex-wrap=wrap flex-gap-x=24px flex-gap-y=6px bg=slate-2 p=10px br=6px" style="max-width:240px">\n'
    '  <div class="bg=blue-4 p=8px br=4px">۱</div>\n'
    '  <div class="bg=blue-5 p=8px br=4px">۲</div>\n'
    '  <div class="bg=blue-6 p=8px br=4px">۳</div>\n'
    '  <div class="bg=blue-7 p=8px br=4px">۴</div>\n'
    '</div>',
    '<div class="d=flex flex-wrap=wrap flex-gap-x=24px flex-gap-y=6px bg=slate-2 p=10px br=6px" style="max-width:240px">'
    '<div class="bg=blue-4 p=8px br=4px">۱</div>'
    '<div class="bg=blue-5 p=8px br=4px">۲</div>'
    '<div class="bg=blue-6 p=8px br=4px">۳</div>'
    '<div class="bg=blue-7 p=8px br=4px">۴</div>'
    "</div>",
)}
{h2("short", "شورت‌هند flex (flex-short)")}
<p><code>flex-short=grow|shrink|basis</code> هر سه مقدار را با هم می‌دهد:</p>
{ex(
    '<div class="d=flex flex-gap=8px bg=slate-2 p=10px br=6px">\n'
    '  <div class="flex-short=1|1|0 bg=green-4 p=8px br=4px">flex-short=1|1|0</div>\n'
    '  <div class="flex-short=0|0|120px bg=green-6 p=8px br=4px">0|0|120px</div>\n'
    '</div>',
    '<div class="d=flex flex-gap=8px bg=slate-2 p=10px br=6px">'
    '<div class="flex-short=1|1|0 bg=green-4 p=8px br=4px">flex-short=1|1|0</div>'
    '<div class="flex-short=0|0|120px bg=green-6 p=8px br=4px">0|0|120px</div>'
    "</div>",
)}
"""
    return {
        "slug": "flex-properties",
        "title": "ویژگی‌های فلکس",
        "heading": "ویژگی‌های فلکس",
        "lead": "کنترل دقیق رشد، جهت، تراز و فاصله در فلکس.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: grid
# --------------------------------------------------------------------------
def page_grid():
    body = f"""
{h2("intro", "گرید چیست؟")}
<p>گرید (Grid) برای چیدمان‌های <strong>دو‌بعدی</strong> است: هم ردیف داریم و هم ستون.
فلکس برای یک ردیف یا یک ستون عالی است؛ اما وقتی می‌خواهید هم‌زمان سطر و ستون
کنترل کنید، گرید ساده‌تر است.</p>
<p>مثل فلکس دو لایه داریم:</p>
<ul>
  <li><strong>پیش‌تنظیم:</strong> <code>grid=...</code> برای چیدمان‌های آماده.</li>
  <li><strong>ویژگی‌های تک‌به‌تک:</strong> <code>grid-cols</code>، <code>grid-gap</code>، <code>grid-col</code> و... .</li>
</ul>
{callout("info", "<code>grid=...</code> فقط یک لایه‌ی پایه است. اگر بعداً <code>grid-cols=...</code> بگذارید، ستون‌ها را بازنویسی می‌کند.")}
{h2("presets", "پیش‌تنظیم‌ها")}
{table(
    ["کلاس", "نتیجه"],
    [
        [c("grid=3"), "سه ستون مساوی"],
        [c("grid=2x3"), "دو ستون و سه ردیف"],
        [c("grid=auto-200px"), "ستون‌های خودکار با حداقل ۲۰۰ پیکسل"],
        [c("grid=center"), "یک خانه‌ی وسط‌چین"],
    ],
)}
<p>سه ستون مساوی:</p>
{ex(
    '<div class="grid=3 grid-gap=10px">\n'
    '  <div class="bg=blue-3 p=12px br=6px">۱</div>\n'
    '  <div class="bg=blue-4 p=12px br=6px">۲</div>\n'
    '  <div class="bg=blue-5 p=12px br=6px">۳</div>\n'
    '</div>',
    '<div class="grid=3 grid-gap=10px">'
    '<div class="bg=blue-3 p=12px br=6px">۱</div>'
    '<div class="bg=blue-4 p=12px br=6px">۲</div>'
    '<div class="bg=blue-5 p=12px br=6px">۳</div>'
    "</div>",
)}
<p>دو ستون و سه ردیف:</p>
{ex(
    '<div class="grid=2x3 grid-gap=10px">\n'
    '  <div class="bg=teal-3 p=12px br=6px">۱</div>\n'
    '  <div class="bg=teal-4 p=12px br=6px">۲</div>\n'
    '  <div class="bg=teal-5 p=12px br=6px">۳</div>\n'
    '  <div class="bg=teal-6 p=12px br=6px">۴</div>\n'
    '  <div class="bg=teal-7 p=12px br=6px">۵</div>\n'
    '  <div class="bg=teal-8 p=12px br=6px">۶</div>\n'
    '</div>',
    '<div class="grid=2x3 grid-gap=10px">'
    '<div class="bg=teal-3 p=12px br=6px">۱</div>'
    '<div class="bg=teal-4 p=12px br=6px">۲</div>'
    '<div class="bg=teal-5 p=12px br=6px">۳</div>'
    '<div class="bg=teal-6 p=12px br=6px">۴</div>'
    '<div class="bg=teal-7 p=12px br=6px">۵</div>'
    '<div class="bg=teal-8 p=12px br=6px">۶</div>'
    "</div>",
)}
<p><code>grid=auto-200px</code> ستون‌ها را خودکار می‌چیند و در عرض کم می‌شکند.
برای کارت‌های واکنش‌گرا بسیار مناسب است:</p>
{ex(
    '<div class="grid=auto-200px grid-gap=10px">\n'
    '  <div class="bg=orange-3 p=12px br=6px">کارت ۱</div>\n'
    '  <div class="bg=orange-4 p=12px br=6px">کارت ۲</div>\n'
    '  <div class="bg=orange-5 p=12px br=6px">کارت ۳</div>\n'
    '  <div class="bg=orange-6 p=12px br=6px">کارت ۴</div>\n'
    '</div>',
    '<div class="grid=auto-200px grid-gap=10px">'
    '<div class="bg=orange-3 p=12px br=6px">کارت ۱</div>'
    '<div class="bg=orange-4 p=12px br=6px">کارت ۲</div>'
    '<div class="bg=orange-5 p=12px br=6px">کارت ۳</div>'
    '<div class="bg=orange-6 p=12px br=6px">کارت ۴</div>'
    "</div>",
)}
<p><code>grid=center</code> یک خانه می‌سازد و محتوای داخلش را وسط‌چین می‌کند:</p>
{ex(
    '<div class="grid=center bg=violet-2 br=8px" style="height:160px">\n'
    '  <div class="bg=violet-6 t=#fff p=16px br=6px">وسط کادر</div>\n'
    '</div>',
    '<div class="grid=center bg=violet-2 br=8px" style="height:160px">'
    '<div class="bg=violet-6 t=#fff p=16px br=6px">وسط کادر</div>'
    "</div>",
)}
{h2("utilities", "فهرست ویژگی‌ها")}
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("grid-cols"), "grid-template-columns", c("grid-cols=1fr|2fr|1fr")],
        [c("grid-rows"), "grid-template-rows", c("grid-rows=repeat(2,1fr)")],
        [c("grid-flow"), "grid-auto-flow", c("grid-flow=col-dense")],
        [c("grid-auto-cols"), "grid-auto-columns", c("grid-auto-cols=120px")],
        [c("grid-auto-rows"), "grid-auto-rows", c("grid-auto-rows=80px")],
        [c("grid-gap"), "gap", c("grid-gap=16px")],
        [c("grid-gap-x"), "column-gap", c("grid-gap-x=12px")],
        [c("grid-gap-y"), "row-gap", c("grid-gap-y=8px")],
        [c("grid-justify"), "justify-content", c("grid-justify=between")],
        [c("grid-content"), "align-content", c("grid-content=center")],
        [c("grid-items"), "align-items", c("grid-items=center")],
        [c("grid-self"), "align-self", c("grid-self=end")],
        [c("grid-justify-items"), "justify-items", c("grid-justify-items=start")],
        [c("grid-justify-self"), "justify-self", c("grid-justify-self=center")],
        [c("grid-col"), "grid-column", c("grid-col=2") + " یا " + c("grid-col=1/3")],
        [c("grid-row"), "grid-row", c("grid-row=2")],
        [c("grid-area"), "grid-area", c("grid-area=header")],
    ],
)}
{h2("tokens", "نام‌های کوتاه")}
<ul>
  <li><code>grid-flow</code>: <code>row</code>، <code>col</code>، <code>dense</code>، <code>row-dense</code>، <code>col-dense</code>.</li>
  <li><code>grid-justify</code> / <code>grid-content</code>: <code>start</code>، <code>center</code>، <code>end</code>، <code>between</code>، <code>around</code>، <code>evenly</code>، <code>stretch</code>.</li>
  <li><code>grid-items</code> / <code>grid-self</code> / <code>grid-justify-items</code> / <code>grid-justify-self</code>: <code>start</code>، <code>center</code>، <code>end</code>، <code>stretch</code>.</li>
  <li><code>grid-col</code> / <code>grid-row</code>: عدد خالی یعنی <code>span n / span n</code>؛ مقدارهایی مثل <code>1/3</code> مستقیم رد می‌شوند.</li>
</ul>
{h2("cols", "ستون‌های دلخواه (grid-cols)")}
<p>بخش‌ها را با <code>|</code> جدا کنید. مثلاً <code>1fr|2fr|1fr</code> یعنی ستون وسط دو برابر است:</p>
{ex(
    '<div class="grid-cols=1fr|2fr|1fr grid-gap=10px">\n'
    '  <div class="bg=green-3 p=12px br=6px">۱fr</div>\n'
    '  <div class="bg=green-5 p=12px br=6px">۲fr</div>\n'
    '  <div class="bg=green-3 p=12px br=6px">۱fr</div>\n'
    '</div>',
    '<div class="grid-cols=1fr|2fr|1fr grid-gap=10px">'
    '<div class="bg=green-3 p=12px br=6px">۱fr</div>'
    '<div class="bg=green-5 p=12px br=6px">۲fr</div>'
    '<div class="bg=green-3 p=12px br=6px">۱fr</div>'
    "</div>",
)}
<p>می‌توانید اندازه‌ی ثابت هم بدهید: <code>grid-cols=240px|1fr</code> برای یک
ستون کنار و یک محتوای کشسان:</p>
{ex(
    '<div class="grid-cols=200px|1fr grid-gap=10px">\n'
    '  <div class="bg=slate-3 p=12px br=6px">کنار</div>\n'
    '  <div class="bg=slate-5 p=12px br=6px">محتوا</div>\n'
    '</div>',
    '<div class="grid-cols=200px|1fr grid-gap=10px">'
    '<div class="bg=slate-3 p=12px br=6px">کنار</div>'
    '<div class="bg=slate-5 p=12px br=6px">محتوا</div>'
    "</div>",
)}
{h2("span", "گسترش یک آیتم (grid-col و grid-row)")}
<p>عدد خالی یعنی «به اندازه‌ی n خانه». در مثال زیر آیتم اول دو ستون را می‌گیرد:</p>
{ex(
    '<div class="grid=3 grid-gap=10px">\n'
    '  <div class="grid-col=2 bg=pink-4 p=12px br=6px">grid-col=2</div>\n'
    '  <div class="bg=pink-3 p=12px br=6px">۳</div>\n'
    '  <div class="bg=pink-3 p=12px br=6px">۴</div>\n'
    '  <div class="bg=pink-3 p=12px br=6px">۵</div>\n'
    '</div>',
    '<div class="grid=3 grid-gap=10px">'
    '<div class="grid-col=2 bg=pink-4 p=12px br=6px">grid-col=2</div>'
    '<div class="bg=pink-3 p=12px br=6px">۳</div>'
    '<div class="bg=pink-3 p=12px br=6px">۴</div>'
    '<div class="bg=pink-3 p=12px br=6px">۵</div>'
    "</div>",
)}
<p>با شماره‌ی خطوط هم می‌شود: <code>grid-col=1/3</code> یعنی از خط ۱ تا خط ۳.
و <code>grid-row=2</code> آیتم را دو ردیف بلند می‌کند:</p>
{ex(
    '<div class="grid=3 grid-gap=10px">\n'
    '  <div class="grid-col=1/3 bg=blue-4 p=12px br=6px">grid-col=1/3</div>\n'
    '  <div class="grid-row=2 bg=blue-2 p=12px br=6px">grid-row=2</div>\n'
    '  <div class="bg=blue-3 p=12px br=6px">۳</div>\n'
    '  <div class="bg=blue-3 p=12px br=6px">۴</div>\n'
    '</div>',
    '<div class="grid=3 grid-gap=10px">'
    '<div class="grid-col=1/3 bg=blue-4 p=12px br=6px">grid-col=1/3</div>'
    '<div class="grid-row=2 bg=blue-2 p=12px br=6px">grid-row=2</div>'
    '<div class="bg=blue-3 p=12px br=6px">۳</div>'
    '<div class="bg=blue-3 p=12px br=6px">۴</div>'
    "</div>",
)}
{h2("area", "نام‌گذاری خانه‌ها (grid-area)")}
<p>اگر با <code>grid-template-areas</code> نام‌گذاری کرده باشید، هر آیتم با
<code>grid-area=نام</code> جای خودش را پیدا می‌کند. این مثال از یک استایل کوچک
برای تعریف نقشه استفاده می‌کند:</p>
{ex(
    '<div class="grid-cols=1fr|1fr grid-gap=10px"\n'
    '     style="grid-template-areas:\'header header\' \'main side\'">\n'
    '  <div class="grid-area=header bg=teal-5 p=12px br=6px">هدر</div>\n'
    '  <div class="grid-area=main bg=teal-3 p=12px br=6px">محتوا</div>\n'
    '  <div class="grid-area=side bg=teal-4 p=12px br=6px">کنار</div>\n'
    '</div>',
    '<div class="grid-cols=1fr|1fr grid-gap=10px" style="grid-template-areas:\'header header\' \'main side\'">'
    '<div class="grid-area=header bg=teal-5 p=12px br=6px">هدر</div>'
    '<div class="grid-area=main bg=teal-3 p=12px br=6px">محتوا</div>'
    '<div class="grid-area=side bg=teal-4 p=12px br=6px">کنار</div>'
    "</div>",
)}
{h2("gap", "فاصله‌ها")}
<p><code>grid-gap</code> هم افقی و هم عمودی را با هم تنظیم می‌کند:</p>
{ex(
    '<div class="grid=3 grid-gap=20px">\n'
    '  <div class="bg=yellow-3 p=12px br=6px">۱</div>\n'
    '  <div class="bg=yellow-3 p=12px br=6px">۲</div>\n'
    '  <div class="bg=yellow-3 p=12px br=6px">۳</div>\n'
    '  <div class="bg=yellow-3 p=12px br=6px">۴</div>\n'
    '  <div class="bg=yellow-3 p=12px br=6px">۵</div>\n'
    '  <div class="bg=yellow-3 p=12px br=6px">۶</div>\n'
    '</div>',
    '<div class="grid=3 grid-gap=20px">'
    '<div class="bg=yellow-3 p=12px br=6px">۱</div>'
    '<div class="bg=yellow-3 p=12px br=6px">۲</div>'
    '<div class="bg=yellow-3 p=12px br=6px">۳</div>'
    '<div class="bg=yellow-3 p=12px br=6px">۴</div>'
    '<div class="bg=yellow-3 p=12px br=6px">۵</div>'
    '<div class="bg=yellow-3 p=12px br=6px">۶</div>'
    "</div>",
)}
<p>برای فاصله‌ی افقی و عمودی جدا، از <code>grid-gap-x</code> و
<code>grid-gap-y</code> استفاده کنید:</p>
{ex(
    '<div class="grid=3 grid-gap-x=30px grid-gap-y=6px">\n'
    '  <div class="bg=red-3 p=10px br=6px">۱</div>\n'
    '  <div class="bg=red-3 p=10px br=6px">۲</div>\n'
    '  <div class="bg=red-3 p=10px br=6px">۳</div>\n'
    '  <div class="bg=red-3 p=10px br=6px">۴</div>\n'
    '  <div class="bg=red-3 p=10px br=6px">۵</div>\n'
    '  <div class="bg=red-3 p=10px br=6px">۶</div>\n'
    '</div>',
    '<div class="grid=3 grid-gap-x=30px grid-gap-y=6px">'
    '<div class="bg=red-3 p=10px br=6px">۱</div>'
    '<div class="bg=red-3 p=10px br=6px">۲</div>'
    '<div class="bg=red-3 p=10px br=6px">۳</div>'
    '<div class="bg=red-3 p=10px br=6px">۴</div>'
    '<div class="bg=red-3 p=10px br=6px">۵</div>'
    '<div class="bg=red-3 p=10px br=6px">۶</div>'
    "</div>",
)}
{h2("auto", "ردیف‌های خودکار (grid-auto-rows)")}
<p>وقتی آیتم‌ها از تعداد ردیف‌های تعریف‌شده بیشتر شوند، ردیف‌های اضافه با
<code>grid-auto-rows</code> ساخته می‌شوند:</p>
{ex(
    '<div class="grid=3 grid-auto-rows=70px grid-gap=10px">\n'
    '  <div class="bg=violet-3 p=10px br=6px">۱</div>\n'
    '  <div class="bg=violet-3 p=10px br=6px">۲</div>\n'
    '  <div class="bg=violet-3 p=10px br=6px">۳</div>\n'
    '  <div class="bg=violet-3 p=10px br=6px">۴</div>\n'
    '  <div class="bg=violet-3 p=10px br=6px">۵</div>\n'
    '  <div class="bg=violet-3 p=10px br=6px">۶</div>\n'
    '  <div class="bg=violet-5 p=10px br=6px">۷ (ردیف خودکار)</div>\n'
    '</div>',
    '<div class="grid=3 grid-auto-rows=70px grid-gap=10px">'
    '<div class="bg=violet-3 p=10px br=6px">۱</div>'
    '<div class="bg=violet-3 p=10px br=6px">۲</div>'
    '<div class="bg=violet-3 p=10px br=6px">۳</div>'
    '<div class="bg=violet-3 p=10px br=6px">۴</div>'
    '<div class="bg=violet-3 p=10px br=6px">۵</div>'
    '<div class="bg=violet-3 p=10px br=6px">۶</div>'
    '<div class="bg=violet-5 p=10px br=6px">۷ (ردیف خودکار)</div>'
    "</div>",
)}
{h2("align", "ترازبندی")}
<p><code>grid-justify</code> کل شبکه را افقی و <code>grid-content</code> آن را
عمودی تراز می‌کند (وقتی فضای اضافه دارید):</p>
{ex(
    '<div class="grid-cols=70px|70px|70px grid-justify=between grid-items=center bg=slate-2 p=10px br=6px" style="height:120px">\n'
    '  <div class="bg=blue-4 p=10px br=4px">۱</div>\n'
    '  <div class="bg=blue-5 p=10px br=4px">۲</div>\n'
    '  <div class="bg=blue-6 p=10px br=4px">۳</div>\n'
    '</div>',
    '<div class="grid-cols=70px|70px|70px grid-justify=between grid-items=center bg=slate-2 p=10px br=6px" style="height:120px">'
    '<div class="bg=blue-4 p=10px br=4px">۱</div>'
    '<div class="bg=blue-5 p=10px br=4px">۲</div>'
    '<div class="bg=blue-6 p=10px br=4px">۳</div>'
    "</div>",
)}
<p><code>grid-items</code> همه‌ی آیتم‌ها را در خانه‌شان تراز می‌کند و
<code>grid-self</code> فقط یک آیتم را:</p>
{ex(
    '<div class="grid=3 grid-items=center bg=slate-2 p=10px br=6px" style="height:140px">\n'
    '  <div class="bg=orange-4 p=10px br=4px">وسط</div>\n'
    '  <div class="bg=orange-5 p=10px br=4px grid-self=end">پایین</div>\n'
    '  <div class="bg=orange-6 p=10px br=4px grid-self=start">بالا</div>\n'
    '</div>',
    '<div class="grid=3 grid-items=center bg=slate-2 p=10px br=6px" style="height:140px">'
    '<div class="bg=orange-4 p=10px br=4px">وسط</div>'
    '<div class="bg=orange-5 p=10px br=4px grid-self=end">پایین</div>'
    '<div class="bg=orange-6 p=10px br=4px grid-self=start">بالا</div>'
    "</div>",
)}
<p>برای تراز افقی داخل هر خانه از <code>grid-justify-items</code> و
<code>grid-justify-self</code> استفاده کنید:</p>
{ex(
    '<div class="grid=3 grid-justify-items=center bg=slate-2 p=10px br=6px">\n'
    '  <div class="w=60px bg=green-4 p=10px br=4px">۱</div>\n'
    '  <div class="w=60px bg=green-5 p=10px br=4px">۲</div>\n'
    '  <div class="w=60px bg=green-6 p=10px br=4px grid-justify-self=end">۳</div>\n'
    '</div>',
    '<div class="grid=3 grid-justify-items=center bg=slate-2 p=10px br=6px">'
    '<div class="w=60px bg=green-4 p=10px br=4px">۱</div>'
    '<div class="w=60px bg=green-5 p=10px br=4px">۲</div>'
    '<div class="w=60px bg=green-6 p=10px br=4px grid-justify-self=end">۳</div>'
    "</div>",
)}
{h2("flow", "جریان خودکار (grid-flow)")}
<p><code>grid-flow=col</code> آیتم‌ها را به‌جای ردیف، در ستون‌ها می‌چیند.
<code>dense</code> هم خانه‌های خالی را پر می‌کند:</p>
{ex(
    '<div class="grid=3 grid-flow=col grid-auto-rows=60px grid-gap=10px">\n'
    '  <div class="bg=pink-3 p=10px br=6px">۱</div>\n'
    '  <div class="bg=pink-3 p=10px br=6px">۲</div>\n'
    '  <div class="bg=pink-3 p=10px br=6px">۳</div>\n'
    '  <div class="bg=pink-3 p=10px br=6px">۴</div>\n'
    '</div>',
    '<div class="grid=3 grid-flow=col grid-auto-rows=60px grid-gap=10px">'
    '<div class="bg=pink-3 p=10px br=6px">۱</div>'
    '<div class="bg=pink-3 p=10px br=6px">۲</div>'
    '<div class="bg=pink-3 p=10px br=6px">۳</div>'
    '<div class="bg=pink-3 p=10px br=6px">۴</div>'
    "</div>",
)}
{h2("responsive", "گرید واکنش‌گرا")}
<p>با واریانت‌های بریک‌پوینت می‌توانید تعداد ستون‌ها را در عرض‌های مختلف عوض کنید.
مثال: یک ستون در موبایل، دو ستون از <code>sm</code> و سه ستون از <code>lg</code>:</p>
{ex(
    '<div class="grid-cols=1fr sm:grid-cols=1fr|1fr lg:grid-cols=1fr|1fr|1fr grid-gap=10px">\n'
    '  <div class="bg=teal-3 p=12px br=6px">۱</div>\n'
    '  <div class="bg=teal-4 p=12px br=6px">۲</div>\n'
    '  <div class="bg=teal-5 p=12px br=6px">۳</div>\n'
    '</div>',
    '<div class="grid-cols=1fr sm:grid-cols=1fr|1fr lg:grid-cols=1fr|1fr|1fr grid-gap=10px">'
    '<div class="bg=teal-3 p=12px br=6px">۱</div>'
    '<div class="bg=teal-4 p=12px br=6px">۲</div>'
    '<div class="bg=teal-5 p=12px br=6px">۳</div>'
    "</div>",
)}
{callout("tip", "پیش‌تنظیم <code>grid=auto-200px</code> خودش واکنش‌گراست و در بیشتر کارت‌ها به واریانت نیاز ندارد.")}
{h2("summary", "خلاصه")}
<ul>
  <li><code>grid=...</code> چیدمان آماده می‌سازد؛ <code>grid-cols</code> آن را بازنویسی می‌کند.</li>
  <li><code>grid-cols</code> و <code>grid-rows</code> بخش‌ها را با <code>|</code> می‌گیرند.</li>
  <li><code>grid-col</code> / <code>grid-row</code> یک آیتم را چند خانه گسترش می‌دهند.</li>
  <li><code>grid-gap</code> فاصله‌ی هر دو محور است؛ <code>-x</code> و <code>-y</code> جدا.</li>
  <li><code>grid-items</code> / <code>grid-self</code> عمودی و <code>grid-justify-items</code> / <code>grid-justify-self</code> افقی تراز می‌کنند.</li>
</ul>
"""
    return {
        "slug": "grid",
        "title": "گرید",
        "heading": "گرید",
        "lead": "چیدمان دو‌بعدی با پیش‌تنظیم‌ها، ستون‌های دلخواه و گسترش آیتم‌ها.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: display
# --------------------------------------------------------------------------
def page_display():
    body = f"""
{h2("what", "کلاس d")}
<p><code>d=...</code> ویژگی <code>display</code> را تنظیم می‌کند. این کلاس تعیین می‌کند
یک عنصر چطور در صفحه رفتار کند.</p>
{h2("values", "مقدارهای پرکاربرد")}
{table(
    ["مقدار", "نتیجه"],
    [
        [c("d=block"), "بلوک؛ تمام عرض را می‌گیرد"],
        [c("d=inline"), "درون‌خطی؛ فقط به اندازه‌ی محتوا"],
        [c("d=inline-block"), "درون‌خطی ولی با عرض/ارتفاع قابل تنظیم"],
        [c("d=flex"), "فلکس (برای چیدمان)"],
        [c("d=inline-flex"), "فلکس درون‌خطی"],
        [c("d=grid"), "گرید"],
        [c("d=none"), "پنهان"],
        [c("d=contents"), "حذف جعبه، نگه‌داشتن فرزندان"],
        [c("d=table") + " / " + c("d=table-row") + " / " + c("d=table-cell"), "رفتار جدول"],
        [c("d=flow-root"), "بلوک با نگه‌داشتن شناورها (clearfix)"],
    ],
)}
{h2("examples", "مثال‌ها")}
<p><code>block</code> در مقابل <code>inline-block</code>:</p>
{ex(
    '<span class="d=block bg=blue-3 p=8px mb=6px">block</span>\n'
    '<span class="d=inline-block bg=green-3 p=8px">inline-block</span>\n'
    '<span class="d=inline-block bg=green-4 p=8px">inline-block</span>',
    '<span class="d=block bg=blue-3 p=8px mb=6px">block</span>'
    '<span class="d=inline-block bg=green-3 p=8px">inline-block</span>'
    '<span class="d=inline-block bg=green-4 p=8px">inline-block</span>',
)}
<p>پنهان‌کردن یک عنصر با <code>d=none</code>:</p>
{ex(
    '<div class="bg=red-3 p=8px mb=6px">این دیده می‌شود</div>\n'
    '<div class="d=none">این دیده نمی‌شود</div>\n'
    '<div class="bg=green-3 p=8px">این هم دیده می‌شود</div>',
    '<div class="bg=red-3 p=8px mb=6px">این دیده می‌شود</div>'
    '<div class="d=none">این دیده نمی‌شود</div>'
    '<div class="bg=green-3 p=8px">این هم دیده می‌شود</div>',
)}
<p><code>d=grid</code> یک شبکه‌ی ساده می‌سازد (ستون‌ها را با <code>style</code> تعریف می‌کنیم):</p>
{ex(
    '<div class="d=grid flex-gap=8px" style="grid-template-columns:repeat(3,1fr)">\n'
    '  <div class="bg=blue-3 p=10px br=6px">۱</div>\n'
    '  <div class="bg=blue-4 p=10px br=6px">۲</div>\n'
    '  <div class="bg=blue-5 p=10px br=6px">۳</div>\n'
    '</div>',
    '<div class="d=grid flex-gap=8px" style="grid-template-columns:repeat(3,1fr)">'
    '<div class="bg=blue-3 p=10px br=6px">۱</div>'
    '<div class="bg=blue-4 p=10px br=6px">۲</div>'
    '<div class="bg=blue-5 p=10px br=6px">۳</div>'
    '</div>',
)}
{callout("tip", "برای چیدمان‌های ساده، <code>d=flex</code> را با <code>flex-dir</code>، <code>flex-items</code> و <code>flex-gap</code> ترکیب کنید.")}
"""
    return {
        "slug": "display",
        "title": "نمایش",
        "heading": "نمایش",
        "lead": "رفتار display را با کلاس d کنترل کنید.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: buttons
# --------------------------------------------------------------------------
def page_buttons():
    body = f"""
<p>کلاس <code>btn</code> ظاهر آماده‌ی بوت‌استرپی می‌سازد: فاصله‌ی داخلی،
اندازه‌ی فونت، گوشه‌ی گرد، رنگ متن خودکار و حالت‌های hover/active/focus/disabled.
کافی است رنگ پالت را بعد از <code>=</code> بنویسید. اندازه‌ی دکمه با
<code>btn-size</code> تنظیم می‌شود و همه‌ی فاصله‌ها با <code>em</code> نسبت به آن
اسکیل می‌شوند.</p>

{h2("classes", "کلاس‌های دکمه")}
{table(
    ["کلاس", "توضیح"],
    [
        [c("btn=color"), "دکمه‌ی پایه (پیش‌فرض <code>1rem</code>)."],
        [c("btn-size=1.2rem"), "اندازه‌ی دکمه؛ هر طول CSS پذیرفته می‌شود."],
    ],
)}
{callout("info", "رنگ را با نام پالت بدهید؛ مثلاً <code>btn=red-14</code>، <code>btn=blue-8</code> یا <code>btn=slate-2</code>. رنگ خام مثل <code>btn=#0d6efd</code> هم پذیرفته می‌شود و رنگ متن روشن/تیره خودکار انتخاب می‌شود.")}

{h2("basic", "دکمه‌ی پایه")}
{ex(
    '<button class="btn=red-14">حذف</button>\n'
    '<button class="btn=blue-8">ذخیره</button>\n'
    '<button class="btn=green-10">تأیید</button>',
    '<button class="btn=red-14">حذف</button>'
    '<button class="btn=blue-8">ذخیره</button>'
    '<button class="btn=green-10">تأیید</button>',
)}

{h2("sizes", "اندازه‌ها")}
{ex(
    '<button class="btn=blue-8 btn-size=0.85rem">کوچک</button>\n'
    '<button class="btn=blue-8">معمولی</button>\n'
    '<button class="btn=blue-8 btn-size=1.2rem">بزرگ</button>',
    '<button class="btn=blue-8 btn-size=0.85rem">کوچک</button>'
    '<button class="btn=blue-8">معمولی</button>'
    '<button class="btn=blue-8 btn-size=1.2rem">بزرگ</button>',
)}

{h2("palette", "رنگ‌های مختلف")}
{ex(
    '<button class="btn=red-14">red-14</button>\n'
    '<button class="btn=orange-10">orange-10</button>\n'
    '<button class="btn=teal-10">teal-10</button>\n'
    '<button class="btn=violet-10">violet-10</button>\n'
    '<button class="btn=slate-12">slate-12</button>',
    '<button class="btn=red-14">red-14</button>'
    '<button class="btn=orange-10">orange-10</button>'
    '<button class="btn=teal-10">teal-10</button>'
    '<button class="btn=violet-10">violet-10</button>'
    '<button class="btn=slate-12">slate-12</button>',
)}

{h2("transparent", "دکمه‌ی شفاف (bg=none)")}
<p>با کلاس <code>bg=none</code> پس‌زمینه‌ی دکمه شفاف می‌شود. چون کلاس‌های بعدی
روی قبلی را می‌پوشانند، <code>bg=none</code> را بعد از <code>btn</code> بنویسید و
رنگ متن و حاشیه را خودتان تعیین کنید:</p>
{ex(
    '<button class="btn=blue-8 bg=none t-color=blue-8 border=1px|solid|blue-8">شفاف آبی</button>\n'
    '<button class="btn=red-14 bg=none t-color=red-14 border=1px|solid|red-14">شفاف قرمز</button>',
    '<button class="btn=blue-8 bg=none t-color=blue-8 border=1px|solid|blue-8">شفاف آبی</button>'
    '<button class="btn=red-14 bg=none t-color=red-14 border=1px|solid|red-14">شفاف قرمز</button>',
)}

{h2("link", "دکمه به شکل لینک")}
<p>همان کلاس‌ها روی <code>a</code> هم کار می‌کنند:</p>
{ex(
    '<a href="#" class="btn=teal-10">لینک دکمه‌ای</a>',
    '<a href="#" class="btn=teal-10">لینک دکمه‌ای</a>',
)}

{h2("disabled", "حالت غیرفعال")}
{ex(
    '<button class="btn=blue-8" disabled>غیرفعال</button>\n'
    '<button class="btn=blue-8">فعال</button>',
    '<button class="btn=blue-8" disabled>غیرفعال</button>'
    '<button class="btn=blue-8">فعال</button>',
)}
{callout("tip", "دکمه‌ها به‌صورت خودکار حالت <code>hover</code>، <code>active</code>، <code>focus-visible</code> و <code>disabled</code> دارند؛ لازم نیست خودتان بنویسید.")}

{h2("glass", "دکمه‌ی شیشه‌ای (btn-glass)")}
<p>نسخه‌ی شیشه‌ای همان ساختار دکمه‌ی عادی را دارد (padding، radius، shadow،
focus و disabled) و فقط پس‌زمینه‌اش شیشه‌ای می‌شود. حاشیه به رنگ انتخاب‌شده و
متن با رنگ تم است. <code>btn-glass</code> بدون عدد پس‌زمینه‌ی شفاف و بدون بلور
دارد؛ با افزودن سطح <code>1</code> تا <code>10</code> بلور
(<code>level * 0.35px</code>) و اشباع (<code>100% + level * 10%</code>) بالا
می‌رود و یک تینت خیلی کم از رنگ روی پس‌زمینه می‌نشیند:</p>
{table(
    ["کلاس", "بلور", "اشباع"],
    [
        [c("btn-glass"), "بدون بلور", "—"],
        [c("btn-glass-1"), c("blur(0.35px)"), c("saturate(110%)")],
        [c("btn-glass-5"), c("blur(1.75px)"), c("saturate(150%)")],
        [c("btn-glass-10"), c("blur(3.5px)"), c("saturate(200%)")],
    ],
)}
{ex(
    '<div class="bg-img-url=pattern.svg bg-img-size=cover bg-img-pos=center p=24px br=14px d=flex flex-wrap=wrap flex-gap=12px flex-items=center">\n'
    '  <button class="btn-glass=blue-4">Outline glass</button>\n'
    '  <button class="btn-glass-3=blue-4">Glass 3</button>\n'
    '  <button class="btn-glass-8=blue-4">Glass 8</button>\n'
    '</div>',
    '<div class="bg-img-url=pattern.svg bg-img-size=cover bg-img-pos=center p=24px br=14px d=flex flex-wrap=wrap flex-gap=12px flex-items=center">'
    '<button class="btn-glass=blue-4">Outline glass</button>'
    '<button class="btn-glass-3=blue-4">Glass 3</button>'
    '<button class="btn-glass-8=blue-4">Glass 8</button>'
    '</div>',
)}
<p>رنگ‌های دیگر:</p>
{ex(
    '<div class="bg-gradient=linear|135deg|violet-8|pink-10 p=24px br=14px d=flex flex-wrap=wrap flex-gap=12px flex-items=center">\n'
    '  <button class="btn-glass-5=slate-2">روشن</button>\n'
    '  <button class="btn-glass-5=teal-4">فیروزه‌ای</button>\n'
    '  <button class="btn-glass-5=orange-4">نارنجی</button>\n'
    '  <button class="btn-glass-5=red-4">قرمز</button>\n'
    '</div>',
    '<div class="bg-gradient=linear|135deg|violet-8|pink-10 p=24px br=14px d=flex flex-wrap=wrap flex-gap=12px flex-items=center">'
    '<button class="btn-glass-5=slate-2">روشن</button>'
    '<button class="btn-glass-5=teal-4">فیروزه‌ای</button>'
    '<button class="btn-glass-5=orange-4">نارنجی</button>'
    '<button class="btn-glass-5=red-4">قرمز</button>'
    '</div>',
)}
{callout("info", "در حالت <code>hover</code> یک تینت خیلی کم از رنگ به پس‌زمینه اضافه می‌شود و رنگ متن به همان رنگ انتخاب‌شده تغییر می‌کند. حالت‌های <code>active</code>، <code>focus-visible</code> و <code>disabled</code> هم مثل دکمه‌های معمولی هستند.")}

{h2("neu", "دکمه‌ی نئومورفیک (btn-neu)")}
<p><code>btn-neu=1..10</code> دکمه‌ی برجسته و <code>btn-neu-inset=1..10</code>
دکمه‌ی فرورفته می‌سازد. مقدار می‌تواند هر طول CSS هم باشد (مثلاً
<code>btn-neu=1rem</code>)؛ عدد
<code>1..10</code> به همان تعداد <code>px</code> تبدیل می‌شود. فاصله، اندازه‌ی
سایه را کنترل می‌کند (offset برابر فاصله و blur دو برابر آن).
پس‌زمینه شفاف است تا سطح والد دیده شود و سایه/هایلایت دکمه را مشخص می‌کند.
رنگ سایه‌ها از توکن‌های تم <code>neu-shadow</code> و <code>neu-highlight</code>
می‌آید، پس در تم روشن و <code>data-theme="dark"</code> خودکار عوض می‌شوند.</p>
{ex(
    '<div class="bg=surface p=24px br=14px d=flex flex-wrap=wrap flex-gap=16px flex-items=center">\n'
    '  <button class="btn-neu=3">برجسته</button>\n'
    '  <button class="btn-neu-inset=3">فرورفته</button>\n'
    '  <button class="btn-neu=1rem">با rem</button>\n'
    '  <button class="btn-neu=1">نرم</button>\n'
    '  <button class="btn-neu=10">عمیق</button>\n'
    '</div>',
    '<div class="bg=surface p=24px br=14px d=flex flex-wrap=wrap flex-gap=16px flex-items=center">'
    '<button class="btn-neu=3">برجسته</button>'
    '<button class="btn-neu-inset=3">فرورفته</button>'
    '<button class="btn-neu=1rem">با rem</button>'
    '<button class="btn-neu=1">نرم</button>'
    '<button class="btn-neu=10">عمیق</button>'
    '</div>',
)}
{callout("info", "در حالت <code>hover</code> سایه‌ها فشرده‌تر می‌شوند و حرکت transform وجود ندارد. در حالت <code>active</code> دکمه‌ی برجسته فرورفته می‌شود.")}
"""
    return {
        "slug": "buttons",
        "title": "دکمه‌ها",
        "heading": "دکمه‌ها",
        "lead": "دکمه‌های آماده با سه اندازه، رنگ پالت و حالت‌های تعاملی.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: forms
# --------------------------------------------------------------------------
def page_forms():
    body = f"""
<p>خانواده‌ی فرم با دکمه‌ها هماهنگ است: بوردر رنگی، سایه‌ی کوچیک، حلقه‌ی
focus تینت‌دار و اندازه‌گذاری با <code>em</code>. مقدار هر کلاس، رنگ accent است؛
یعنی می‌توانید کلید پالت (<code>pink-10</code>) یا رنگ خام
(<code>#ea2d8c</code>) بدهید.</p>

{h2("classes", "یوتیلیتی‌های فرم")}
{table(
    ["کلاس", "عنصر"],
    [
        [c("input-text"), "ورودی متنی"],
        [c("input-area"), "textarea"],
        [c("input-select"), "select با فلش سفارشی"],
        [c("input-check"), "checkbox با تیک SVG"],
        [c("input-radio"), "radio"],
        [c("input-switch"), "سوییچ"],
        [c("input-range"), "اسلایدر با thumb سفارشی"],
        [c("input-file"), "ورودی فایل با دکمه‌ی سفارشی"],
        [c("input-color"), "ورودی رنگ"],
    ],
)}
{callout("info", "اندازه‌ی همه‌ی کنترل‌ها با <code>input-&lt;kind&gt;-size=&lt;length&gt;</code> تنظیم می‌شود؛ پیش‌فرض <code>1rem</code> است. مثلاً <code>input-text-size=1.2rem</code> یا <code>input-select-size=14px</code>.")}

{h2("text", "ورودی متنی (input-text)")}
{ex(
    '<input type="text" class="input-text=blue-8" placeholder="معمولی">\n'
    '<input type="text" class="input-text=blue-8 input-text-size=1.2rem" placeholder="بزرگ">',
    '<div class="d=flex flex-wrap=wrap flex-gap=10px flex-items=center">'
    '<input type="text" class="input-text=blue-8" placeholder="معمولی">'
    '<input type="text" class="input-text=blue-8 input-text-size=1.2rem" placeholder="بزرگ">'
    '</div>',
)}
<p>روی عنصر کلیک کنید تا حلقه‌ی focus را ببینید:</p>
{ex(
    '<input type="text" class="input-text=pink-10" placeholder="رنگ accent صورتی">\n'
    '<input type="text" class="input-text=teal-10" placeholder="رنگ accent فیروزه‌ای">\n'
    '<input type="text" class="input-text=blue-8" placeholder="غیرفعال" disabled>',
    '<div class="d=flex flex-wrap=wrap flex-gap=10px flex-items=center">'
    '<input type="text" class="input-text=pink-10" placeholder="رنگ accent صورتی">'
    '<input type="text" class="input-text=teal-10" placeholder="رنگ accent فیروزه‌ای">'
    '<input type="text" class="input-text=blue-8" placeholder="غیرفعال" disabled>'
    '</div>',
)}
{h2("placeholder", "رنگ و سایز placeholder")}
<p>کلاس <code>placeholder</code> ظاهر متن راهنمای ورودی را تنظیم می‌کند.
فرم ساده رنگ می‌گیرد و فرم <code>رنگ|سایز</code> هر دو را:</p>
{ex(
    '<input type="text" class="input-text=blue-8 placeholder=pink-10" placeholder="placeholder صورتی">\n'
    '<input type="text" class="input-text=blue-8 placeholder=teal-10|1.1rem mt=8px" placeholder="رنگ + سایز بزرگ‌تر">',
    '<div class="d=flex flex-wrap=wrap flex-gap=10px flex-items=center">'
    '<input type="text" class="input-text=blue-8 placeholder=pink-10" placeholder="placeholder صورتی">'
    '<input type="text" class="input-text=blue-8 placeholder=teal-10|1.1rem" placeholder="رنگ + سایز بزرگ‌تر">'
    '</div>',
)}

{h2("area", "ناحیه‌ی متنی (input-area)")}
{ex(
    '<textarea class="input-area=violet-10" placeholder="متن خود را بنویسید..."></textarea>',
    '<textarea class="input-area=violet-10" placeholder="متن خود را بنویسید..."></textarea>',
)}

{h2("select", "انتخاب (input-select)")}
<p>منوی بازشونده‌ی سلکت، آپشن‌ها و گروه‌ها هم استایل می‌گیرند
(<code>::picker(select)</code>، <code>option</code>، <code>option:checked</code>
و <code>optgroup</code>)؛ در حالت عادی با رنگ accent و در حالت شیشه‌ای/نئو با
رنگ‌های سطح تم.</p>
{ex(
    '<select class="input-select=green-10">\n'
    '  <option>گزینه‌ی اول</option>\n'
    '  <option>گزینه‌ی دوم</option>\n'
    '  <option>گزینه‌ی سوم</option>\n'
    '</select>',
    '<select class="input-select=green-10">'
    '<option>گزینه‌ی اول</option>'
    '<option>گزینه‌ی دوم</option>'
    '<option>گزینه‌ی سوم</option>'
    '</select>',
)}

{h2("check", "چک‌باکس (input-check)")}
{ex(
    '<label class="d=inline-flex flex-items=center flex-gap=8px m=0 mr=16px">\n'
    '  <input type="checkbox" class="input-check=pink-10" checked> انتخاب شده\n'
    '</label>\n'
    '<label class="d=inline-flex flex-items=center flex-gap=8px m=0">\n'
    '  <input type="checkbox" class="input-check=pink-10"> انتخاب نشده\n'
    '</label>',
    '<label class="d=inline-flex flex-items=center flex-gap=8px m=0 mr=16px">'
    '<input type="checkbox" class="input-check=pink-10" checked> انتخاب شده</label>'
    '<label class="d=inline-flex flex-items=center flex-gap=8px m=0">'
    '<input type="checkbox" class="input-check=pink-10"> انتخاب نشده</label>',
)}

{h2("radio", "رادیو (input-radio)")}
{ex(
    '<label class="d=inline-flex flex-items=center flex-gap=8px m=0 mr=16px">\n'
    '  <input type="radio" name="r" class="input-radio=blue-8" checked> اول\n'
    '</label>\n'
    '<label class="d=inline-flex flex-items=center flex-gap=8px m=0">\n'
    '  <input type="radio" name="r" class="input-radio=blue-8"> دوم\n'
    '</label>',
    '<label class="d=inline-flex flex-items=center flex-gap=8px m=0 mr=16px">'
    '<input type="radio" name="r" class="input-radio=blue-8" checked> اول</label>'
    '<label class="d=inline-flex flex-items=center flex-gap=8px m=0">'
    '<input type="radio" name="r" class="input-radio=blue-8"> دوم</label>',
)}

{h2("switch", "سوییچ (input-switch)")}
{ex(
    '<label class="d=inline-flex flex-items=center flex-gap=8px m=0 mr=16px">\n'
    '  <input type="checkbox" class="input-switch=green-10" checked> روشن\n'
    '</label>\n'
    '<label class="d=inline-flex flex-items=center flex-gap=8px m=0">\n'
    '  <input type="checkbox" class="input-switch=green-10"> خاموش\n'
    '</label>',
    '<label class="d=inline-flex flex-items=center flex-gap=8px m=0 mr=16px">'
    '<input type="checkbox" class="input-switch=green-10" checked> روشن</label>'
    '<label class="d=inline-flex flex-items=center flex-gap=8px m=0">'
    '<input type="checkbox" class="input-switch=green-10"> خاموش</label>',
)}

{h2("range", "اسلایدر (input-range)")}
{ex(
    '<input type="range" class="input-range=pink-10" value="60">',
    '<input type="range" class="input-range=pink-10" value="60">',
)}

{h2("file", "ورودی فایل (input-file)")}
{ex(
    '<input type="file" class="input-file=blue-8">',
    '<input type="file" class="input-file=blue-8">',
)}

{h2("color", "ورودی رنگ (input-color)")}
{ex(
    '<input type="color" class="input-color=pink-10" value="#ea2d8c">',
    '<input type="color" class="input-color=pink-10" value="#ea2d8c">',
)}

{h2("glass", "واریانت شیشه‌ای")}
<p>هر کنترل <code>input-&lt;kind&gt;-glass=&lt;color&gt;</code> دارد (بدون بلور و
با پس‌زمینه‌ی شفاف) و سطوح <code>1</code> تا <code>10</code> برای بلور و تینت
رنگ:</p>
{ex(
    '<input type="text" class="input-text-glass=pink" placeholder="بدون بلور">\n'
    '<input type="text" class="input-text-glass-5=pink" placeholder="بلور ۵">\n'
    '<select class="input-select-glass-5=violet-10"><option>select شیشه‌ای</option></select>',
    '<div class="d=flex flex-wrap=wrap flex-gap=10px flex-items=center">'
    '<input type="text" class="input-text-glass=pink" placeholder="بدون بلور">'
    '<input type="text" class="input-text-glass-5=pink" placeholder="بلور ۵">'
    '<select class="input-select-glass-5=violet-10"><option>select شیشه‌ای</option></select>'
    '</div>',
)}

{h2("neu", "واریانت نئومورفیک")}
<p><code>input-&lt;kind&gt;-neu=1..10</code> (یا هر طول CSS مثل
<code>1rem</code>) برجسته و <code>-neu-inset</code> فرورفته است. پس‌زمینه شفاف
است و سایه/هایلایت از توکن‌های تم می‌آید؛ برجسته در فوکوس inset می‌شود و inset
در فوکوس سایه‌های پررنگ‌تر می‌گیرد. در حالت نئو، انتخاب‌شدن چک‌باکس، رادیو و
سوییچ رنگ اضافه نمی‌کند؛ فقط حالت سایه بین برجسته و فرورفته جابه‌جا می‌شود
(برجسته ← فرورفته و فرورفته ← برجسته). دستگیره‌ی سوییچ مثل قبل جابه‌جا می‌شود.</p>
{ex(
    '<div class="bg=surface p=24px br=14px d=flex flex-wrap=wrap flex-gap=16px flex-items=center">\n'
    '  <input type="text" class="input-text-neu=3" placeholder="برجسته">\n'
    '  <input type="text" class="input-text-neu-inset=3" placeholder="فرورفته">\n'
    '  <select class="input-select-neu=1rem"><option>select نئو</option></select>\n'
    '  <label class="d=inline-flex flex-items=center flex-gap=8px m=0">\n'
    '    <input type="radio" name="neu-r" class="input-radio-neu=3" checked> رادیو\n'
    '  </label>\n'
    '  <label class="d=inline-flex flex-items=center flex-gap=8px m=0">\n'
    '    <input type="checkbox" class="input-check-neu=3" checked> چک‌باکس\n'
    '  </label>\n'
    '  <label class="d=inline-flex flex-items=center flex-gap=8px m=0">\n'
    '    <input type="checkbox" class="input-switch-neu=3" checked> سوییچ\n'
    '  </label>\n'
    '</div>',
    '<div class="bg=surface p=24px br=14px d=flex flex-wrap=wrap flex-gap=16px flex-items=center">'
    '<input type="text" class="input-text-neu=3" placeholder="برجسته">'
    '<input type="text" class="input-text-neu-inset=3" placeholder="فرورفته">'
    '<select class="input-select-neu=1rem"><option>select نئو</option></select>'
    '<label class="d=inline-flex flex-items=center flex-gap=8px m=0">'
    '<input type="radio" name="neu-r" class="input-radio-neu=3" checked> رادیو</label>'
    '<label class="d=inline-flex flex-items=center flex-gap=8px m=0">'
    '<input type="checkbox" class="input-check-neu=3" checked> چک‌باکس</label>'
    '<label class="d=inline-flex flex-items=center flex-gap=8px m=0">'
    '<input type="checkbox" class="input-switch-neu=3" checked> سوییچ</label>'
    '</div>',
)}

{h2("sizes", "اندازه‌ها کنار هم")}
{ex(
    '<input type="text" class="input-text=teal-10 input-text-size=0.85rem" placeholder="small">\n'
    '<input type="text" class="input-text=teal-10" placeholder="normal">\n'
    '<input type="text" class="input-text=teal-10 input-text-size=1.2rem" placeholder="large">',
    '<div class="d=flex flex-wrap=wrap flex-gap=10px flex-items=center">'
    '<input type="text" class="input-text=teal-10 input-text-size=0.85rem" placeholder="small">'
    '<input type="text" class="input-text=teal-10" placeholder="normal">'
    '<input type="text" class="input-text=teal-10 input-text-size=1.2rem" placeholder="large">'
    '</div>',
)}
<p>همه‌ی کنترل‌ها یوتیلیتی <code>input-&lt;kind&gt;-size</code> دارند؛ مثلاً
<code>input-select-size</code> و <code>input-check-size</code>:</p>
{ex(
    '<select class="input-select=violet-10 input-select-size=0.85rem"><option>small</option></select>\n'
    '<select class="input-select=violet-10"><option>normal</option></select>\n'
    '<select class="input-select=violet-10 input-select-size=1.2rem"><option>large</option></select>',
    '<div class="d=flex flex-wrap=wrap flex-gap=10px flex-items=center">'
    '<select class="input-select=violet-10 input-select-size=0.85rem"><option>small</option></select>'
    '<select class="input-select=violet-10"><option>normal</option></select>'
    '<select class="input-select=violet-10 input-select-size=1.2rem"><option>large</option></select>'
    '</div>',
)}
{table(
    ["کنترل", "یوتیلیتی سایز"],
    [
        [c("t"), c("input-text-size")],
        [c("area"), c("input-area-size")],
        [c("select"), c("input-select-size")],
        [c("check"), c("input-check-size")],
        [c("radio"), c("input-radio-size")],
        [c("switch"), c("input-switch-size")],
        [c("range"), c("input-range-size")],
        [c("file"), c("input-file-size")],
        [c("color"), c("input-color-size")],
    ],
)}
{callout("tip", "همه‌ی کنترل‌ها حالت‌های <code>:focus</code>، <code>:disabled</code>، <code>::placeholder</code> و (برای چک‌باکس و سوییچ) <code>:checked</code> را خودکار دارند. رنگ accent روی بوردر، حلقه‌ی focus و عناصر انتخاب‌شده اثر می‌گذارد.")}
"""
    return {
        "slug": "forms",
        "title": "فرم‌ها",
        "heading": "فرم‌ها",
        "lead": "ورودی‌های هماهنگ با دکمه‌ها: متن، انتخاب، چک‌باکس، سوییچ، اسلایدر و بیشتر.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: dividers & rings
# --------------------------------------------------------------------------
def page_dividers():
    body = f"""
<p>دو ابزار برای جدا کردن و برجسته‌کردن بدون شلوغی: خط بین فرزندان
(<code>divide</code>) و حلقه‌ی رنگی دور عنصر (<code>ring</code>).</p>

{h2("classes", "کلاس‌ها")}
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("divide") + " / " + c("divide-y"), "border-top بین فرزندان", c("divide=1px|slate-6")],
        [c("divide-x"), "border-left بین فرزندان", c("divide-x=1px|slate-6")],
        [c("ring"), "box-shadow حلقه", c("ring=2px|blue-5")],
        [c("ring-width"), "ضخامت حلقه", c("ring-width=2px")],
        [c("ring-color"), "رنگ حلقه", c("ring-color=blue-5")],
    ],
)}
{callout("info", "<code>divide</code> به همه‌ی فرزندان بعد از اولی یک خط می‌دهد (سلکتور <code>&gt; * + *</code>)، پس لازم نیست به هر آیتم جدا کلاس بدهید. مقدارش مثل <code>border</code> است: <code>ضخامت|رنگ</code>.")}

{h2("y", "خط افقی بین ردیف‌ها (divide)")}
{ex(
    '<div class="divide=1px|slate-6 bg=#fff br=8px overflow=hidden">\n'
    '  <div class="p=12px">ردیف اول</div>\n'
    '  <div class="p=12px">ردیف دوم</div>\n'
    '  <div class="p=12px">ردیف سوم</div>\n'
    '</div>',
    '<div class="divide=1px|slate-6 bg=#fff br=8px overflow=hidden">'
    '<div class="p=12px">ردیف اول</div>'
    '<div class="p=12px">ردیف دوم</div>'
    '<div class="p=12px">ردیف سوم</div>'
    '</div>',
)}

{h2("x", "خط عمودی بین ستون‌ها (divide-x)")}
{ex(
    '<div class="divide-x=1px|slate-6 d=flex bg=#fff br=8px overflow=hidden">\n'
    '  <div class="p=12px flex-grow=1">ستون ۱</div>\n'
    '  <div class="p=12px flex-grow=1">ستون ۲</div>\n'
    '  <div class="p=12px flex-grow=1">ستون ۳</div>\n'
    '</div>',
    '<div class="divide-x=1px|slate-6 d=flex bg=#fff br=8px overflow=hidden">'
    '<div class="p=12px flex-grow=1">ستون ۱</div>'
    '<div class="p=12px flex-grow=1">ستون ۲</div>'
    '<div class="p=12px flex-grow=1">ستون ۳</div>'
    '</div>',
)}

{h2("ring", "حلقه‌ی رنگی (ring)")}
<p><code>ring</code> با <code>box-shadow</code> یک حلقه می‌کشد؛ فضای چیدمان را
اشغال نمی‌کند و برای برجسته‌کردن focus/hover عالی است. مقدارش
<code>ضخامت|رنگ</code> است:</p>
{ex(
    '<div class="d=flex flex-gap=14px flex-wrap=wrap">\n'
    '  <div class="ring=2px|blue-5 bg=#fff p=12px br=8px">ring=2px</div>\n'
    '  <div class="ring=4px|pink-8 bg=#fff p=12px br=8px">ring=4px</div>\n'
    '  <div class="ring=3px|green-8 bg=#fff p=12px br=8px">ring سبز</div>\n'
    '</div>',
    '<div class="d=flex flex-gap=14px flex-wrap=wrap">'
    '<div class="ring=2px|blue-5 bg=#fff p=12px br=8px">ring=2px</div>'
    '<div class="ring=4px|pink-8 bg=#fff p=12px br=8px">ring=4px</div>'
    '<div class="ring=3px|green-8 bg=#fff p=12px br=8px">ring سبز</div>'
    '</div>',
)}
<p>برای ترکیب قطعی، <code>ring-width</code> و <code>ring-color</code> را جدا بدهید:</p>
{ex(
    '<div class="ring-width=3px ring-color=violet-8 bg=#fff p=12px br=8px">ring-width + ring-color</div>',
    '<div class="ring-width=3px ring-color=violet-8 bg=#fff p=12px br=8px">ring-width + ring-color</div>',
)}
{callout("warn", "<code>ring</code> از <code>box-shadow</code> استفاده می‌کند؛ اگر بعداً <code>sh</code> یا <code>ring</code> دیگری بدهید، قبلی را بازنویسی می‌کند.")}
"""
    return {
        "slug": "dividers",
        "title": "جداکننده و رینگ",
        "heading": "جداکننده و رینگ",
        "lead": "خط بین فرزندان با divide و حلقه‌ی رنگی با ring.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: tables
# --------------------------------------------------------------------------
def page_tables():
    body = f"""
<p>پنج ویژگی مخصوص جدول داریم که رفتار چیدمان و ظاهر خانه‌ها را کنترل می‌کنند.
خود جدول را با <code>d=table</code> (یا تگ <code>table</code>) می‌سازید.</p>

{h2("classes", "کلاس‌های جدول")}
{table(
    ["کلاس", "ویژگی CSS", "مثال"],
    [
        [c("table-layout"), "table-layout", c("table-layout=fixed")],
        [c("border-collapse"), "border-collapse", c("border-collapse=collapse")],
        [c("border-spacing"), "border-spacing", c("border-spacing=0|8px")],
        [c("caption-side"), "caption-side", c("caption-side=bottom")],
        [c("empty-cells"), "empty-cells", c("empty-cells=hide")],
    ],
)}

{h2("layout", "چیدمان جدول (table-layout)")}
<p><code>fixed</code> عرض ستون‌ها را بر اساس عرض تعریف‌شده ثابت می‌کند و
<code>auto</code> (پیش‌فرض) بر اساس محتوا. <code>border-collapse=collapse</code>
حاشیه‌های مجاور را یکی می‌کند:</p>
{ex(
    '<table class="d=table w=100% border-collapse=collapse table-layout=fixed bg=#fff br=8px overflow=hidden">\n'
    '  <thead class="bg=slate-2">\n'
    '    <tr><th class="p=8px t-align=right">نام</th><th class="p=8px t-align=right">تعداد</th></tr>\n'
    '  </thead>\n'
    '  <tbody>\n'
    '    <tr><td class="p=8px border=1px|solid|slate-4">سیب</td><td class="p=8px border=1px|solid|slate-4">۳</td></tr>\n'
    '    <tr><td class="p=8px border=1px|solid|slate-4">موز</td><td class="p=8px border=1px|solid|slate-4">۵</td></tr>\n'
    '  </tbody>\n'
    '</table>',
    '<table class="d=table w=100% border-collapse=collapse table-layout=fixed bg=#fff br=8px overflow=hidden">'
    '<thead class="bg=slate-2"><tr><th class="p=8px t-align=right">نام</th><th class="p=8px t-align=right">تعداد</th></tr></thead>'
    '<tbody>'
    '<tr><td class="p=8px border=1px|solid|slate-4">سیب</td><td class="p=8px border=1px|solid|slate-4">۳</td></tr>'
    '<tr><td class="p=8px border=1px|solid|slate-4">موز</td><td class="p=8px border=1px|solid|slate-4">۵</td></tr>'
    '</tbody></table>',
)}

{h2("spacing", "فاصله‌ی خانه‌ها (border-spacing)")}
<p>وقتی <code>border-collapse=separate</code> باشد، <code>border-spacing</code>
فاصله‌ی افقی و عمودی خانه‌ها را تعیین می‌کند:</p>
{ex(
    '<table class="d=table border-collapse=separate border-spacing=0|8px">\n'
    '  <tr><td class="bg=sky-3 p=8px br=4px">A</td><td class="bg=sky-3 p=8px br=4px">B</td></tr>\n'
    '  <tr><td class="bg=sky-5 p=8px br=4px">C</td><td class="bg=sky-5 p=8px br=4px">D</td></tr>\n'
    '</table>',
    '<table class="d=table border-collapse=separate border-spacing=0|8px">'
    '<tr><td class="bg=sky-3 p=8px br=4px">A</td><td class="bg=sky-3 p=8px br=4px">B</td></tr>'
    '<tr><td class="bg=sky-5 p=8px br=4px">C</td><td class="bg=sky-5 p=8px br=4px">D</td></tr>'
    '</table>',
)}

{h2("caption", "عنوان و خانه‌های خالی")}
<p><code>caption-side</code> جای عنوان جدول را تعیین می‌کند و
<code>empty-cells=hide</code> خانه‌های خالی را پنهان می‌کند:</p>
{ex(
    '<table class="d=table border-collapse=collapse caption-side=bottom">\n'
    '  <caption class="p=6px t-color=slate-10">عنوان پایین جدول</caption>\n'
    '  <tr><td class="border=1px|solid|slate-4 p=8px">A</td><td class="border=1px|solid|slate-4 p=8px"></td></tr>\n'
    '</table>',
    '<table class="d=table border-collapse=collapse caption-side=bottom">'
    '<caption class="p=6px t-color=slate-10">عنوان پایین جدول</caption>'
    '<tr><td class="border=1px|solid|slate-4 p=8px">A</td><td class="border=1px|solid|slate-4 p=8px"></td></tr>'
    '</table>',
)}
{callout("tip", "برای جدول‌های داده‌ی زیاد، <code>table-layout=fixed</code> + <code>border-collapse=collapse</code> معمولاً مرتب‌ترین نتیجه را می‌دهد.")}
"""
    return {
        "slug": "tables",
        "title": "جدول‌ها",
        "heading": "جدول‌ها",
        "lead": "چیدمان، حاشیه، فاصله، عنوان و خانه‌های خالی جدول.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: variants
# --------------------------------------------------------------------------
def page_variants():
    body = f"""
{h2("what", "واریانت چیست؟")}
<p>واریانت یک شرط به کلاس اضافه می‌کند: «این ویژگی فقط در حالت hover» یا
«فقط وقتی صفحه از این عرض بزرگ‌تر است». واریانت را قبل از ویژگی و با
<strong>دونقطه</strong> می‌نویسید:</p>
{ex(
    "[variant:]utility=value",
    "<p style='margin:0;color:#495057'>مثلاً <code>hover:bg=red-5</code> یا <code>sm:t-size=40px</code>.</p>",
    lang="SYNTAX",
    plain=True,
)}
{h2("pseudo", "واریانت‌های حالت")}
{table(
    ["واریانت", "چه وقت فعال می‌شود"],
    [
        [c("hover:"), "وقتی نشانگر روی عنصر است"],
        [c("focus:"), "وقتی عنصر فوکوس دارد"],
        [c("active:"), "وقتی در حال کلیک/فشردن است"],
        [c("visited:"), "لینک بازدیدشده"],
        [c("disabled:"), "عنصر غیرفعال"],
        [c("checked:"), "چک‌باکس/رادیو انتخاب‌شده"],
        [c("focus-visible:"), "فوکوس با کیبورد"],
        [c("focus-within:"), "وقتی فرزندی فوکوس دارد"],
        [c("first:"), "اولین فرزند"],
        [c("last:"), "آخرین فرزند"],
    ],
)}
{ex(
    '<button class="bg=blue-6 t=#fff border=none px=18px py=10px br=8px hover:bg=blue-9">روی من برو</button>',
    '<button class="bg=blue-6 t=#fff border=none px=18px py=10px br=8px hover:bg=blue-9">روی من برو</button>',
)}
{h2("breakpoints", "بریک‌پوینت‌ها")}
<p>بریک‌پوینت‌ها همان نام و عرض توکن‌های <code>container=</code> هستند:
<code>sm</code>، <code>md</code>، <code>lg</code>، <code>ws</code>، <code>ul</code> و
<code>uw</code>. هر بریک‌پوینت یک «باند» دارد؛ یعنی بازه‌ای از عرض صفحه که از
شروع آن بریک‌پوینت تا یک پیکسل قبل از بریک‌پوینت بعدی ادامه دارد:</p>
{table(
    ["نام", "شروع", "باند دقیق"],
    [
        [c("sm"), "640px", "640px – 767.98px"],
        [c("md"), "768px", "768px – 1023.98px"],
        [c("lg"), "1024px", "1024px – 1279.98px"],
        [c("ws"), "1280px", "1280px – 1535.98px"],
        [c("ul"), "1536px", "1536px – 1919.98px"],
        [c("uw"), "1920px", "1920px و بالاتر"],
    ],
)}
<p>برای هدف‌گیری هر بریک‌پوینت سه شکل داریم:</p>
{table(
    ["شکل", "معنی", "media query تولیدشده"],
    [
        [c("sm:"), "از <code>sm</code> به بالا", c("@media (min-width:640px)")],
        [c("max-sm:"), "تا <code>sm</code> و پایین‌تر", c("@media (max-width:640px)")],
        [c("at-sm:"), "فقط باند <code>sm</code>", c("@media (min-width:640px) and (max-width:767.98px)")],
    ],
)}
<p><code>at-&lt;name&gt;</code> بریک‌پوینت بعدی را به‌عنوان سقف خودش برمی‌دارد.
برای آخرین بریک‌پوینت یعنی <code>at-uw</code> سقفی وجود ندارد و به
<code>@media (min-width:1920px)</code> تبدیل می‌شود. تنها نام‌های مجاز
بریک‌پوینت همان شش نام <code>sm</code>، <code>md</code>، <code>lg</code>،
<code>ws</code>، <code>ul</code> و <code>uw</code> هستند.</p>
{callout("info", "سقف باندها <code>0.02px</code> کمتر از بریک‌پوینت بعدی است (<code>767.98px</code> به‌جای <code>768px</code>) تا پیکسل‌های اعشاری دستگاه هرگز دو باند مجاور را هم‌زمان فعال نکنند. این کار با <code>min-width</code>/<code>max-width</code> کلاسیک انجام می‌شود، نه سینتکس بازه‌ای CSS، تا در مرورگرهای قدیمی‌تر هم کار کند.")}
<p>باندهای <code>at-*</code> از هم جدا هستند؛ یعنی <code>at-sm</code>،
<code>at-md</code> و <code>at-lg</code> هیچ‌وقت روی هم نمی‌افتند. این مثال
دقیقاً یک متن را در هر باند نشان می‌دهد:</p>
{ex(
    'x.p("sm", Class="d=none at-sm:d=block")   # فقط 640–767.98\n'
    'x.p("md", Class="d=none at-md:d=block")   # فقط 768–1023.98\n'
    'x.p("lg", Class="d=none at-lg:d=block")   # فقط 1024–1279.98',
    '<p class="d=none at-sm:d=block m=0">sm</p>'
    '<p class="d=none at-md:d=block m=0">md</p>'
    '<p class="d=none at-lg:d=block m=0">lg</p>',
    lang="PYTHON",
)}
<p>با <code>max-</code> می‌توانید برعکس عمل کنید؛ یعنی از آن عرض به <em>پایین</em> فعال شود:</p>
{ex(
    '<div class="bg=blue-2 max-md:bg=red-3 p=12px br=6px">از عرض ۷۶۸px به بالا آبی، پایین‌تر قرمز</div>',
    '<div class="bg=blue-2 max-md:bg=red-3 p=12px br=6px">از عرض ۷۶۸px به بالا آبی، پایین‌تر قرمز</div>',
)}
{ex(
    '<p class="t-size=16px sm:t-size=24px md:t-size=32px lg:t-size=40px m=0">اندازه‌ی من با عرض صفحه تغییر می‌کند</p>',
    '<p class="t-size=16px sm:t-size=24px md:t-size=32px lg:t-size=40px m=0">اندازه‌ی من با عرض صفحه تغییر می‌کند</p>',
)}
{callout("info", "پنجره‌ی مرورگر را کوچک و بزرگ کنید تا اثر <code>sm</code>، <code>md</code> و <code>lg</code> را ببینید.")}
{h2("media-order", "ترتیب خروجی media queryها")}
<p>ترتیب قواعد در CSS مهم است؛ چون قاعده‌ی بعدی روی قاعده‌ی قبلی می‌نشیند.
QuickDesign ترتیب خروجی را قطعی و مستقل از ترتیب نوشتن کلاس‌ها می‌کند:</p>
<ol>
  <li>قواعد پایه‌ی کامپوننت‌ها قبل از utilityها می‌آیند تا utility همیشه روی
  پیش‌فرض کامپوننت را بازنویسی کند.</li>
  <li>در هر لایه، قواعد بدون media قبل از قواعد داخل media می‌آیند.</li>
  <li>قواعد داخل media این‌طور مرتب می‌شوند:
    <ul>
      <li><code>min-width</code> صعودی: <code>sm</code> ← <code>md</code> ←
      <code>lg</code> ← <code>ws</code> ← <code>ul</code> ← <code>uw</code>؛
      پس <code>md:</code> در عرض ۷۶۸px به بالا روی <code>sm:</code> می‌نشیند.</li>
      <li><code>max-width</code> نزولی: <code>max-uw</code> ← ... ←
      <code>max-md</code> ← <code>max-sm</code>؛ پس در عرض‌های کوچک،
      <code>max-sm:</code> روی <code>max-md:</code> می‌نشیند.</li>
      <li>باندهای <code>at-*</code> صعودی: <code>at-sm</code> ← <code>at-md</code>
      ← ... ← <code>at-ul</code>. (<code>at-uw</code> سقف ندارد و مثل یک
      <code>min-width</code> ساده منتشر می‌شود.)</li>
      <li>سایر mediaها مثل <code>print</code> و <code>motion-reduce</code> در
      انتها و به ترتیب منبع می‌آیند.</li>
    </ul>
  </li>
</ol>
<p>نتیجه این است که این دو خط خروجی یکسان و درست می‌دهند، هرچند ترتیب
نوشتن‌شان فرق دارد:</p>
{ex(
    'Class="sm:d=block d=none"   # .d=none اول، media دوم ← درست\n'
    'Class="d=none sm:d=block"   # همان ترتیب خروجی',
    '<div class="d=none sm:d=block bg=slate-2 p=10px br=6px">از sm به بالا دیده می‌شوم</div>',
    lang="PYTHON",
)}
{callout("info", "چون <code>at-*</code> بعد از <code>sm:</code> و <code>max-*:</code> می‌آید، اگر یک باند <code>at-*</code> با آن‌ها روی یک ویژگی هم‌پوشانی داشته باشد، باند <code>at-*</code> برنده می‌شود.")}
{h2("response-scale", "مقیاس واکنش‌گرا (response-scale)")}
<p>اگر بخواهید همه‌ی اندازه‌ها با عرض صفحه کوچک و بزرگ شوند، لازم نیست برای
هر ویژگی در هر بریک‌پوینت کلاس جدا بنویسید. کافی است یک بار روی والد بگذارید:</p>
{ex(
    'x.nav(Class="response-scale=0.6|md:0.7|lg:0.8|ws:0.9|ul:1 p=1rem gap=1rem")',
    '<div class="response-scale=max-sm:0.7|max-md:0.85|max-lg:1 p=1rem gap=1rem bg=slate-2 br=8px">'
    '<span class="t-size=1rem">متن و فاصله‌ها با عرض صفحه مقیاس می‌شوند</span>'
    '</div>',
    lang="PYTHON",
)}
<p>این کلاس یک متغیر ارث‌بری‌شونده به نام <code>--qd-scale</code> می‌سازد.
مقدار پایه می‌تواند بدون واریانت باشد (<code>0.6</code>) و بقیه با
بریک‌پوینت‌ها عوض شوند. واریانت‌های <code>min-width</code> (مثل
<code>sm:</code>)، <code>max-width</code> (مثل <code>max-sm:</code>) و
باندهای دقیق (مثل <code>at-sm:</code>) پشتیبانی می‌شوند و ترتیبشان طوری
است که باریک‌ترین بریک‌پوینتِ مطابق برنده شود. باندهای <code>at-*</code>
جدا از هم‌اند؛ اگر می‌خواهید زیر <code>sm</code> هم مقیاس داشته باشید،
یک مقدار پایه‌ی بدون واریانت اضافه کنید:
<code>0.6|at-sm:0.6|at-md:0.7|at-lg:0.8|at-ws:0.9|at-ul:1</code>.
فقط طول‌های دارای واحد
<code>px</code>، <code>pt</code>، <code>pc</code>، <code>rem</code>،
<code>cm</code>، <code>mm</code> و <code>in</code> مقیاس می‌گیرند؛
درصدها، واحدهای viewport، <code>em</code>، <code>fr</code>، اعداد خالی،
کلیدواژه‌ها و رنگ‌ها دست‌نخورده می‌مانند. اگر پروژه هیچ
<code>response-scale</code> نداشته باشد، خروجی CSS اصلاً تغییر نمی‌کند.</p>
<p>برای اینکه یک عنصر خاص (و زیرمجموعه‌اش) مقیاس نشود، از
<code>no-rs=*</code> استفاده کنید:</p>
{ex(
    'x.nav(Class="response-scale=max-sm:0.7|max-md:0.85|max-lg:1 gap=1rem")\n'
    '    x.img(src="/static/icon/user.png", Class="w=60px no-rs=*")',
    '<div class="response-scale=max-sm:0.7|max-md:0.85|max-lg:1 gap=1rem bg=slate-2 p=12px br=8px">'
    '<span class="t-size=1rem">مقیاس‌شده</span>'
    '<span class="no-rs=* t-size=1rem ml=1rem">بدون مقیاس</span>'
    '</div>',
    lang="PYTHON",
)}
<p><code>no-rs</code> مقدار <code>--qd-scale</code> را روی <code>1</code>
می‌گذارد و چون این متغیر ارث‌بری می‌شود، کل زیرشاخه را از مقیاس خارج
می‌کند. مقدار قابل‌قبول <code>*</code>، <code>all</code> یا <code>1</code>
است و می‌توان آن را با واریانت هم به کار برد:
<code>md:no-rs=*</code> (از <code>md</code> به بالا بدون مقیاس) یا
<code>max-md:no-rs=*</code> (زیر <code>md</code> بدون مقیاس).</p>
{callout("info", "توکن‌ها و کامپوننت‌هایی که اندازه‌شان را QuickDesign تعیین می‌کند (مثل <code>btn</code>، <code>input-*</code>، <code>neu</code>، <code>glass</code>، <code>svg-size</code>، <code>circle</code>، سایه‌ها، حاشیه‌ها و <code>hr</code>/<code>vr</code>) هم مقیاس می‌گیرند. متن‌های بدون اندازه‌ی صریح (اندازه‌ی پیش‌فرض مرورگر) مقیاس نمی‌گیرند؛ اگر می‌خواهید مقیاس شوند، <code>t-size=1rem</code> بدهید.")}
{h2("media", "واریانت‌های مدیا و حالت")}
<p>علاوه بر بریک‌پوینت، واریانت‌هایی برای تم تاریک، چاپ، کاهش انیمیشن،
حالت والد/همسایه و دسترس‌پذیری داریم:</p>
{table(
    ["واریانت", "اثر"],
    [
        [c("dark:"), "فقط وقتی <code>data-theme=\"dark\"</code> فعال باشد"],
        [c("light:"), "فقط وقتی <code>data-theme=\"light\"</code> فعال باشد"],
        [c("print:"), "فقط هنگام چاپ صفحه"],
        [c("motion-reduce:"), "وقتی کاربر انیمیشن کمتر می‌خواهد"],
        [c("group-hover:"), "وقتی والدِ <code>.group</code> hover شود"],
        [c("peer-checked:"), "وقتی همسایه‌ی <code>.peer</code> انتخاب شود"],
        [c("rtl:") + " / " + c("ltr:"), "فقط در جهت راست‌به‌چپ / چپ‌به‌راست"],
        [c("aria-<name>:"), "وقتی <code>aria-<name>=\"true\"</code> باشد"],
        [c("data-<name>:"), "وقتی ویژگی <code>data-<name></code> وجود داشته باشد"],
    ],
)}
<p><code>group-hover</code>: روی والد کلاس <code>group</code> بگذارید و روی فرزند
<code>group-hover:</code> بدهید:</p>
{ex(
    '<div class="group bg=slate-2 p=14px br=8px">\n'
    '  <div class="bg=blue-3 group-hover:bg=blue-8 p=10px br=6px t=#fff">روی والد برو</div>\n'
    '</div>',
    '<div class="group bg=slate-2 p=14px br=8px">'
    '<div class="bg=blue-3 group-hover:bg=blue-8 p=10px br=6px t=#fff">روی والد برو</div>'
    '</div>',
)}
<p><code>peer-checked</code>: یک چک‌باکس با کلاس <code>peer</code> و یک همسایه که با
انتخاب آن تغییر می‌کند:</p>
{ex(
    '<input type="checkbox" class="peer">\n'
    '<div class="bg=slate-2 peer-checked:bg=green-5 p=10px br=6px mt=8px">با تیک زدن سبز می‌شوم</div>',
    '<input type="checkbox" class="peer">'
    '<div class="bg=slate-2 peer-checked:bg=green-5 p=10px br=6px mt=8px">با تیک زدن سبز می‌شوم</div>',
)}
<p><code>aria-*</code> و <code>data-*</code> بر اساس ویژگی‌های HTML فعال می‌شوند:</p>
{ex(
    '<div aria-expanded="true" class="aria-expanded:bg=red-5 bg=slate-2 p=10px br=6px">aria-expanded=true</div>\n'
    '<div data-active class="data-active:bg=blue-5 bg=slate-2 p=10px br=6px mt=8px">data-active</div>',
    '<div aria-expanded="true" class="aria-expanded:bg=red-5 bg=slate-2 p=10px br=6px">aria-expanded=true</div>'
    '<div data-active class="data-active:bg=blue-5 bg=slate-2 p=10px br=6px mt=8px">data-active</div>',
)}
{callout("info", "<code>dark:</code> و <code>light:</code> بر اساس <code>data-theme</code> روی <code>&lt;html&gt;</code> فعال می‌شوند. برای سوییچ دستی، صفحه‌ی <a href='theme.html'>تم روشن/تاریک</a> را ببینید.")}

{h2("pseudo-elements", "شبه‌عناصر (before، after، placeholder)")}
<p>این واریانت‌ها به‌جای حالت، یک شبه‌عنصر می‌سازند. <code>before</code> و
<code>after</code> خودکار <code>content:\"\"</code> می‌گیرند:</p>
{table(
    ["واریانت", "نتیجه"],
    [
        [c("before:"), "قبل از محتوای عنصر (::before)"],
        [c("after:"), "بعد از محتوای عنصر (::after)"],
        [c("placeholder:"), "متن راهنمای ورودی (::placeholder)"],
    ],
)}
{ex(
    '<div class="bg=slate-2 p=10px br=6px">\n'
    '  <span class="before:d=inline-block before:w=10px before:h=10px before:bg=red-8 before:br=999px before:mr=8px">نقطه‌ی قرمز قبل از متن</span>\n'
    '</div>',
    '<div class="bg=slate-2 p=10px br=6px">'
    '<span class="before:d=inline-block before:w=10px before:h=10px before:bg=red-8 before:br=999px before:mr=8px">نقطه‌ی قرمز قبل از متن</span>'
    '</div>',
)}
{ex(
    '<input type="text" class="input-text=blue-8 placeholder:t-color=slate-8" placeholder="placeholder خاکستری">',
    '<input type="text" class="input-text=blue-8 placeholder:t-color=slate-8" placeholder="placeholder خاکستری">',
)}
{h2("stack", "ترکیب واریانت‌ها")}
<p>واریانت‌ها را می‌شود روی هم گذاشت. ترتیب منطقی: بریک‌پوینت، بعد حالت:</p>
{ex(
    '<div class="bg=slate-2 p=16px br=8px sm:bg=sky-2 lg:bg=sky-4 hover:bg=sky-6">\n'
    '  رنگ با اندازه‌ی صفحه و hover عوض می‌شود\n'
    '</div>',
    '<div class="bg=slate-2 p=16px br=8px sm:bg=sky-2 lg:bg=sky-4 hover:bg=sky-6">'
    "رنگ با اندازه‌ی صفحه و hover عوض می‌شود"
    "</div>",
)}
{ex(
    '<a href="#" class="t=blue-8 hover:t=blue-11 focus:t=red-9">لینک با حالت‌های مختلف</a>',
    '<a href="#" class="t=blue-8 hover:t=blue-11 focus:t=red-9">لینک با حالت‌های مختلف</a>',
)}
{h2("responsive", "مثال واکنش‌گرا")}
<p>در موبایل هر ستون تمام‌عرض است و از <code>md</code> به بالا هر کدام نصف عرض می‌شوند:</p>
{ex(
    '<div class="flex=row">\n'
    '  <div class="col=12 md:col=6 bg=green-3 p=12px br=6px mb=12px md:mb=0">ستون ۱</div>\n'
    '  <div class="col=12 md:col=6 bg=green-5 p=12px br=6px">ستون ۲</div>\n'
    '</div>',
    '<div class="flex=row">'
    '<div class="col=12 md:col=6 bg=green-3 p=12px br=6px mb=12px md:mb=0">ستون ۱</div>'
    '<div class="col=12 md:col=6 bg=green-5 p=12px br=6px">ستون ۲</div>'
    "</div>",
)}
"""
    return {
        "slug": "variants",
        "title": "واریانت‌ها",
        "heading": "واریانت‌ها",
        "lead": "حالت‌های hover و focus، به‌علاوه‌ی واکنش‌گرایی با بریک‌پوینت.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: theme
# --------------------------------------------------------------------------
def page_theme():
    def card(theme_class, label):
        return (
            f'<div class="{theme_class} w=calc(50%_-_8px) bg=bg t-color=fg '
            'border=1px|solid|line br=12px p=16px">'
            f'<p class="t-color=muted m=0 mb=10px t-size=13px t-weight=600">{label}</p>'
            '<div class="bg=surface border=1px|solid|line br=10px p=14px">'
            '<p class="t-color=fg m=0 t-weight=700 t-size=15px">کارت نمونه</p>'
            '<p class="t-color=muted m=0 mt=6px t-size=13px">متن کم‌رنگ روی سطح</p>'
            "</div>"
            '<button class="bg=primary t-color=primary-fg border=0 br=8px '
            'p=8px|14px mt=12px t-size=14px">دکمه</button>'
            "</div>"
        )

    demo = (
        '<div class="flex=row gap=16px w=100%">'
        + card("qd-theme-light", "تم روشن")
        + card("qd-theme-dark", "تم تاریک")
        + "</div>"
    )

    body = f"""
{h2("idea", "ایده‌ی اصلی در یک جمله")}
<p>تم روشن/تاریک یعنی یک صفحه با دو ظاهر. نکته‌ی کلیدی این است که ما رنگ را
<strong>مستقیم نمی‌نویسیم</strong>؛ به‌جایش <strong>نقش</strong> آن رنگ را
می‌نویسیم. مثل این است که روی جعبه بنویسیم «رنگ پس‌زمینه‌ی کارت» و داخل جعبه
دو رنگ بگذاریم: یکی برای روز، یکی برای شب.</p>

{h2("problem", "چرا رنگ مستقیم مشکل است؟")}
<p>اگر بنویسی <code>bg=#ffffff</code>، این سفید در تم تاریک هم سفید می‌ماند و
چشم را اذیت می‌کند. برای اینکه درست شود باید برای هر رنگ دو نسخه داشته باشی و
همه‌ی کلاس‌ها را دوباره بنویسی. این کار هم زیاد است هم خطاپذیر.</p>

{h2("token", "راه‌حل: توکن (برچسب رنگ)")}
<p>یک <strong>توکن</strong> فقط یک اسم است که دو مقدار دارد: یکی برای تم روشن،
یکی برای تم تاریک. تو فقط اسم را می‌نویسی و QuickDesign خودش می‌داند الان کدام
مقدار را بگذارد:</p>
{table(
    ["توکن", "معنی", "روشن", "تاریک"],
    [
        [c("bg"), "پس‌زمینه‌ی صفحه", "slate-1", "slate-20"],
        [c("fg"), "رنگ متن اصلی", "slate-20", "slate-1"],
        [c("surface"), "پس‌زمینه‌ی کارت/پنل", "slate-2", "slate-18"],
        [c("surface-2"), "لایه‌ی دوم کارت", "slate-3", "slate-16"],
        [c("muted"), "متن کم‌رنگ", "slate-10", "slate-11"],
        [c("line"), "حاشیه و جداکننده", "slate-6", "slate-14"],
        [c("primary"), "رنگ تأکیدی", "blue-8", "blue-10"],
        [c("primary-fg"), "متن روی تأکیدی", "slate-1", "slate-1"],
    ],
)}
<p>توکن‌ها را بدون <code>@</code> بنویسید: <code>bg=surface</code>. پشت صحنه
هر توکن به یک متغیر CSS مثل <code>var(--qd-surface)</code> تبدیل می‌شود؛ لازم
نیست خودت با آن متغیرها کار کنی.</p>

{h2("example", "همان کلاس، دو نتیجه")}
<p>دو کارت زیر <strong>کلاس کاملاً یکسان</strong> دارند. فقط ظرفی که داخلش
هستند تم متفاوتی دارد. ببین چطور رنگ‌ها خودشان عوض می‌شوند:</p>
{ex(
    "x.div(Class='bg=surface t-color=fg border=1px|solid|line br=10px p=14px')\n"
    "x.button(Class='bg=primary t-color=primary-fg')",
    demo,
    lang="PYTHON",
    plain=True,
)}
{callout("info", "در پروژه‌ی واقعی این دو کارت هم‌زمان نیستند؛ کل صفحه یک‌بار روشن و یک‌بار تاریک می‌شود. اینجا کنار هم گذاشتیم تا تفاوت را راحت ببینی.")}

{h2("elements", "کدام المنت‌ها مقدار متفاوت می‌گیرند؟")}
<p>هر المنت با نقش خودش رنگ می‌گیرد؛ همان کلاس، دو مقدار:</p>
{table(
    ["المنت", "کلاس", "در تم روشن", "در تم تاریک"],
    [
        ["بدنه‌ی صفحه", c("bg=bg"), "slate-1 (روشن)", "slate-20 (تیره)"],
        ["متن اصلی", c("t-color=fg"), "slate-20 (تیره)", "slate-1 (روشن)"],
        ["کارت / پنل", c("bg=surface"), "slate-2", "slate-18"],
        ["لایه‌ی دوم کارت", c("bg=surface-2"), "slate-3", "slate-16"],
        ["متن کم‌رنگ", c("t-color=muted"), "slate-10", "slate-11"],
        ["حاشیه", c("border=1px|solid|line"), "slate-6", "slate-14"],
        ["دکمه‌ی تأکیدی", c("bg=primary t-color=primary-fg"), "blue-8 / slate-1", "blue-10 / slate-1"],
    ],
)}

{h2("switch", "چطور تم را عوض کنیم؟")}
<p>تم فقط به یک ویژگی روی تگ <code>&lt;html&gt;</code> نگاه می‌کند:
<code>data-theme</code>. اگر این ویژگی نباشد، تم <strong>روشن</strong> است.
اگر <code>data-theme="dark"</code> باشد، تم <strong>تاریک</strong> می‌شود.
برای دکمه‌ی سوییچ لازم نیست جاوااسکریپت بنویسی؛ با QuickEvent فقط همین ویژگی
را عوض می‌کنی:</p>
{ex(
    "x.button('تاریک', click=['setAttr', 'html', 'data-theme', 'dark'])\n"
    "x.button('روشن', click=['setAttr', 'html', 'data-theme', 'light'])\n"
    "x.button('حذف تم', click=['removeAttr', 'html', 'data-theme'])",
    "<p style='margin:0;color:#495057'><code>setAttr</code> ویژگی را می‌گذارد و <code>removeAttr</code> آن را برمی‌دارد؛ بعد از حذف، دوباره روشن می‌شود.</p>",
    lang="PYTHON",
    plain=True,
)}
<p>یعنی دکمه فقط می‌گوید «روی <code>html</code> بنویس <code>data-theme=dark</code>».
تمام توکن‌ها خودشان به مقدار تاریک سوییچ می‌کنند.</p>

{h2("default", "پیش‌فرض روشن است، نه تم سیستم")}
<p>QuickDesign عمداً تنظیم تم سیستم‌عامل را نادیده می‌گیرد. یعنی حتی اگر گوشی
کاربر در حالت تاریک باشد، صفحه روشن شروع می‌شود تا خودت کنترل کامل داشته باشی
و ظاهر پیش‌فرض همه‌جا یکسان باشد.</p>

{h2("override", "تغییر تم تاریک با __QEdark__")}
<p>اگر رنگ پیش‌فرض تاریک را دوست نداشتی، در هر فایل پروژه بازنویسی کن؛ کلیدها
با یا بدون پیشوند <code>--qd-</code> پذیرفته می‌شوند و مقدار می‌تواند کلید پالت
یا رنگ خام باشد:</p>
{ex(
    "__QEdark__ = {\n"
    "    'surface': 'slate-18',\n"
    "    'primary': 'violet-10',\n"
    "}",
    "<p style='margin:0;color:#495057'>همین دیکشنری را می‌شود به سازنده هم داد: <code>Quickdesign(__file__, dark={...})</code>.</p>",
    lang="PYTHON",
    plain=True,
)}

{h2("variant", "استثنا برای یک المنت با dark: و light:")}
<p>گاهی فقط یک المنت باید در تم تاریک فرق کند. با پیشوند <code>dark:</code> یا
<code>light:</code> همان کلاس را فقط در آن تم اعمال کن:</p>
{ex(
    "x.div(Class='bg=blue-3 dark:bg=teal-16 t-color=fg p=16px br=8px')",
    "<p style='margin:0;color:#495057'>در تم روشن آبی است؛ در تم تاریک سبزآبی می‌شود. <code>light:</code> هم برعکسش کار می‌کند.</p>",
    lang="PYTHON",
    plain=True,
)}
{callout("tip", "خلاصه: به‌جای رنگ ثابت، نقش بنویس (<code>surface</code>، <code>fg</code>، <code>line</code>، ...)، تم را با <code>data-theme</code> عوض کن، و برای استثناها از <code>dark:</code> و <code>light:</code> استفاده کن. جزئیات واریانت‌ها در صفحه‌ی <a href='variants.html'>واریانت‌ها</a>.")}
"""
    return {
        "slug": "theme",
        "title": "تم روشن/تاریک",
        "heading": "تم روشن/تاریک",
        "lead": "به زبان ساده: چطور با نوشتن نقش رنگ به‌جای رنگ، یک صفحه را روشن و تاریک می‌کنیم.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: syntax reference
# --------------------------------------------------------------------------
def page_reference():
    body = f"""
<p>این صفحه فقط مرجع سریع سینتکس است: هر ردیف یک شکل نوشتن و یک جمله توضیح.
برای مثال و توضیح کامل، صفحه‌ی همان دسته را باز کنید.</p>

{h2("base", "ساختار پایه")}
{table(
    ["سینتکس", "توضیح"],
    [
        [c("utility=value"), "یک ویژگی و مقدارش را تنظیم می‌کند."],
        [c("[variant:]utility=value"), "همان ویژگی را فقط در یک حالت یا بریک‌پوینت فعال می‌کند."],
        [c("a=1 b=2"), "چند کلاس با فاصله، هر کدام مستقل."],
        [c("a=1|2|3"), "بخش‌های یک مقدار را با خط عمودی جدا می‌کند."],
        [c("-m=8px") + " / " + c("m=-8px"), "مقدار منفی برای ویژگی‌های قابل منفی."],
        [c("bg=!red-5") + " / " + c("bg!=red-5"), "مقدار را <code>!important</code> می‌کند."],
        [c("w=calc(100%_-_2rem)"), "داخل توابع ریاضی، زیرخط به فاصله تبدیل می‌شود."],
    ],
)}

{h2("theme", "رنگ و تم")}
<p>توکن‌های تم نام‌های معنایی هستند، نه رنگ پالت: <code>bg</code> پس‌زمینه‌ی صفحه،
<code>fg</code> رنگ متن اصلی، <code>surface</code> پس‌زمینه‌ی کارت/پنل،
<code>line</code> رنگ حاشیه و <code>primary</code> رنگ تأکیدی است.</p>
{table(
    ["سینتکس", "توضیح"],
    [
        [c("bg=red-5"), "رنگ پس‌زمینه از پالت یا رنگ خام."],
        [c("t-color=navy"), "رنگ متن."],
        [c("fill=teal-6"), "رنگ پرکردن SVG."],
        [c("stroke=slate-12"), "رنگ خط SVG."],
        [c("svg-url= / svg-color="), "آیکون SVG به‌صورت mask با رنگ ارث‌بری‌شونده."],
        [c("svg-size=30px"), "اندازه‌ی آیکون SVG."],
        [c("caret=blue-8"), "رنگ مکان‌نما."],
        [c("accent=green-8"), "رنگ کنترل‌های بومی مثل چک‌باکس."],
        [c("bg=surface"), "توکن تم روشن/تاریک برای پس‌زمینه."],
        [c("t-color=fg"), "توکن تم برای رنگ متن."],
        [c("border=line"), "توکن تم برای رنگ حاشیه."],
    ],
)}

{h2("size", "اندازه و فاصله")}
{table(
    ["سینتکس", "توضیح"],
    [
        [c("w= / h= / mw= / mh= / min-w= / min-h="), "عرض، ارتفاع و حداقل/حداکثر آن‌ها."],
        [c("m= / mt= / mr= / mb= / ml="), "حاشیه‌ی بیرونی کل یا هر طرف."],
        [c("p= / pt= / pr= / pb= / pl="), "فاصله‌ی داخلی کل یا هر طرف."],
        [c("mx= / my= / px= / py="), "فاصله‌ی افقی یا عمودی."],
        [c("gap= / gap-x= / gap-y="), "فاصله‌ی فلکس/گرید در هر دو محور یا یک محور."],
        [c("space-x= / space-y="), "فاصله بین فرزندان در یک محور."],
        [c("br="), "گردی گوشه‌ها."],
        [c("br-tl= / br-tr= / br-br= / br-bl="), "گردی یک گوشه."],
        [c("top= / right= / bottom= / left="), "جای‌گذاری یک لبه."],
    ],
)}

{h2("border", "حاشیه، خط دور و سایه")}
{table(
    ["سینتکس", "توضیح"],
    [
        [c("border=1px|solid|slate-6"), "حاشیه‌ی کامل با ضخامت، نوع و رنگ."],
        [c("border-t= / border-r= / border-b= / border-l="), "حاشیه فقط روی یک لبه."],
        [c("border-x= / border-y="), "حاشیه روی دو لبه‌ی یک محور."],
        [c("border-width= / border-style= / border-color="), "تنظیم یک جزء حاشیه به‌صورت مستقل."],
        [c("border-width-t= / border-color-x="), "همان جزء برای یک لبه یا یک محور."],
        [c("outline=2px|dashed|blue-5"), "خط دور بیرونی."],
        [c("outline-width= / outline-style= / outline-color="), "اجزای مستقل خط دور."],
        [c("outline-offset=4px"), "فاصله‌ی خط دور از کادر."],
        [c("sh=0|2px|8px|rgba(0,0,0,.15)"), "سایه‌ی کامل با ترتیب CSS."],
        [c("sh=a;b"), "چند سایه با <code>;</code>؛ هر بخش یک لایه‌ی مستقل (کاما در خروجی)."],
        [c("sh-x= / sh-y= / sh-blur= / sh-spread= / sh-color="), "اجزای مستقل سایه."],
        [c("t-shadow= / t-shadow-x/y/blur/color="), "سایه‌ی متن و همه‌ی اجزای آن."],
        [c("ring=2px|blue-5"), "حلقه‌ی رنگی با box-shadow."],
        [c("ring-width= / ring-color="), "اجزای مستقل حلقه."],
        [c("divide= / divide-x= / divide-y="), "خط بین فرزندان."],
    ],
)}

{h2("type", "تایپوگرافی")}
{table(
    ["سینتکس", "توضیح"],
    [
        [c("t=700") + " / " + c("t=1.2rem") + " / " + c("t=bold"), "میان‌بر وزن، اندازه یا سبک متن."],
        [c("t-size= / t-weight= / t-style="), "اندازه، وزن و سبک فونت."],
        [c("t-font= / t-leading= / t-tracking="), "خانواده، ارتفاع خط و فاصله‌ی حروف."],
        [c("t-align= / t-align-x= / t-align-y="), "تراز افقی و عمودی."],
        [c("t-decoration=underline|dashed|teal-6|2px"), "خط زیر متن با نوع و رنگ."],
        [c("t-decoration-line= / -style= / -color= / -thickness="), "اجزای مستقل تزئین متن."],
        [c("t-underline= / t-underline-position= / -color= / -offset="), "کنترل خط زیر."],
        [c("t-transform= / t-indent= / t-overflow="), "تبدیل حروف، تورفتگی و سرریز."],
        [c("t-wrap= / t-break= / t-hyphens="), "شکست و شکستن خط."],
        [c("t-column=2|16px"), "متن چندستونی."],
        [c("t-column-count= / t-column-width="), "تعداد یا عرض ستون‌های متن."],
        [c("t-truncate= / t-clamp="), "کوتاه‌سازی با سه‌نقطه یا محدودکردن خط."],
        [c("t-select= / cursor= / opacity= / zoom="), "انتخاب متن، شکل نشانگر، شفافیت و بزرگ‌نمایی واقعی."],
        [c("list= / list-type= / list-img= / list-position="), "شورت‌هند لیست و اجزای نوع/تصویر/موقعیت نشانگر."],
    ],
)}

{h2("layout", "چیدمان")}
{table(
    ["سینتکس", "توضیح"],
    [
        [c("container=sm|md|lg|ws|ul|uw|100%"), "ظرف وسط‌چین با عرض حداکثر."],
        [c("response-scale=0.8|md:1"), "مقیاس ارث‌بری‌شونده‌ی اندازه‌ها در بریک‌پوینت‌ها."],
        [c("no-rs=*"), "خارج‌کردن یک عنصر و زیرشاخه‌اش از response-scale."],
        [c("d=flex|grid|block|none"), "نوع نمایش."],
        [c("pos= / z= / overflow= / overflow-x= / overflow-y="), "موقعیت، لایه و سرریز."],
        [c("inset= / inset-x= / inset-y="), "فاصله از لبه‌ها."],
        [c("aspect= / float= / clear= / visible="), "نسبت تصویر، شناوری و نمایش."],
        [c("clip=circle-50%"), "برش شکل با clip-path."],
        [c("object=cover-center") + " / " + c("object-fit=") + " / " + c("object-pos="), "تناسب و موقعیت تصویر."],
        [c("blend= / isolate="), "حالت ترکیب و ایزوله‌کردن."],
        [c("reader=screen-only|visible"), "پنهان‌کردن بصری با حفظ دسترسی صفحه‌خوان."],
    ],
)}

{h2("flex", "فلکس و گرید")}
{table(
    ["سینتکس", "توضیح"],
    [
        [c("flex=row") + " / " + c("flex=col"), "ردیف یا ستون فلکس با تراز start-start."],
        [c("flex=row-x-y") + " / " + c("flex=col-x-y"), "ردیف/ستون با تراز افقی و عمودی دلخواه."],
        [c("col=6"), "عرض ستون از ۱۲ ستون؛ فقط عرض و flex-basis."],
        [c("flex-grow= / flex-shrink= / flex-basis="), "اجزای flex shorthand."],
        [c("flex-dir= / flex-wrap= / flex-flow="), "جهت، شکستن و ترکیب آن‌ها."],
        [c("flex-justify= / flex-items= / flex-self= / flex-content="), "تراز محتوا و آیتم‌ها."],
        [c("flex-gap= / flex-gap-x= / flex-gap-y="), "فاصله‌ی آیتم‌های فلکس."],
        [c("grid=3") + " / " + c("grid=2x3") + " / " + c("grid=auto-200px"), "پیش‌تنظیم گرید."],
        [c("grid-cols= / grid-rows= / grid-auto-cols= / grid-auto-rows="), "قالب ستون و ردیف."],
        [c("grid-flow= / grid-gap= / grid-gap-x= / grid-gap-y="), "جریان و فاصله‌ی گرید."],
        [c("grid-justify= / grid-content= / grid-items= / grid-self="), "تراز در گرید."],
        [c("grid-col= / grid-row= / grid-area="), "جای‌گذاری آیتم در گرید."],
    ],
)}

{h2("visual", "تصویر، گرادیانت و فیلتر")}
{table(
    ["سینتکس", "توضیح"],
    [
        [c("bg-gradient=linear|135deg|teal-4|blue-8"), "گرادیانت پس‌زمینه."],
        [c("bg-gradient=a;b"), "چند گرادیانت با <code>;</code>؛ لایه‌ها روی هم می‌نشینند."],
        [c("t-gradient=linear|teal-4|blue-8"), "گرادیانت روی متن."],
        [c("border-gradient=2px|linear|teal-4|blue-8"), "گرادیانت روی حاشیه."],
        [c("bg-img= / bg-img-url= / bg-img-size= / bg-img-pos="), "شورت‌هند تصویر پس‌زمینه و اجزای آدرس/اندازه/موقعیت."],
        [c("bg-img=a;b"), "چند تصویر پس‌زمینه با <code>;</code>؛ لایه‌ها روی هم می‌نشینند."],
        [c("bg-img-repeat= / bg-img-attach= / bg-img-clip= / bg-origin="), "تکرار، اتصال، برش و مبدأ تصویر."],
        [c("filter=blur-4px") + " / " + c("backdrop-filter="), "فیلتر عنصر یا پس‌زمینه‌ی آن."],
        [c("rotate= / scale= / translate= / skew="), "تبدیل‌های دو‌بعدی."],
        [c("rotate-x= / rotate-y= / rotate-z= / origin= / perspective="), "تبدیل سه‌بعدی و مبدأ."],
    ],
)}

{h2("component", "کامپوننت‌ها")}
{table(
    ["سینتکس", "توضیح"],
    [
        [c("btn=blue-8") + " / " + c("btn-size=1.2rem"), "دکمه‌ی آماده و اندازه‌ی نسبی آن."],
        [c("btn-glass= / btn-glass-1..10="), "دکمه‌ی شیشه‌ای با سطوح بلور."],
        [c("btn-neu=1..10 / btn-neu-inset=1..10"), "دکمه‌ی نئومورفیک برجسته یا فرورفته."],
        [c("input-text= / input-area= / input-select="), "ورودی‌های متنی و انتخابی."],
        [c("input-<kind>-size=1.2rem"), "اندازه‌ی نسبی همه‌ی کنترل‌های فرم."],
        [c("input-<kind>-glass= / input-<kind>-glass-1..10="), "واریانت شیشه‌ای کنترل‌ها."],
        [c("input-<kind>-neu= / input-<kind>-neu-inset="), "واریانت نئومورفیک کنترل‌ها."],
        [c("input-check= / input-radio= / input-switch= / input-range="), "کنترل‌های انتخاب و بازه."],
        [c("input-file= / input-color="), "ورودی فایل و رنگ."],
        [c("table= / table-strip= / table-hover= / table-border= / table-size="), "ظاهر جدول."],
        [c("inherit= / no-inherit="), "ارث‌بری یا بازنشانی ویژگی از والد."],
    ],
)}

{h2("variant", "واریانت‌ها")}
{table(
    ["سینتکس", "توضیح"],
    [
        [c("hover: / focus: / active: / visited:"), "حالت‌های تعامل."],
        [c("disabled: / checked: / focus-visible: / focus-within:"), "حالت‌های فرم و فوکوس."],
        [c("first: / last:"), "اولین یا آخرین فرزند."],
        [c("sm: md: lg: ws: ul: uw:"), "بریک‌پوینت از آن عرض به بالا."],
        [c("max-sm: … max-uw:"), "بریک‌پوینت از آن عرض به پایین."],
        [c("at-sm: … at-uw:"), "فقط باند دقیق همان بریک‌پوینت."],
        [c("dark: / light:"), "فقط زیر <code>data-theme=\"dark\"</code> یا <code>\"light\"</code> روی <code>&lt;html&gt;</code>."],
        [c("print: / motion-reduce:"), "چاپ یا کاهش انیمیشن."],
        [c("group-hover: / peer-checked:"), "حالت والد یا همسایه."],
        [c("rtl: / ltr:"), "جهت راست‌به‌چپ یا چپ‌به‌راست."],
        [c("aria-<name>: / data-<name>:"), "بر اساس ویژگی ARIA یا data."],
        [c("before: / after: / placeholder:"), "شبه‌عنصر."],
    ],
)}

{h2("config", "متغیرها و ماکروها")}
{table(
    ["سینتکس", "توضیح"],
    [
        [c("@name"), "متغیر متنی که در زمان ساخت جایگزین می‌شود."],
        [c("@@name"), "ماکرو؛ چند کلاس که یک کلاس CSS می‌سازد."],
        [c("__QDvar__ = {...}"), "تعریف متغیرها در هر فایل پروژه."],
        [c("__QDmacro__ = {...}"), "تعریف ماکروها در هر فایل پروژه."],
        [c("__QEdark__ = {...}"), "بازنویسی مقادیر تم تاریک."],
    ],
)}
"""
    return {
        "slug": "reference",
        "title": "مرجع سینتکس",
        "heading": "مرجع سینتکس",
        "lead": "جدول سریع همه‌ی شکل‌های نوشتن، بدون مثال.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Page: examples
# --------------------------------------------------------------------------
def page_examples():
    card_demo = (
        '<div class="bg=#fff border=1px border=slate-6 br=12px '
        'sh=0|2px|8px|rgba(0,0,0,0.15) p=18px" style="max-width:320px">'
        '<h3 class="t=navy t-size=18px m=0 mb=8px">کارت نمونه</h3>'
        '<p class="t=slate-14 t-size=14px t-leading=1.6 m=0 mb=14px">'
        "این یک کارت ساده با حاشیه، گوشه‌ی گرد و سایه‌ی نرم است.</p>"
        '<button class="bg=blue-6 t=#fff border=none br=8px px=18px py=10px hover:bg=blue-8">'
        "دکمه</button></div>"
    )
    card_code = (
        '<div class="bg=#fff border=1px border=slate-6 br=12px\n'
        '     sh=0|2px|8px|rgba(0,0,0,0.15) p=18px">\n'
        '  <h3 class="t=navy t-size=18px m=0 mb=8px">کارت نمونه</h3>\n'
        '  <p class="t=slate-14 t-size=14px t-leading=1.6 m=0 mb=14px">...</p>\n'
        '  <button class="bg=blue-6 t=#fff border=none br=8px\n'
        '                 px=18px py=10px hover:bg=blue-8">دکمه</button>\n'
        "</div>"
    )
    nav_demo = (
        '<div class="flex=row-between-center bg=slate-19 p=12px br=8px">'
        '<span class="t=#fff t-size=16px">برند</span>'
        '<div class="d=flex flex-items=center flex-gap=14px">'
        '<a href="#" class="t=slate-4 t-size=14px hover:t=#fff">خانه</a>'
        '<a href="#" class="t=slate-4 t-size=14px hover:t=#fff">مستندات</a>'
        '<a href="#" class="t=slate-4 t-size=14px hover:t=#fff">تماس</a>'
        "</div></div>"
    )
    nav_code = (
        '<div class="flex=row-between-center bg=slate-19 p=12px br=8px">\n'
        '  <span class="t=#fff t-size=16px">برند</span>\n'
        '  <div class="d=flex flex-items=center flex-gap=14px">\n'
        '    <a href="#" class="t=slate-4 t-size=14px hover:t=#fff">خانه</a>\n'
        '    <a href="#" class="t=slate-4 t-size=14px hover:t=#fff">مستندات</a>\n'
        '    <a href="#" class="t=slate-4 t-size=14px hover:t=#fff">تماس</a>\n'
        '  </div>\n'
        "</div>"
    )
    hero_demo = (
        '<div class="bg=navy-18 br=12px p=28px" style="text-align:center">'
        '<h2 class="t=#fff t-size=28px m=0 mb=8px">عنوان اصلی</h2>'
        '<p class="t=slate-4 t-size=15px m=0 mb=16px">یک زیرعنوان کوتاه برای معرفی.</p>'
        '<a href="#" class="d=inline-block bg=blue-6 t=#fff br=8px px=18px py=10px hover:bg=blue-8">'
        "شروع کنید</a></div>"
    )
    hero_code = (
        '<div class="bg=navy-18 br=12px p=28px" style="text-align:center">\n'
        '  <h2 class="t=#fff t-size=28px m=0 mb=8px">عنوان اصلی</h2>\n'
        '  <p class="t=slate-4 t-size=15px m=0 mb=16px">زیرعنوان کوتاه.</p>\n'
        '  <a href="#" class="d=inline-block bg=blue-6 t=#fff br=8px\n'
        '     px=18px py=10px hover:bg=blue-8">شروع کنید</a>\n'
        "</div>"
    )
    body = f"""
<p>در این صفحه چند نمونه‌ی واقعی را کنار هم می‌بینید. هر نمونه از همان کلاس‌هایی
ساخته شده که در صفحه‌های قبل یاد گرفتید.</p>
{h2("card", "کارت")}
{ex(card_code, card_demo)}
{h2("navbar", "نوار بالا")}
{ex(nav_code, nav_demo)}
{h2("hero", "بخش معرفی (Hero)")}
{ex(hero_code, hero_demo)}
{h2("pricing", "ردیف سه‌ستونی")}
{ex(
    '<div class="flex=row">\n'
    '  <div class="col=4 bg=slate-1 border=1px border=slate-5 br=8px p=14px">\n'
    '    <h3 class="t-size=16px m=0 mb=6px">پایه</h3>\n'
    '    <p class="t=slate-12 t-size=13px m=0">مناسب شروع</p>\n'
    '  </div>\n'
    '  <div class="col=4 bg=blue-2 border=1px border=blue-6 br=8px p=14px">\n'
    '    <h3 class="t-size=16px m=0 mb=6px">حرفه‌ای</h3>\n'
    '    <p class="t=slate-12 t-size=13px m=0">پرطرفدار</p>\n'
    '  </div>\n'
    '  <div class="col=4 bg=slate-1 border=1px border=slate-5 br=8px p=14px">\n'
    '    <h3 class="t-size=16px m=0 mb=6px">سازمانی</h3>\n'
    '    <p class="t=slate-12 t-size=13px m=0">برای تیم‌ها</p>\n'
    '  </div>\n'
    '</div>',
    '<div class="flex=row">'
    '<div class="col=4 bg=slate-1 border=1px border=slate-5 br=8px p=14px">'
    '<h3 class="t-size=16px m=0 mb=6px">پایه</h3><p class="t=slate-12 t-size=13px m=0">مناسب شروع</p></div>'
    '<div class="col=4 bg=blue-2 border=1px border=blue-6 br=8px p=14px">'
    '<h3 class="t-size=16px m=0 mb=6px">حرفه‌ای</h3><p class="t=slate-12 t-size=13px m=0">پرطرفدار</p></div>'
    '<div class="col=4 bg=slate-1 border=1px border=slate-5 br=8px p=14px">'
    '<h3 class="t-size=16px m=0 mb=6px">سازمانی</h3><p class="t=slate-12 t-size=13px m=0">برای تیم‌ها</p></div>'
    "</div>",
)}
{h2("form", "فرم ساده")}
{ex(
    '<div class="bg=slate-1 p=18px br=8px" style="max-width:360px">\n'
    '  <label class="d=block t-size=14px mb=6px">ایمیل</label>\n'
    '  <input class="d=block w=100% p=10px br=6px border=1px border=slate-8 mb=12px"\n'
    '         type="email" placeholder="you@example.com">\n'
    '  <button class="bg=green-8 t=#fff border=none br=6px px=16px py=9px\n'
    '                  hover:bg=green-10">ارسال</button>\n'
    '</div>',
    '<div class="bg=slate-1 p=18px br=8px" style="max-width:360px">'
    '<label class="d=block t-size=14px mb=6px">ایمیل</label>'
    '<input class="d=block w=100% p=10px br=6px border=1px border=slate-8 mb=12px" type="email" placeholder="you@example.com">'
    '<button class="bg=green-8 t=#fff border=none br=6px px=16px py=9px hover:bg=green-10">ارسال</button>'
    "</div>",
)}
{callout("tip", "این نمونه‌ها را کپی کنید و رنگ/فاصله‌ها را تغییر دهید. بهترین راه یادگیری QuickDesign همین دست‌کاری کردن مثال‌هاست.")}
"""
    return {
        "slug": "examples",
        "title": "مثال‌های کامل",
        "heading": "مثال‌های کامل",
        "lead": "کارت، نوار بالا، بخش معرفی، ستون‌های قیمت و فرم؛ همه با هم.",
        "content": body,
    }


# --------------------------------------------------------------------------
# Assemble pages
# --------------------------------------------------------------------------
PAGES = {
    p["slug"]: p
    for p in [
        page_index(),
        page_getting_started(),
        page_syntax(),
        page_reference(),
        page_preflight(),
        page_macros(),
        page_colors(),
        page_sizing(),
        page_spacing(),
        page_text(),
        page_lists(),
        page_inheritance(),
        page_borders(),
        page_shadows(),
        page_dividers(),
        page_tables(),
        page_gradients(),
        page_bg_image(),
        page_filters(),
        page_transforms(),
        page_interaction(),
        page_containers(),
        page_layout(),
        page_flex(),
        page_flex_properties(),
        page_grid(),
        page_display(),
        page_buttons(),
        page_forms(),
        page_theme(),
        page_variants(),
        page_examples(),
    ]
}


def sidebar_html(active_slug):
    groups = []
    for group, links in NAV:
        items = "".join(
            f'<a class="doc-side-link{" is-active" if slug == active_slug else ""}" '
            f'href="{slug}.html">{title}</a>'
            for slug, title in links
        )
        groups.append(
            f'<div class="doc-side-group"><div class="doc-side-title">{group}</div>{items}</div>'
        )
    return "".join(groups)


def pager_html(slug):
    index = next(i for i, (s, _t) in enumerate(ORDER) if s == slug)
    prev_link = ""
    next_link = ""
    if index > 0:
        ps, pt = ORDER[index - 1]
        prev_link = (
            f'<a href="{ps}.html"><span class="dir">قبلی</span>'
            f'<span class="title">← {pt}</span></a>'
        )
    if index < len(ORDER) - 1:
        ns, nt = ORDER[index + 1]
        next_link = (
            f'<a class="next" href="{ns}.html"><span class="dir">بعدی</span>'
            f'<span class="title">{nt} →</span></a>'
        )
    return f'<nav class="doc-pager">{prev_link}{next_link}</nav>'


def render_page(page):
    slug = page["slug"]
    title = page["title"]
    heading = page.get("heading")
    lead = page.get("lead")
    head_block = ""
    if heading:
        head_block += f"<h1>{heading}</h1>"
    if lead:
        head_block += f'<p class="lead">{lead}</p>'

    nav_links = (
        '<a href="getting-started.html">شروع</a>'
        '<a href="syntax.html">مستندات</a>'
        '<a href="examples.html">مثال‌ها</a>'
    )

    return f"""<!doctype html>
<html lang="fa" dir="rtl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} — آموزش QuickDesign</title>
  <meta name="description" content="آموزش فارسی و مبتدی QuickDesign، سیستم کلاس‌نویسی برای NexelPy.">
  <link rel="stylesheet" href="assets/docs.css">
  <link rel="stylesheet" href="assets/quickdesign.css">
</head>
<body>
  <header class="doc-navbar">
    <button class="doc-menu-btn" data-menu-toggle aria-label="منو" aria-expanded="false">☰</button>
    <a class="doc-brand" href="index.html">
      <span class="doc-logo">QD</span>
      <span>QuickDesign</span>
      <span class="doc-version">v1.0</span>
    </a>
    <nav class="doc-nav-links">{nav_links}</nav>
  </header>

  <div class="doc-shell">
    <aside class="doc-sidebar" data-sidebar>
      {sidebar_html(slug)}
    </aside>

    <main class="doc-main">
      <article class="doc-content" data-content>
        {head_block}
        {page["content"]}
        {pager_html(slug)}
      </article>
      <nav class="doc-toc" data-toc aria-label="در این صفحه"></nav>
    </main>
  </div>

  <footer class="doc-footer">
    آموزش QuickDesign — ساخته‌شده برای NexelPy. این سایت استاتیک است و با
    <code>python3 learning/build.py</code> بازسازی می‌شود.
  </footer>

  <script src="assets/docs.js"></script>
</body>
</html>
"""


def collect_class_tokens(pages_html):
    tokens = []
    seen = set()
    for markup in pages_html:
        for match in re.finditer(r'class="([^"]*)"', markup):
            for token in match.group(1).split():
                if "=" in token and token not in seen:
                    seen.add(token)
                    tokens.append(token)
    # Component base rules (e.g. btn) must come before utility overrides such
    # as bg=none, otherwise the component's own declarations win.
    tokens.sort(key=lambda token: 0 if _is_component(token) else 1)
    return tokens


def _is_component(token):
    utility = token.split("=", 1)[0].split(":")[-1]
    spec = UTILITIES.get(utility)
    return bool(
        spec and (spec[0] in ("btn", "btn-glass") or spec[0].startswith("input-"))
    )


def theme_demo_css():
    """Scoped light/dark token blocks so the docs can show both side by side.

    In a real app the tokens live on ``:root`` and ``:root[data-theme]``; here
    we scope the same values to two wrapper classes (``.qd-theme-light`` /
    ``.qd-theme-dark``) so a single page can display both themes at once.
    """

    def block(selector, values, scheme):
        decls = "".join(
            f"--qd-{name}:{resolve_color(str(value))};"
            for name, value in values.items()
        )
        return f"{selector}{{{decls}color-scheme:{scheme};}}"

    return "\n".join(
        [
            block(".qd-theme-light", DEFAULT_LIGHT, "light"),
            block(".qd-theme-dark", DEFAULT_DARK, "dark"),
        ]
    )


def main():
    rendered = {}
    for slug, page in PAGES.items():
        rendered[slug] = render_page(page)

    for slug, markup in rendered.items():
        (HERE / f"{slug}.html").write_text(markup, encoding="utf-8")

    tokens = collect_class_tokens(rendered.values())
    rules = generate_css(tokens)
    header = "/* Generated by QuickDesign for the learning site. Do not edit. */\n"
    (HERE / "assets" / "quickdesign.css").write_text(
        header + "\n".join(rules) + "\n" + theme_demo_css() + "\n",
        encoding="utf-8",
    )

    print(f"[learning] wrote {len(rendered)} pages")
    print(f"[learning] {len(tokens)} class tokens -> {len(rules)} CSS rules")


if __name__ == "__main__":
    main()
