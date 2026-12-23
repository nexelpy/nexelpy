# ntg — Nexel Typography

`ntg` compiles `.ntg` files into Python source that uses the
[nexelpy](https://pypi.org/project/nexelpy/) `Plugin` API.

## Syntax

```
tag(attrs){search}: text
    child: text
```

- Each line is a tag: `name`, optional `(attrs)`, optional `{search}`, then
  `:`. The legacy `name:(attrs)` shape is still accepted.
- Tag text comes in three forms, and the tag ends on the same line unless a
  triple-quoted string is used:
  - **Bare text** — the rest of the line, stripped. Never continues onto the
    next line.
  - **Quoted** — `"..."` or `'...'`, one line, Python string escapes.
  - **Triple-quoted** — `"""..."""` or `'''...'''`, may span lines; the first
    blank line and common indentation are removed (dedented).
  Text containing `{...}` becomes a Python f-string, so `{a}` is filled from
  the surrounding scope; write `{{`/`}}` for literal braces.
- Attributes are copied verbatim into the generated call. No parsing or
  rewriting happens inside `(...)`; it is dropped in place of the call's
  parentheses, e.g. `div(Class="flex=col")` becomes `x.div(Class="flex=col")`.
- An attribute group may span multiple lines (e.g. a triple-quoted string
  argument); it is joined until the parentheses balance. In the output it is
  collapsed onto a single line (whitespace outside quotes folded to one space).
- Indentation is Python-like and decides the parent.
- A tag with children becomes `with x.tag(...):`; otherwise `x.tag(...)`.
- `li` siblings that are not inside `ul`/`ol` are wrapped in `with x.ul():`.
- Inside `table`, `th`/`head` and `tb`/`body` use pipe-separated rows: `th:"a | b"` becomes `thead > tr > th`, and each line of `tb:"""..."""` becomes `tbody > tr > td`.
- Full-line `#` comments are copied into the output.
- `br:` and any tag without text or children becomes `x.br()`.
- Raw-text tags (`pre`, `code`, `textarea`, `script`, `style`) take a literal
  body either inline (`code/py:"""..."""`) or as an indented block below the
  tag. The block is bounded by indentation, so tag-looking lines such as
  `NTG(__file__)` stay text.
- A line that is not a tag, comment, or `def` is copied verbatim
  into the plugin body as raw Python. Indentation nests it like Python, so
  tags can live inside `if`/`for`/`else` blocks:

  ```
  h1:"this is h1"
  number=5
  if number > 5:
       p:"{number} is gt 5"
  ```

  becomes

  ```python
  x.h1("this is h1")
  number=5
  if number > 5:
      x.p(f"{number} is gt 5")
  ```

## Usage

```bash
python -m ntg build new.ntg        # writes new.py next to new.ntg
python -m ntg new.ntg              # shorthand
python -m ntg build new.ntg --stdout
```

The generated function name matches the file stem. By default `new.ntg`
becomes a widget (`def new(view):`); add a `Plugin(...)` header to generate
an async plugin instead. The file is written to `new.py`.

## Build the whole project on startup

Put an `NTG` call behind a nexelpy `Run("before")` hook. It finds the
project root (the nearest folder containing `.nexelpy`), scans every
`.ntg` file below it, and writes a `.py` file next to each one.

```python
from ntg import NTG
from nexelpy import Run

@Run("before")
def build_ntg():
    NTG(__file__)
```

- The root is detected by walking up for a `.nexelpy` marker; the marker
  is supplied by nexelpy and this class never creates or touches it.
- `ignore_dirs` adds folders to skip (on top of the built-in defaults such
  as `__pycache__`, `.git`, `node_modules`).
- `strict=True` re-raises the first compile error; by default errors are
  printed and the app keeps running.
- `NTG(...).results` returns `{"root", "built", "unchanged", "errors"}`.

Note: `Run` only accepts `"before"` or `"after"` (not `"befor"`).

## Code highlighting

Use `code/<lang>` to highlight a code block. Supported lexers:

- `py`/`python`/`py3`
- `html`/`htm`/`xhtml`/`xml`/`svg`
- `css`
- `js`/`javascript`/`mjs`/`cjs`/`jsx`

Other languages fall back to a generic lexer. Every lexer returns the same
token stream, so custom `colors` and the default theme apply uniformly.

```
code/py:
    def greet(name):
        if name:
            print("hello", name)
```

It compiles to:

```python
with x.pre():
    with x.code():
        x.raw_html("<span class=\"...\">if</span> ...")
```

The highlighter only produces the inner spans. Background and block styling
belong to the `code` tag. Plain `code:` (without a language) stays literal
text and is not highlighted.

### Colors

There is one syntax for colors: a dict whose keys are `class:color` and whose
values are the words that should use that class.

```python
NTG(
    __file__,
    colors={
        "ntg-magenta:#730080": ["if", "from", "import", "return"],
        "ntg-green:#176C00": ["Nexelpy", "View"],
    },
)
```

Only the listed words get a `<span>`; everything else stays plain. The color
may be any CSS color value (`#730080`, `rgb(...)`, `hsl(...)`, `var(...)`).

Without any `colors`, a built-in default theme still highlights Python
tokens (`ntg-keyword`, `ntg-string`, `ntg-number`, `ntg-comment`,
`ntg-call`, `ntg-name`, ...). Identifiers and import names use `ntg-name`;
dunder names such as `__file__` use `ntg-builtin`. Custom words override the
default theme. The default classes are written to `ntg.css` together with
your custom classes.

HTML text between tags is wrapped in `ntg-text`. To recolour it, override the
class in `DEFAULT_CLASS_COLORS` (`ntg/css.py`) or pass it directly:

```python
NTG(__file__, colors={"ntg-text:#e0e0e0": []})
```

An empty word list is fine when you only want to set the class colour.

The CSS is generated as a string and written **once per project** to
`ntg.css` in the project root (the folder containing `.nexelpy`). Every
generated plugin adds:

```python
x.link(parent=x.headTag, rel="stylesheet", href="/ntg.css?v=<hash>")
```

The `?v=<hash>` suffix is a content hash so browsers always fetch the current
stylesheet after a theme or color change instead of reusing a stale cache.

Python highlighting uses `tokenize` for exact spans and `ast` for semantic
roles. If `ast` fails, it logs a warning and continues with `tokenize`; if
`tokenize` also fails, the block is rendered as escaped plain text.

## Plugin or Widget

The first non-blank, non-comment line may start with `Plugin(...)` or `Widget(...)`.
If no header is written, **widget is the default**.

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

Use a widget from a view by passing the view object as the first argument:

```python
@Route("/")
async def home():
    x = View(__file__)
    indexNTG(x, lang="en")
    return x.RESPONSE()
```

The first parameter `view` is added automatically; do not declare a parameter
named `view` in `Widget(...)`. All other parameters are copied verbatim
after it.

## Function parameters

The first non-blank, non-comment line may declare the inputs with
`Plugin(...)` or `Widget(...)`. They are copied verbatim into the generated
function signature and validated with Python's own parser. In widget mode
the `view` parameter is prepended automatically:

```
Plugin(lang, username="alex")

section(Class="p=4", data__lang="en" if lang is None else lang)
    h2: this is h2
```

becomes:

```python
async def indexNTG(lang, username="alex"):
    x = Plugin(__file__)
    with x.section(Class="p=4", data__lang="en" if lang is None else lang):
        x.h2("this is h2")
```

Defaults, type hints, `*args` and `**kwargs` are all allowed. Attributes are
still copied verbatim, so they may contain Python expressions.

An optional `@cache` line before the header adds Python's `functools.cache`
decorator to the generated function:

```
@cache
Widget()
Search("/doc")
```

Note: nexelpy's route wrapper calls handlers with no arguments. A generated
function with required parameters must be called from another view
(`await indexNTG(lang=...)`); if every parameter has a default, it can also
be used directly as a route handler.

## Helper widgets (`def`)

Reusable fragments are plain `def` blocks. A definition starts at column 0;
its body is an indented tag tree. Call it from anywhere in the tree with
`name(attrs)` (or `name()` for no arguments).

```
def some_tag(a,b):
    div:
        h1: this is title {a}
        p: this is paragraph {b}

section:
    some_tag(a="widget",b="widget")
```

Definitions are emitted as top-level functions above the file's main
function. The `def NAME(...)` line is copied verbatim with the renderer
object appended as `__nexel__`, and the widget body renders through it:

```python
def some_tag(a,b, __nexel__):
    with __nexel__.div():
        __nexel__.h1(f"this is title {a}")
        __nexel__.p(f"this is paragraph {b}")


async def indexNTG():
    x = Plugin(__file__)
    with x.section():
        some_tag(a="widget",b="widget", __nexel__=x)
    return x.RESPONSE()
```

The call attributes are copied verbatim and `__nexel__` is passed the current
renderer, so widgets can call other widgets.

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

This compiles to:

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

- Return one element with `return DIV` or several with `return DIV, DIV2`.
- When a helper returns one element, direct children inside its call block are
  attached to that returned element automatically.
- A returned name may be used as a reference (`DIV:`) inside the helper call
  block.
- `NAME=tag(...)` also works inside a normal file or helper body; when it
  has children, the generated code uses `with ... as NAME:`.
- Helper calls use Python-style parentheses: `ntg_widg():`, not `ntg_widg:`.
- `ntg_widg()` remains the leaf-call form when you do not need to
  attach children to returned elements.

### Code arguments

The language is chosen **at the call site** with `name/<lang>=value`, so one
widget can render any language. The definition stays plain; the annotated
argument is turned into a highlighted HTML string at build time and the body
inserts it raw.

```
def coding(someCode):
    pre:
        code:{someCode}

section:
    coding(someCode/py="""
            print("this is python")
        """)
    coding(someCode/html="""<div class="x">hi</div>""")
```

becomes:

```python
def coding(someCode, __nexel__):
    with __nexel__.pre():
        __nexel__.code(f"{someCode}")


async def indexNTG():
    x = Plugin(__file__)
    with x.section():
        coding(someCode="<span class=\"ntg-keyword\">print</span>...", __nexel__=x)
        coding(someCode="<span class=\"ntg-tag\">div</span>...", __nexel__=x)
    return x.RESPONSE()
```

- The annotated value must be a valid string literal (`"..."` or `"""..."""`);
  a variable or runtime expression raises a clear build error. Use triple
  quotes when the content itself contains quotes (e.g. HTML attributes).
- A multi-line string argument is dedented and trimmed, so the highlighted
  output is flush-left regardless of how it is indented in the `.ntg` file.
- The definition never mentions the language; only the call does.
- Do not write `code/<lang>:{param}` inside the body: highlighting a runtime
  value is impossible, so this raises a build error. Use `code:{param}`.

## Search index

Search metadata is written inline on tags. Declare the page URL once with
`Search("/doc")`, then put a search spec in `{...}` right after the tag's
attributes and before the colon:

```
Search("/doc")

section(Class="bg=red"){keyword:"nexel nexelpy view plugin"}:
    h2:"this is h1"

section(Class="bg=blue"){tags:"*"}:
    h2:"this is content"

section(Class="bg=green"){keyword:"mixed", tags:"h2 h3 p"}:
    h2:"Only h2, h3, and p text is auto-collected"
```

`Search("/doc")` is a compile-time directive; it is not rendered as HTML.
Both `keyword` and `tags` accept a quoted string of space-separated values:

- `keyword:"one two"` adds manual search terms.
- `tags:"h2 h3 p"` collects static text only from those descendant tags.
- `tags:"*"` collects static text from every tag.
- `tags:"section"` on a `section` collects all static text inside it.
- `{keyword:"...", tags:"..."}` combines manual terms with filtered auto
  text (`source: "mixed"`).
- `keyword`/`keywords` and `tag`/`tags` are accepted.
- Search metadata can be followed by normal tag text:
  `h1(id="hh"){keyword:"this is h1"}:"this is h1"`.

The bare list shorthand `[one, two]` and list values such as
`tags:["h2", "h3"]` are still accepted for compatibility. Auto text never
includes dynamic values containing `{...}`.

If the element already has an `id`, that ID is used. Otherwise NTG generates
a short deterministic base token from the page URL and file name, then adds
`-1`, `-2`, `-3`, ... for each generated element:

```ntg
section(Class="bg=red"){keyword:"nexel nexelpy"}:
    h2:"this is h1"
```

becomes:

```python
with x.section(Class="bg=red", id="daea4s-1"):
    x.h2("this is h1")
```

The build writes `ntg_search.py` next to the `NTG(__file__)` runner hook:

```python
# Auto-generated by NTG. Do not edit.

SEARCH_INDEX = {
    "/doc": [
        {
            "id": "daea4s-1",
            "href": "/doc#daea4s-1",
            "tag": "section",
            "source": "manual",
            "terms": ["nexel", "nexelpy"],
        },
        {
            "id": "daea4s-2",
            "href": "/doc#daea4s-2",
            "tag": "section",
            "source": "auto",
            "text": "this is content",
        },
    ]
}
```

Use it in the app:

```python
from ntg_search import SEARCH_INDEX
```

Search annotations also work inside helper `def` blocks. This lets you build
a reusable section with a fixed style and pass its content at call time:

```ntg
def info_box(title, body):
    section(Class="bg=red"){keyword:"info box"}:
        h2:"{title}"
        p:"{body}"

info_box("Title", "Body"):
```

The search terms are static build-time data. `tags` auto-collection only
extracts static text; a dynamic value such as `{title}` is skipped. For
dynamic helpers, use manual `keyword` and/or an explicit `id`. Auto-generated
IDs inside a helper use a per-page counter (`_ntg_id`), so calling the same
helper multiple times on one page yields distinct IDs (`<base>-1`,
`<base>-2`, ...) automatically.

## Output shape

```python
from nexelpy import Plugin

async def new():
    x = Plugin(__file__)
    with x.section(class="bg-red"):
        x.h2("this is h2")
    return x.RESPONSE()
```

Attributes are intentionally not rewritten, so write them the way nexelpy
expects them in Python.
