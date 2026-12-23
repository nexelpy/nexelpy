# NTG (Nexel Typography) — Complete Guide

NTG is a compact markup language that compiles to **Python + nexelpy**.
Each `.ntg` file is compiled to a `.py` file next to it, producing an
`async` function that renders a page/plugin.

---

## 1) What NTG does

- Every line is either a **tag** or **raw Python**.
- Tags become `x.<tag>(...)` method calls.
- Tag text becomes a Python string (an f-string when it contains `{...}`).
- Attributes are copied **verbatim** into the call's parentheses, with no
  analysis.
- Code blocks can be highlighted (py / html / css / js).
- You can define "widgets" (reusable functions) and call them from anywhere.
- An `ntg.css` file is written next to the NTG file, holding the colour
  classes.

---

## 2) Quick start

In the Python file that should build all `.ntg` files at startup:

```python
from nexelpy import NTG, Run

@Run("before")
def build_ntg():
    NTG(__file__)
```

When the project runs, NTG scans from this file's directory downward and
turns each `<name>.ntg` into `<name>.py` next to it.

Set the `Run` decorator input to `before` so the plugin is created before
routes are registered and is usable.

The output of each file is a function named after the file. If you write no
header, the default is a **widget**: `indexNTG.ntg` becomes
`def indexNTG(view):`. To generate a plugin, start the file with
`Plugin(...)` to get `async def indexNTG(...):`.

---

## 3) Structure of a `.ntg` file

```
Plugin(lang)

section(Class="p=2rem")
    h1:"hello"
    p:"this is a paragraph"
```

Output:

```python
from nexelpy import Plugin

async def indexNTG(lang):
    x = Plugin(__file__)
    with x.section(Class="p=2rem"):
        x.h1("hello")
        x.p("this is a paragraph")
    return x.RESPONSE()
```

---

## 4) Tags and attributes

Tag shape:

```
name(attrs){search}: text
```

- `name` is the tag name (e.g. `div`, `p`, `h1`).
- `(attrs)` is optional and copied **verbatim**; nothing inside is analysed.
- `{search}` is optional search metadata (see the search section).
- `: text` is optional (the tag text).
- The legacy `name:(attrs)` shape is still accepted.

Example:

```
div(Class="flex=col", id="main"): hello
```

Output:

```python
x.div("hello", Class="flex=col", id="main")
```

Notes:

- Write `Class` with a capital C (nexelpy converts it to `class`).
- Since attributes are not analysed, any expression Python accepts is valid,
  e.g. `data__lang="en" if lang is None else lang`.
- If you write a multi-line attribute group, it is collapsed to **one line**
  in the output.

---

## 5) Tag text

### a) Single-quoted (single line)

```
h2:'another title'
```

The text is only **that line** and does not continue onto the next line.

### b) Double-quoted (single line)

```
h1:"this is a title"
```

Inside the quotes you can use Python escapes (`\n`, `\"`, ...).

### c) Triple-quoted (multi-line)

```
p:"""
    first line
    second line
"""
```

The first blank line and the common indentation are removed (dedented).

### Interpolation `{...}`

Any text containing `{...}` becomes an f-string:

```
p:"hello {name}"
```

```python
x.p(f"hello {name}")
```

For a literal brace use `{{` and `}}`:

```
p:"a {{b}} {c}"
```

```python
x.p(f"a {{b}} {c}")
```

---

## 6) Indentation and children

Indentation is Python-like and determines the parent. A tag with children
becomes `with x.tag(...):`:

```
div(Class="box")
    h2: title
    p: body
```

```python
with x.div(Class="box"):
    x.h2("title")
    x.p("body")
```

A tag with neither text nor children is a plain call:

```
br:
```

```python
x.br()
```

---

## 7) Lists (`li`)

If you write several `li` in a row that are not under `ul`/`ol`, they are
automatically wrapped in a `with x.ul():` (even a single `li`):

```
li: one
li: two
```

```python
with x.ul():
    x.li("one")
    x.li("two")
```

If you write `ul` explicitly (e.g. to give it attributes), it is not wrapped
again:

```
ul(Class="list")
    li: one
```

---

## 7.5) Tables (`table`)

Inside `table`, a header tag named `th` or `head` and a body tag named `tb`
or `body` use a pipe-separated shorthand. Each `|` separates a cell, and a
trailing `|` at the end of a row is ignored. The header becomes
`thead > tr > th`, and each body line becomes `tbody > tr > td`.

```
table:
    th:"id | name | age"
    tb:"""
        1 | alex | 23 |
        2 | sara | 34 |
    """
```

```python
with x.table():
    with x.thead():
        with x.tr():
            x.th("id")
            x.th("name")
            x.th("age")
    with x.tbody():
        with x.tr():
            x.td("1")
            x.td("alex")
            x.td("23")
        with x.tr():
            x.td("2")
            x.td("sara")
            x.td("34")
```

`head` and `body` are aliases for `th` and `tb` inside a table. Outside a
table, `th`, `head`, `tb`, and `body` remain ordinary tags. Cells support
`{...}` interpolation, and an empty middle cell (`a | | c`) is preserved.

---

## 8) Comments

A line starting with `#` is copied verbatim into the output:

```
# this is a comment
p: hello
```

```python
# this is a comment
x.p("hello")
```

---

## 9) Raw Python

Any line that is not a tag, comment, or `def` is copied
**unchanged** into the plugin body. Indentation nests it like Python:

```
h1:"this is h1"
number=5
if number > 5:
    p:"{number} is gt 5"
```

```python
x.h1("this is h1")
number=5
if number > 5:
    x.p(f"{number} is gt 5")
```

So loops, conditions, and any other Python are allowed. A tag can be a child
of a Python block, and vice versa.

> Note: a line that looks like a tag (such as `print("x")` or `x: int = 5`)
> is treated as a **tag**, not Python. For tag-like Python, write it so it
> does not match the tag rules (e.g. with a space or a different variable
> name).

---

## 10) Raw-text tags (`code`, `pre`, `textarea`, `script`, `style`)

These tags take a text body, not tag children. The body can be written
**indented** below the tag:

```
pre:
    code:
        "a < b"
```

The body is bounded by indentation, so lines like `NTG(__file__)` stay text
inside it and do not become tags.

> A raw-text body **must be indented**; the unindented form is not supported.

---

## 11) Code highlighting

Use `code/<lang>` to highlight a block. Supported languages:

- `py` / `python` / `py3`
- `html` / `htm` / `xhtml` / `xml` / `svg`
- `css`
- `js` / `javascript` / `mjs` / `cjs` / `jsx`

Example:

```
pre(Class="bg=slate-19 p=1rem")
    code/py:"""
        def f(x):
            return x + 1
    """
```

Highlighting only produces the inner spans; the background and block styling
are controlled by the `code`/`pre` tag itself.

If you write `code:` without a language, the text stays **raw and
unhighlighted**.

---

## 12) Widgets (reusable functions)

A widget is defined with `def` at column zero, and its body is a tag tree:

```
def some_tag(a, b):
    div(Class="card")
        h1:"{a}"
        p:"{b}"
```

It can be called from anywhere on the page:

Unlike Python, where a function must be defined before it is called, in NTG
the function can be written at the end of the page too; the parser moves it
to the top during compilation.

```
section:
    some_tag(a="title", b="text")
```

Output:

```python
def some_tag(a, b, __nexel__):
    with __nexel__.div(Class="card"):
        __nexel__.h1(f"{a}")
        __nexel__.p(f"{b}")

async def indexNTG():
    x = Plugin(__file__)
    with x.section():
        some_tag(a="title", b="text", __nexel__=x)
    return x.RESPONSE()
```

Notes:

- The `def` line is copied verbatim, and only `__nexel__` is added to the
  arguments.
- Widgets are placed above the `async` function.
- A widget can call another widget.
- Calling with no arguments: `some_tag()`.
- Widget parameters and plugin parameters are the same kind of thing (both
  are function inputs).

### Returning elements from helpers

A helper can give names to elements and return them. Assign a tag with
`NAME=tag(attrs)` and return the names:

```
def ntg_widg():
    h1: "this is h1"
    DIV=div(Class="card", id="mydiv")
    span: "this is span not in #mydiv"
    DIV2=div(Class="card", id="mydiv2")
    return DIV, DIV2
```

Call the helper with a block and use the returned names as element
references. A reference line such as `DIV:` opens that exact element, so its
children are appended to it:

```
ntg_widg():
    DIV:
        p: "this is p with #mydiv parent"
    DIV2:
        p: "this is p with #mydiv parent2"
```

Output:

```python
def ntg_widg(__nexel__):
    __nexel__.h1("this is h1")
    DIV = __nexel__.div(Class="card", id="mydiv")
    __nexel__.span("this is span not in #mydiv")
    DIV2 = __nexel__.div(Class="card", id="mydiv2")
    return DIV, DIV2

def page(view):
    x = view
    DIV, DIV2 = ntg_widg(__nexel__=x)
    with DIV:
        x.p("this is p with #mydiv parent")
    with DIV2:
        x.p("this is p with #mydiv parent2")
    return x
```

The helper inserts the elements where it is called. The later `with DIV:`
blocks attach children to those same element objects, so the children stay
inside their original `div` instead of moving to the end of the page.

- One element: `return DIV`; several elements: `return DIV, DIV2`.
- When a helper returns one element, direct children inside its call block are
  attached to that returned element automatically.
- A returned name may be used as a reference (`DIV:`) inside the helper call
  block.
- `NAME=tag(...)` also works in a normal file or helper body; when it has
  children, the generated code uses `with ... as NAME:`.
- Helper calls use Python-style parentheses: `ntg_widg():`, not `ntg_widg:`.
- Calling with no children uses `ntg_widg()`; adding children uses `ntg_widg():`.

---

## 13) Code argument at the call site

You specify the highlight language at the **call site**, not in the widget
definition. This way one widget works for all languages:

```
def coding(someCode):
    pre(Class="bg=slate-19 p=1rem")
        code:"{someCode}"

section:
    coding(someCode/py="""print(1)""")
    coding(someCode/html="""<div class="x">hi</div>""")
    coding(someCode/css=""".box { color: #fff; }""")
    coding(someCode/js="""const x = 42;""")
```

Output (example):

```python
coding(someCode="<span class=\"ntg-keyword\">print</span>...", __nexel__=x)
```

Notes:

- The value must be a **string literal** (`"..."` or `"""..."""`). A variable
  or runtime expression raises an error.
- If the content itself contains quotes (like HTML), use **triple quotes**.
- A multi-line value is dedented.
- Inside the body use `code:{someCode}` (without a language); writing
  `code/py:{someCode}` raises an error because runtime highlighting is not
  possible.

---

## 14) Plugin or Widget

The first non-blank line can start with `Plugin(...)` or `Widget(...)`. If nothing is
written, **widget** is the default.

| Header | Generated function | Behaviour |
| :--- | :--- | :--- |
| `Widget(...)` or no header | `def name(view, ...):` | Renders into the `View` object passed as the first argument. No `Plugin` instance and no `RESPONSE()` processing. |
| `Plugin(...)` | `async def name(...):` | Creates `x = Plugin(__file__)` and returns `x.RESPONSE()`. |

```
Widget(lang)
section:
    p: "Hello {lang}"
```

becomes:

```python
def indexNTG(view, lang):
    x = view
    with x.section():
        x.p(f"Hello {lang}")
    return x
```

Call it from a view by passing the view object as the first argument:

```python
@Route("/")
async def home():
    x = View(__file__)
    indexNTG(x, lang="en")
    return x.RESPONSE()
```

The `view` parameter is added automatically; do not declare a parameter named
`view` in `Widget(...)`. All other parameters are copied verbatim after it.

For a plugin, declare the inputs like this:

```
Plugin(lang, username="alex")

section:
    h2:"hello"
```

```python
async def indexNTG(lang, username="alex"):
    x = Plugin(__file__)
    with x.section():
        x.h2("hello")
    return x.RESPONSE()
```

- Defaults, type hints, `*args` and `**kwargs` are allowed.
- For a plugin with no inputs: `Plugin()`.
- For a widget with no inputs: `Widget()` (or omit the header).
- Parameters are validated with Python's parser.
- An optional `@cache` line before the header adds Python's
  `functools.cache` decorator to the generated function and imports it:

  ```
  @cache
  Widget()
  Search("/doc")
  ```

> Because nexelpy calls the handler with no arguments, a function with a
> required parameter must be called from another view
> (`await indexNTG(lang=...)`); if every parameter has a default, it can also
> be used directly.

---

## 15) Colours and `ntg.css`

Pass colours to `NTG`; the key is `class:color` and the value is the list of
words that should get that class:

```python
NTG(
    __file__,
    colors={
        "ntg-magenta:#730080": ["if", "from", "import", "return"],
        "ntg-green:#176C00": ["Nexelpy", "View"],
    },
)
```

- The colour can be any CSS value (`#730080`, `rgb(...)`, `hsl(...)`, ...).
- To change a theme class colour without adding words, pass an empty list:
  `NTG(__file__, colors={"ntg-text:#e0e0e0": []})`.
- An `ntg.css` file is written next to the NTG file, and every page links to
  it.

Default theme classes:

`ntg-keyword`, `ntg-storage`, `ntg-builtin`, `ntg-string`, `ntg-number`,
`ntg-comment`, `ntg-operator`, `ntg-punct`, `ntg-name`, `ntg-def`,
`ntg-class`, `ntg-call`, `ntg-param`, `ntg-attr`, `ntg-decorator`,
`ntg-const`, `ntg-tag`, `ntg-doctype`, `ntg-entity`, `ntg-text`,
`ntg-selector`, `ntg-property`.

---

## 16) Search index

Declare the page URL once with `Search("/doc")`, then put a search spec in
`{...}` right after the tag's attributes and before the colon:

```
Search("/doc")

section(Class="bg=red"){keyword:"nexel nexelpy view plugin"}:
    h2:"this is h1"

section(Class="bg=blue"){tags:"*"}:
    h2:"this is content"

section(Class="bg=green"){keyword:"mixed", tags:"h2 h3 p"}:
    h2:"Only h2, h3, and p text is auto-collected"
```

- `Search("/doc")` is a compile-time directive and is not rendered as HTML.
- `keyword:"one two"` adds manual search terms.
- `tags:"h2 h3 p"` collects static text only from those descendant tags.
- `tags:"*"` collects static text from every tag.
- `tags:"section"` on a `section` collects all static text inside it.
- `{keyword:"...", tags:"..."}` combines both (`source: "mixed"`).
- `keyword`/`keywords` and `tag`/`tags` are accepted.
- Search metadata can be followed by normal tag text:
  `h1(id="hh"){keyword:"this is h1"}:"this is h1"`.
- The bare list shorthand `[one, two]` and list values such as
  `tags:["h2", "h3"]` are still accepted for compatibility.
- If the element has an `id`, that ID is used. Otherwise NTG builds a short
  deterministic base token from the page URL and file name, then appends
  `-1`, `-2`, `-3`, ... for each generated element and injects it into the
  tag.

The legacy lowercase form `search:"/doc"` is still accepted.

The build writes `ntg_search.py` next to the `NTG(__file__)` runner:

```python
SEARCH_INDEX = {
    "/doc": [
        {
            "id": "daea4s-1",
            "href": "/doc#daea4s-1",
            "tag": "section",
            "source": "manual",
            "terms": ["nexel", "nexelpy"],
        },
    ]
}
```

Use it in the app:

```python
from ntg_search import SEARCH_INDEX
```

Search annotations also work inside helper `def` blocks. For a reusable
section with a fixed style and runtime content:

```
def info_box(title, body):
    section(Class="bg=red"){keyword:"info box"}:
        h2:"{title}"
        p:"{body}"

info_box("Title", "Body"):
```

Search terms are fixed at build time. `tags` auto-collection only sees
static text and skips dynamic values such as `{title}`; for dynamic content
use manual `keyword` and/or an explicit `id`. Auto-generated IDs inside a
helper use a per-page counter (`_ntg_id`), so calling the same helper
multiple times on one page yields distinct IDs (`<base>-1`, `<base>-2`, ...)
automatically.

---

## 17) Project scanning and the `NTG` class

```python
NTG(file, ignore_dirs=None, strict=False, verbose=True, colors=None)
```

- Scanning starts at the **file's directory** and goes downward (not from the
  project root).
- If a subdirectory contains its own `NTG(...)` call, that whole subdirectory
  is skipped (its own NTG owns it).
- `ntg.css` is written next to the file that called `NTG(__file__)`.
- `strict=True` raises the first error; by default it only prints and keeps
  going.
- `results` returns a dict: `root`, `built`, `unchanged`, `errors`.

---

## 18) Common errors

| Error | Cause |
|---|---|
| `file name 'my-page' is not a valid Python function name` | The file name must be a valid Python identifier (`my-page.ntg` is invalid). |
| `unclosed '(' in attribute list` | An attribute parenthesis is not closed. |
| `unclosed '(' in widget call` | A widget call parenthesis is not closed. |
| `unindent does not match any outer indentation level` | Indentation does not match any parent level. |
| `unexpected indent` | Indented under a tag that cannot be a parent. |
| `invalid plugin parameters: ...` | The `Plugin(...)` parameters are invalid Python. |
| `code argument must be a valid string literal ...` | The code argument value is not a fixed string (or has nested quotes). |
| `cannot highlight a runtime placeholder at build time` | `code/<lang>:{param}` is written inside the body. |

---

## 19) What is not supported / limitations

- There is only **one** way to write each feature; do not use alternative
  forms.
- Plain tag text is **not multi-line**; use triple quotes for multi-line.
- Raw-text tag bodies **must be indented**.
- `def` is always a widget; do not use `def` for raw Python functions.
- A line that looks like a tag (e.g. `print("x")`) is treated as a tag.
- Multi-line raw Python (like a multi-line dict) must have its continuation
  **indented**.
- A code argument must be a fixed string; there is no runtime highlighting.
- JS: regex literals and `${...}` inside templates are not tokenized
  separately.
- CSS: nested selectors inside `@media` may get a slightly wrong property
  colour.

---

## 20) Quick reference

```
@cache                      # optional: cache the generated function
Plugin(lang, x=1)           # plugin inputs
Search("/doc")              # page search URL

# comment

div(Class="box")            # tag with attributes, has children
    h1:"title"              # quoted text
    p: plain text           # plain single-line text
    br:                     # tag with no children

li: one                     # auto-wrapped in ul

pre:
    code/py:                # Python highlight
        print(1)

def card(title):            # widget
    div(Class="card")
        h1:"{title}"

card(title="x")    # call a widget
coding(code/js="""const x = 1;""")   # code argument with language

number = 5                  # raw Python
if number > 0:
    p:"positive"
```
