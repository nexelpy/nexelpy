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

The output of each file is an `async` function named after the file. For
example, `indexNTG.ntg` becomes `async def indexNTG():`.

---

## 3) Structure of a `.ntg` file

```
Plugin:(lang)

section:(Class="p=2rem")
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
name:(attrs): text
```

- `name` is the tag name (e.g. `div`, `p`, `h1`).
- `(attrs)` is optional and copied **verbatim**; nothing inside is analysed.
- `: text` is optional (the tag text).

Example:

```
div:(Class="flex=col", id="main"): hello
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
div:(Class="box")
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
ul:(Class="list")
    li: one
```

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

Any line that is not a tag, comment, `def`, or `callFunc` is copied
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
pre:(Class="bg=slate-19 p=1rem")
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
    div:(Class="card")
        h1:"{a}"
        p:"{b}"
```

It can be called from anywhere on the page:

Unlike Python, where a function must be defined before it is called, in NTG
the function can be written at the end of the page too; the parser moves it
to the top during compilation.

```
section:
    callFunc:some_tag(a="title", b="text")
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
- Calling with no arguments: `callFunc:some_tag`.
- Widget parameters and plugin parameters are the same kind of thing (both
  are function inputs).

---

## 13) Code argument at the call site

You specify the highlight language at the **call site**, not in the widget
definition. This way one widget works for all languages:

```
def coding(someCode):
    pre:(Class="bg=slate-19 p=1rem")
        code:"{someCode}"

section:
    callFunc:coding(someCode/py="""print(1)""")
    callFunc:coding(someCode/html="""<div class="x">hi</div>""")
    callFunc:coding(someCode/css=""".box { color: #fff; }""")
    callFunc:coding(someCode/js="""const x = 42;""")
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

## 14) Plugin parameters

The first non-blank line can declare the plugin inputs:

```
Plugin:(lang, username="alex")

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
- For a plugin with no inputs: `Plugin:()`.
- Parameters are validated with Python's parser.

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

## 16) Project scanning and the `NTG` class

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

## 17) Common errors

| Error | Cause |
|---|---|
| `file name 'my-page' is not a valid Python function name` | The file name must be a valid Python identifier (`my-page.ntg` is invalid). |
| `unclosed '(' in attribute list` | An attribute parenthesis is not closed. |
| `unclosed '(' in widget call` | A widget call parenthesis is not closed. |
| `unindent does not match any outer indentation level` | Indentation does not match any parent level. |
| `unexpected indent` | Indented under a tag that cannot be a parent. |
| `invalid plugin parameters: ...` | The `Plugin:(...)` parameters are invalid Python. |
| `code argument must be a valid string literal ...` | The code argument value is not a fixed string (or has nested quotes). |
| `cannot highlight a runtime placeholder at build time` | `code/<lang>:{param}` is written inside the body. |

---

## 18) What is not supported / limitations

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

## 19) Quick reference

```
Plugin:(lang, x=1)          # plugin inputs

# comment

div:(Class="box")           # tag with attributes, has children
    h1:"title"              # quoted text
    p: plain text           # plain single-line text
    br:                     # tag with no children

li: one                     # auto-wrapped in ul

pre:
    code/py:                # Python highlight
        print(1)

def card(title):            # widget
    div:(Class="card")
        h1:"{title}"

callFunc:card(title="x")    # call a widget
callFunc:coding(code/js="""const x = 1;""")   # code argument with language

number = 5                  # raw Python
if number > 0:
    p:"positive"
```
