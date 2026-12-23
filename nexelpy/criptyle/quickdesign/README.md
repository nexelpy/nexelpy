# QuickDesign

A Tailwind-style utility CSS generator for NexelPy, exposed as the
`Quickdesign` class. It scans the project's Python files, collects every class
used in `Class="..."`, de-duplicates them, and writes one CSS file. Only the
classes actually used are written, so the output carries no unused rules.

## Plugin usage

```python
from nexelpy import Quickdesign, Run

@Run("before")
def style():
    Quickdesign(__file__)
```

Signature:

```python
Quickdesign(
    file,                 # usually __file__
    export_path=None,     # default: quickdesign.css next to `file`
    macros=None,          # dict or list of dicts
    variables=None,       # dict or list of dicts
    dark=None,            # dict of dark theme token overrides
    ignore_dirs=None,     # extra folders to skip while scanning
    preflight=True,       # emit the base CSS reset first
)
```

The project root is found from the nearest `.nexelpy` marker (like before), so
all modules are scanned. `export_path` accepts a `str`, `Path`, or any
path-like object (e.g. `Pathing("./QE.css")`).

## Preflight reset

By default a small reset is written before every other rule:

- `box-sizing:border-box` on every element and pseudo-element
- zero margin/padding on all elements
- `a { color:inherit; text-decoration:none }`
- list markers removed (`ul, ol`)
- images/media made block-level and responsive
- form controls inherit font/color; buttons have no default chrome
- tables collapse borders
- a readable type scale: `h1` 2rem down to `h6` 0.875rem, headings bold,
  paragraphs at `line-height:1.6`, `small`/`strong`/`b` normalized

This fixes the classic `w=100%` overflow caused by default `ul` padding, and
lets flex/grid containers shrink correctly. Disable it when you already ship
your own reset:

```python
Quickdesign(__file__, preflight=False)
```

## Variables and macros

Both inputs accept a single dict or a list of dicts (later dicts win), so you
can layer a base theme and page overrides.

**Variables** use `@name` and are substituted at build time inside class
*values* (never CSS custom properties):

```python
variables = {"@color1": "#fff", "@size1": "27px"}

x.h1("Hi", Class="t=@color1")
x.div(Class="p=@size1")
```

The class name in HTML stays `t=@color1`; only the value `#fff` is written
into the CSS declaration. Variables may reference other variables.

**Macros** use `@@name` and are a named bundle of classes that becomes one CSS
class:

```python
macros = {"@@btn": "bg=red-4 t=red-20 hover:bg=red-6 p=@size1"}

x.button("go", Class="@@btn")
x.div(Class="p=2 @@btn m=1")   # extra classes before/after are fine
```

`@@btn` emits `.@@btn{...}` (plus `.@@btn:hover{...}` for variants). Macros may
use variables and other macros. Everything a macro produces is a base layer, so
plain utilities like `p=2` still override it.

### Auto-discovery

You do not have to pass `macros`/`variables` to the constructor. Any project
file (outside `ignore_dirs`) may declare them at module level, and the scanner
picks them up automatically:

```python
# theme.py — anywhere in the project
__QDvar__ = {"@color1": "#fff", "@size1": "27px"}
__QDmacro__ = {"@@btn": "bg=red-4 t=red-20 p=@size1 br=2rem"}
```

Both accept a dict or a list of dicts (later dicts win). Files are scanned in
sorted order, so later files override earlier ones. Values must be plain
literals (no f-strings, calls, or names) — non-literal assignments are skipped
silently. Explicit constructor arguments are merged last and therefore override
discovered values.

## Theme

QuickDesign ships a small semantic palette so you do not need a `dark:` class
for every element. These token names are accepted anywhere a color is accepted:

Write them without `@` (`bg=surface`).

| Token | Meaning | Light | Dark |
| :--- | :--- | :--- | :--- |
| `bg` | page background | near-white | near-black |
| `fg` | main text color | near-black | near-white |
| `surface` / `surface-2` | card / panel background | light gray steps | dark gray steps |
| `muted` | secondary text | mid gray | mid gray |
| `line` | borders and dividers | light border gray | dark border gray |
| `primary` / `primary-fg` | accent and text on it | blue / white | blue / white |

```python
x.div(Class="bg=bg t-color=fg")
x.div(Class="bg=surface border=line br=12px p=16px")
```

Each token compiles to `var(--qd-<name>)`. The generated CSS defines the light
values (the default) on `:root`, and the dark values on
`:root[data-theme="dark"]`. The OS preference is intentionally ignored so the
default stays light until the page opts into dark. The body gets a default
`background-color:var(--qd-bg)` and `color:var(--qd-fg)`.

Override the dark values from any project file with `__QEdark__`:

```python
__QEdark__ = {
    "bg": "slate-20",
    "surface": "slate-18",
    "primary": "violet-10",
}
```

Keys may be bare (`surface`) or prefixed (`--qd-surface`). Values are palette
keys or raw CSS colors. The constructor also accepts `dark={...}`, which is
merged last and wins over discovered files.

Switching is pure attribute state, so QuickEvent is enough — no custom JS:

```python
x.button("Dark", click=["setAttr", "html", "data-theme", "dark"])
x.button("Light", click=["setAttr", "html", "data-theme", "light"])
x.button("Reset", click=["removeAttr", "html", "data-theme"])
```

`data-theme="dark"` turns dark mode on and `data-theme="light"` forces light;
removing the attribute returns to the light default.

## Quick reference

| Group | Utilities |
| :--- | :--- |
| Color | `bg` `t-color` `fill` `stroke` `caret` `accent` |
| Size | `w` `h` `mw`/`max-w` `mh`/`max-h` `min-w` `min-h` `m` `mt` `mr` `mb` `ml` `p` `pt` `pr` `pb` `pl` `br` `gap` `gap-x` `gap-y` `space-x` `space-y` `top` `right` `bottom` `left` |
| Shorthand (two props) | `mx` `my` `px` `py` |
| Border / outline | `border` `border-t/r/b/l/x/y` + `border-width/style/color` + per-side longhands `outline` `outline-width/style/color` |
| Shadow | `sh` `sh-x` `sh-y` `sh-blur` `sh-spread` `sh-color` |
| Layout | `container` `flex` `d` `reader` |
| Flex props | `flex-short` `flex-grow` `flex-shrink` `flex-basis` `flex-order` `flex-self` `flex-content` `flex-justify` `flex-items` `flex-dir` `flex-wrap` `flex-flow` `flex-gap` `flex-gap-x` `flex-gap-y` |
| Grid | `grid` `col` `grid-cols` `grid-rows` `grid-flow` `grid-auto-cols` `grid-auto-rows` `grid-gap` `grid-gap-x` `grid-gap-y` `grid-justify` `grid-content` `grid-items` `grid-self` `grid-justify-items` `grid-justify-self` `grid-col` `grid-row` `grid-area` |
| Typography | `t` `t-font` `t-size` `t-weight` `t-style` `t-leading` `t-tracking` `t-align` `t-align-x` `t-align-y` `t-decoration` `t-underline` `t-color` `t-shadow` `t-dir` … |
| Gradients | `bg-gradient` `t-gradient` `border-gradient` |
| Interaction | `t-select` `cursor` `opacity` `zoom` |
| Inheritance | `inherit` `no-inherit` |
| Transform | `rotate` `scale` `translate` `skew` `origin` |
| Lists | `list` `list-type` `list-img` `list-position` |
| Background image | `bg-img-url` `bg-img-size` `bg-img-pos` `bg-img-repeat` `bg-img-attach` `bg-img-clip` |
| Filters | `filter` `backdrop-filter` |
| Components | `btn` |
| Form controls | `input-text` `input-area` `input-select` `input-check` `input-radio` `input-switch` `input-range` `input-file` `input-color` |
| Layout & box | `pos` `z` `overflow` `overflow-x` `overflow-y` `inset` `inset-x` `inset-y` `visible` `aspect` `float` `clear` `clip` `blend` `isolate` `object` `object-pos` |
| Dividers & rings | `divide` `divide-x` `divide-y` `hr` `vr` `ring` `ring-width` `ring-color` |
| Tables | `table-layout` `border-collapse` `border-spacing` `caption-side` `empty-cells` |
| Breakpoints | `sm:` `md:` `lg:` `ws:` `ul:` `uw:`, `max-*:`, `at-*:` |
| States | `hover:` `focus:` `active:` `visited:` `disabled:` `checked:` `focus-visible:` `focus-within:` `first:` `last:` |
| Variants | `dark:` `light:` `print:` `motion-reduce:` `group-hover:` `peer-checked:` `before:` `after:` `placeholder:` `rtl:` `ltr:` `aria-*:` `data-*:` |

## Class syntax

Every class has the shape `[variant:]utility=value`. There is no plain-class
form. Several classes are separated by space.

```python
x.div(Class="container=lg flex=row-center-between bg=slate-2 p=16px")
```

Commas are not separators, so a value such as `bg=rgb(23,23,23)` stays in one
piece. A value cannot contain a real space; see how `sh` handles that.

Rules are emitted in two layers. Base components/presets (`table*`, `btn*`,
`input-*`, `container`, `flex`) come first; plain utilities come after. So a
utility like `w=50%` or `br=1rem` always overrides a component default
(e.g. `table`'s `width:100%`), no matter where either class first appeared in
the project. Within each layer, classes keep first-seen source order, so a
later class still overrides an earlier one — that is what lets a compact form
override a simple one:

```python
x.h1(Class="border=slate-20 border=1px|dotted|teal-6")
# final border: 1px dotted teal-6
```

## Value model

- Colors. If the value is a palette key (`red`, `red-5`) it is looked up in the
  shared palette; any other value is written straight into the CSS value. That
  gives you both systems at once: `bg=red-5`, `bg=navy`, `bg=#fff`,
  `bg=rgb(23,23,23)`, `t-color=hsl(200,80%,50%)`.
- Sizes. No lookup at all. Whatever you write after `=` goes verbatim into the
  CSS value, so there is no fixed scale: `w=123px`, `p=1.75rem`, `h=42vh`,
  `t-size=13.5pt`. You provide the unit.
- Digits. Persian and Arabic-Indic digits in values are normalized to ASCII,
  so `divide=۱px|slate-۶` works like `divide=1px|slate-6`.

## Modifiers

Three modifiers can be mixed with any utility.

**Negative values.** Prefix the utility with `-`, or write a leading `-` in the
value. Both mean the same thing. Only utilities where a negative makes sense
accept it (margins, insets, `translate`, `rotate`, `skew`, `scale`, `z`,
`order`, `space-x`/`space-y`, tracking).

```python
-m=8px          # margin:-8px
m=-8px          # margin:-8px
-translate=10px|20px   # translate:-10px -20px
```

**Important.** Put `!` before the value or right after the utility name.

```python
bg=!blue-1      # background-color: ... !important
bg!=blue-2      # same
space-x=8px!    # trailing ! also works
```

**calc / min / max / clamp.** A value cannot contain a real space, so inside
these functions use `_` for a space. It is converted for you.

```python
w=calc(100%_-_2rem)          # width:calc(100% - 2rem)
h=clamp(1rem,_2vw,_3rem)     # height:clamp(1rem, 2vw, 3rem)
```

## Palette

15 colors. Each is a light-to-dark ramp of 20 steps; step 1 is the lightest and
step 20 the darkest. A bare name (no number) is the mid, fully saturated color.

```
red orange brown yellow lime green teal blue navy sky
magenta violet purple pink slate
```

`slate` is achromatic and runs from near-white to near-black, so it doubles as
your neutral set.

`transparent` and `currentColor` (short alias `current`) also work anywhere a
palette color is accepted. `bg=none` is a shortcut for `bg=transparent`.

| Class | Meaning |
| :--- | :--- |
| `bg=red-5` | light red |
| `bg=red-18` | dark red |
| `bg=red` | mid red |
| `t-color=slate-1` | near-white text |
| `t-color=slate-20` | near-black text |

## Variants

Variants come before the utility and may stack (`dark:hover:bg=red-5`). They
are parsed only up to the `=`, so a `:` inside a value (like a gradient stop
`0%:teal-4`) is never mistaken for a variant.

**Pseudo-classes:** `hover` `focus` `active` `visited` `disabled` `checked`
`focus-visible` `focus-within` `first` `last`.

**Breakpoints:**

| Name | Width | Exact band (`at-<name>`) |
| :--- | :--- | :--- |
| `sm` | 640px | 640px – 767.98px |
| `md` | 768px | 768px – 1023.98px |
| `lg` | 1024px | 1024px – 1279.98px |
| `ws` | 1280px | 1280px – 1535.98px |
| `ul` | 1536px | 1536px – 1919.98px |
| `uw` | 1920px | 1920px and up |

There are three ways to target a breakpoint:

| Form | Meaning | Media query |
| :--- | :--- | :--- |
| `sm:` | from `sm` **up** (min-width) | `@media (min-width:640px)` |
| `max-sm:` | up to `sm` (max-width) | `@media (max-width:640px)` |
| `at-sm:` | **only** the `sm` band | `@media (min-width:640px) and (max-width:767.98px)` |

`at-<name>` uses the next breakpoint as its upper bound. `at-uw` (the last
canonical breakpoint) has no upper bound and becomes `@media (min-width:1920px)`.

The upper bound uses `0.02px` less than the next breakpoint
(`767.98px` instead of `768px`) so fractional device pixels never match two
adjacent bands at once. This uses classic `min-width`/`max-width` queries
rather than CSS range syntax, for older-browser support.

```python
x.p("sm", Class="d=none at-sm:d=block")   # only 640–767.98
x.p("md", Class="d=none at-md:d=block")   # only 768–1023.98
x.p("lg", Class="d=none at-lg:d=block")   # only 1024–1279.98
```

Exact bands are disjoint from each other, so `at-sm`, `at-md`, `at-lg`, ...
never override one another.

**Media ordering (deterministic):**

Generated rules are ordered so responsive overrides do not depend on where a
class first appeared in the project:

1. Base-component rules come before utility rules, so utilities always override
   component defaults.
2. Within each layer (base components, then utilities), non-media rules come
   before media rules.
3. Media rules are sorted by breakpoint:
   - `min-width` ascending: `sm` → `md` → `lg` → `ws` → `ul` → `uw`.
   - `max-width` descending: `max-uw` → ... → `max-md` → `max-sm`
     (so the narrowest matching `max-*` wins).
   - `at-*` bands with an upper bound ascending: `at-sm` → `at-md` → ...
     → `at-ul`. (`at-uw` has no upper bound, so it is emitted as a plain
     `min-width` rule: `@media (min-width:1920px)`.)
   - other media (`print`, `motion-reduce`) last, in source order.

Because non-media rules always come before media rules, this works regardless
of source order:

```python
Class="sm:d=block d=none"   # .d=none is emitted first, media second → correct
Class="d=none sm:d=block"   # same generated order
```

Because `min-width` rules are sorted ascending, `md:` overrides `sm:` at
`≥768px` regardless of source order. Because `max-width` rules are sorted
descending, `max-sm:` overrides `max-md:` at `≤640px`. Because `at-*` comes
after both, an `at-*` band wins if it overlaps `sm:`/`max-*` on the same
property.

**Media / state variants:**

| Variant | Effect |
| :--- | :--- |
| `dark:` | `[data-theme="dark"]` only |
| `light:` | `[data-theme="light"]` only |
| `print:` | `@media print` |
| `motion-reduce:` | `@media (prefers-reduced-motion: reduce)` |
| `group-hover:` | prefix `.group:hover ` (parent hover) |
| `peer-checked:` | prefix `.peer:checked ~ ` (sibling state) |
| `rtl:` / `ltr:` | append `:dir(rtl)` / `:dir(ltr)` |
| `aria-<name>:` | append `[aria-<name>="true"]` |
| `data-<name>:` | append `[data-<name>]` |

**Pseudo-elements:** `before:` `after:` append `::before`/`::after` and add
`content:""` automatically. `placeholder:` appends `::placeholder`.

```
hover:bg=red-5            # .hover\:bg\=red-5:hover { ... }
sm:bg=blue-2              # @media (min-width:640px) { ... }
sm:hover:bg=green-8       # media query plus :hover
max-md:bg=red-5           # @media (max-width:768px) { ... }
at-md:bg=red-5            # @media (min-width:768px) and (max-width:1023.98px) { ... }
dark:bg=slate-18          # only under [data-theme="dark"]
group-hover:bg=red-5      # .group:hover .group-hover\:bg\=red-5 { ... }
peer-checked:bg=green-5   # .peer:checked ~ .peer-checked\:bg\=green-5 { ... }
before:bg=red-5           # .before\:bg\=red-5::before { content:""; ... }
placeholder:t-color=slate-8   # ...::placeholder { ... }
rtl:t-align=right      # .rtl\:t-align\=right:dir(rtl) { ... }
aria-expanded:bg=red-5    # ...[aria-expanded="true"] { ... }
data-active:bg=red-5      # ...[data-active] { ... }
```

`dark:` and `light:` are emitted under `:root[data-theme="..."]`, so a manual
switch on `<html>` controls them. The OS preference is not used automatically:

```python
x.button("Dark", click=["setAttr", "html", "data-theme", "dark"])
x.button("Light", click=["setAttr", "html", "data-theme", "light"])
x.button("Reset", click=["removeAttr", "html", "data-theme"])
```

The breakpoint prefixes are `sm md lg ws ul uw`. They use the same names and
widths as the `container=` tokens (see Container below): a prefix wraps the rule
in a media query, while a `container=` token sets a max-width.

## Responsive scaling (`response-scale`)

Instead of writing every size utility once per breakpoint, put a single
`response-scale` on a parent. It sets an inheritable `--qd-scale` custom
property, and every scalable length inside that subtree is multiplied by it:

```python
with x.nav(Class="response-scale=max-sm:0.7|max-md:0.85|max-lg:1 p=1rem gap=1rem"):
    x.button("☰", Class="btn-size=1.5rem")
    x.span(Class="svg-url=/static/icon/home-40.svg svg-size=30px")
    x.a("Home", Class="t-size=1.2rem")
```

The token accepts `variant:factor` parts separated by `|`. A bare number (no
`variant:`) sets the base value. `min-width` variants (`sm`, `md`, `lg`, ...)
`max-width` variants (`max-sm`, `max-md`, ...) and exact bands (`at-sm`,
`at-md`, ...) all work; the generator orders them so the narrowest matching
breakpoint wins. Exact `at-*` bands are disjoint, so if you want scaling below
`sm` too, add a bare base value:

```python
Class="response-scale=0.6|at-sm:0.6|at-md:0.7|at-lg:0.8|at-ws:0.9|at-ul:1"
```

```css
@media (max-width:1024px) { .response-scale\=... { --qd-scale: 1; } }
@media (max-width:768px)  { .response-scale\=... { --qd-scale: 0.85; } }
@media (max-width:640px)  { .response-scale\=... { --qd-scale: 0.7; } }

.btn-size\=1\.5rem { font-size: calc(1.5rem * var(--qd-scale,1)); }
.svg-size\=30px    { width: calc(30px * var(--qd-scale,1)); height: calc(30px * var(--qd-scale,1)); }
.gap\=1rem        { gap: calc(1rem * var(--qd-scale,1)); }
```

**What scales:** absolute/root-relative lengths with `px`, `pt`, `pc`, `rem`,
`cm`, `mm` or `in` — including `w`, `h`, `max-w`/`mw`, `min-w`, `p`, `m`,
`gap`, `br`, `t-size`, `btn-size`, `svg-size`, `circle`, `neu`/`glass`
distances, shadows, borders, `hr`/`vr`, `translate`, `inset` and component
base font sizes (`btn`, `input-*`, `table`). Inside `calc()`, `clamp()`,
`min()` and `max()` only the scalable length tokens are wrapped.

**What does not scale:** `%`, `vw`/`vh`/`vmin`/`vmax`, `em`, `fr`, bare
numbers, keywords (`auto`, `none`, `fit`, `full`, ...) and colors. `em`
already follows the element's `font-size`, so scaling it again would
double-scale. Component internals that use `em` (button padding, control
sizing) scale automatically once their base font-size scales.

Scaling is only active when at least one `response-scale` token exists in the
project; projects that never use it keep the exact plain CSS output.

### Default text does not scale

Plain text with no `t-size` uses the browser/inherited font size (usually
16px), which QuickDesign did not author, so `response-scale` leaves it alone.
This is intentional: only sizes you actually write are scaled. To make the
default text inside a scaled subtree scale too, put `t-size` on the same
element as `response-scale`; children inherit the scaled font size:

```python
with x.nav(Class="response-scale=0.6|md:0.7|lg:0.8|ws:0.9|ul:1 t-size=1rem gap=1rem"):
    x.a("Home")                          # inherits the scaled 1rem
    x.a("Docs", Class="t-size=1.2rem")   # explicit size, also scaled
```

Without `t-size` on the container, `x.a("Home")` stays at the default size
while explicitly sized utilities (`btn-size`, `svg-size`, `gap`, ...) scale.

### Opting an item out (`no-rs`)

Put `no-rs=*` on an item to keep it (and its subtree) at the original size:

```python
with x.nav(Class="response-scale=max-sm:0.7|max-md:0.85|max-lg:1 gap=1rem"):
    x.button("☰", Class="btn-size=1.5rem")
    x.img(src="/static/icon/user.png", Class="w=60px no-rs=*")
```

```css
.no-rs\=\* { --qd-scale: 1; }
```

Because `--qd-scale` is inherited, the item and everything inside it stop
scaling while the rest of the subtree keeps scaling. `no-rs` works with any
variant prefix, so it can be applied at a breakpoint too:

```python
Class="md:no-rs=*"       # unscaled from md and up
Class="max-md:no-rs=*"   # unscaled below md
```

Accepted values are `*`, `all` and `1`.

## Color utilities

The value is a palette key or any raw CSS color.

| Utility | CSS property | Example |
| :--- | :--- | :--- |
| `bg` | `background-color` | `bg=teal-4` |
| `t-color` | `color` | `t-color=navy` |
| `fill` | `fill` | `fill=red-10` |
| `stroke` | `stroke` | `stroke=#123` |
| `caret` | `caret-color` | `caret=blue-12` |
| `accent` | `accent-color` | `accent=violet` |

## Size utilities

The value goes verbatim into the property. Always include the unit.

| Utility | CSS property | Example |
| :--- | :--- | :--- |
| `w` | `width` | `w=240px` |
| `h` | `height` | `h=50%` |
| `mw` | `max-width` | `mw=48rem` |
| `mh` | `max-height` | `mh=90vh` |
| `max-w` | `max-width` (alias of `mw`) | `max-w=48rem` |
| `max-h` | `max-height` (alias of `mh`) | `max-h=90vh` |
| `min-w` | `min-width` | `min-w=320px` |
| `min-h` | `min-height` | `min-h=100vh` |
| `m` | `margin` | `m=24px` |
| `mt` | `margin-top` | `mt=8px` |
| `mr` | `margin-right` | `mr=auto` |
| `mb` | `margin-bottom` | `mb=2rem` |
| `ml` | `margin-left` | `ml=0` |
| `p` | `padding` | `p=1.5rem` |
| `pt` | `padding-top` | `pt=12px` |
| `pr` | `padding-right` | `pr=2%` |
| `pb` | `padding-bottom` | `pb=3vh` |
| `pl` | `padding-left` | `pl=4vw` |
| `br` | `border-radius` | `br=12px` |
| `br-tl` / `br-tr` / `br-br` / `br-bl` | per-corner radius | `br-tl=12px` |
| `br-b` / `br-t` / `br-r` / `br-l` | two-corner radius | `br-b=12px` |
| `outline-offset` | `outline-offset` | `outline-offset=4px` |
| `gap` | `gap` | `gap=16px` |
| `space-x` | margin between children (horizontal) | `space-x=8px` |
| `space-y` | margin between children (vertical) | `space-y=8px` |
| `top` / `right` / `bottom` / `left` | inset offsets | `top=10px` |

`gap` spaces grid/flex items; `space-x` / `space-y` add a margin to every
child after the first (`> * + *`), so they work on any container, not just
flex/grid. Both accept a negative value.

`br` accepts a compact four-corner list with `|`:
`br=1px|2px|3px|4px` → `border-radius:1px 2px 3px 4px`.

Shorthands that expand into two properties:

| Utility | CSS properties | Example |
| :--- | :--- | :--- |
| `mx` | `margin-left`, `margin-right` | `mx=16px` |
| `my` | `margin-top`, `margin-bottom` | `my=8px` |
| `px` | `padding-left`, `padding-right` | `px=24px` |
| `py` | `padding-top`, `padding-bottom` | `py=10px` |

## Border and outline

`border` and `outline` accept a color, a width, a style keyword, or a compact
`width|style|color` list. A single color or width also emits `solid`, because
CSS hides a border/outline whose style is `none` (the default). That is why
`border=3px` alone used to produce CSS but show nothing.

| Value | Result |
| :--- | :--- |
| `border=slate-20` | `border-color` + `border-style:solid` |
| `border=3px` | `border-width:3px` + `border-style:solid` |
| `border=dashed` | `border-style:dashed` |
| `border=1px\|solid\|slate-20` | width + style + color |
| `border=slate-20\|dashed\|2px` | parts may be in any order |
| `border-b=1px\|solid\|slate-20` | same syntax on one side |
| `border-x=1px` | left and right sides |
| `outline=2px\|dashed\|blue-5` | `outline-width/style/color` |
| `outline=2px\|solid\|blue-5\|4px` | width/style/color + `outline-offset` |

How the decision is made. A value counts as a color when it is:

- a palette key, e.g. `slate`, `red-5`, `navy-12`, or
- a hex value starting with `#`, e.g. `#123456`, `#00000066`, or
- a color function, e.g. `rgb(...)`, `rgba(...)`, `hsl(...)`, `hsla(...)`,
  `hwb(...)`, `lab(...)`, `lch(...)`, `oklab(...)`, `oklch(...)`, `color(...)`.

Everything else is treated as a size and written into the width property.

```
border=red-5                      # border-color + border-style:solid
border=2px                        # border-width:2px + border-style:solid
outline=3px                       # outline-width:3px + outline-style:solid
outline=slate-4                   # outline-color + outline-style:solid
border=1px|solid|slate-20         # border-width/style/color
border=slate-20|dashed|2px        # order-independent compact form
outline=2px|solid|blue-5|4px      # second length becomes outline-offset
```

For `outline`, a second length in the compact list is written as
`outline-offset`. `outline-offset=<size>` also works on its own.

Side utilities use the same value grammar as `border` but only write the
chosen edge(s): `border-t` `border-r` `border-b` `border-l` (single side) and
`border-x` `border-y` (both sides of one axis).

```
border-b=1px|solid|slate-6        # border-bottom-width/style/color
border-t=red-8                    # border-top-color + solid
border-y=2px                      # top and bottom width + solid
```

For composition across several classes, use the single-property utilities.
They set exactly one property, so the result does not depend on which rule
the generator happens to emit last:

| Class | CSS |
| :--- | :--- |
| `border-width=1px` | `border-width:1px` |
| `border-style=dashed` | `border-style:dashed` |
| `border-color=line` | `border-color:var(--qd-line)` |
| `outline-width=2px` | `outline-width:2px` |
| `outline-style=dashed` | `outline-style:dashed` |
| `outline-color=blue-6` | `outline-color:rgb(...)` |

```python
Class="border-width=1px border-style=solid border-color=line"
```

Every side has the same three longhands. `x` and `y` write both sides of the
axis:

| Longhands | CSS |
| :--- | :--- |
| `border-width-t/style-t/color-t` | `border-top-*` |
| `border-width-r/style-r/color-r` | `border-right-*` |
| `border-width-b/style-b/color-b` | `border-bottom-*` |
| `border-width-l/style-l/color-l` | `border-left-*` |
| `border-width-x/style-x/color-x` | `border-left-*` + `border-right-*` |
| `border-width-y/style-y/color-y` | `border-top-*` + `border-bottom-*` |

```python
Class="border-width-t=1px border-color-t=line"
```

The side-at-the-end form is the only supported spelling.

## Shadow

`sh` takes one of three forms. Two of them are single values, the third is
the compact list.

Single value, a color (default geometry `0 4px 8px`):

```
sh=slate-20       # box-shadow: 0 4px 8px rgb(20,20,20)
sh=red-5          # box-shadow: 0 4px 8px rgb(247,152,152)
sh=#00000066      # box-shadow: 0 4px 8px #00000066
```

Single value, a length (the **Y offset**; default blur `8px`, default color
`rgba(0,0,0,0.15)`):

```
sh=1rem           # box-shadow: 0 1rem 8px rgba(0,0,0,0.15)
sh=8px            # box-shadow: 0 8px 8px rgba(0,0,0,0.15)
```

Compact list, when you want full control. Separate values with a pipe `|`; the
arguments follow CSS `box-shadow` order:

```
offset-x  offset-y  blur-radius  spread-radius  color
```

```
sh=0|2px|4px|rgba(0,0,0,0.3)      # box-shadow: 0 2px 4px rgba(0,0,0,0.3)
sh=2px|2px|6px|2px|rgb(0,0,0)     # box-shadow: 2px 2px 6px 2px rgb(0,0,0)
sh=0|0|0|2px|rgb(0,0,0)           # box-shadow: 0 0 0 2px rgb(0,0,0)  (ring)
sh=5px|4px|16px|1px|orange-13     # palette color works in the list
sh=-4|10px|8px|3px|slate-12       # bare numbers get px: -4px ...
sh=none                           # box-shadow: none
```

How the form is chosen: a palette key, a `#` hex or a color function is
color-only; a lone number-with-unit is a length; anything else is a compact
list. In the compact list the last value may be any palette key (e.g.
`orange-13`) or raw color. Bare numbers in the compact list are given a `px` unit
(`-4` -> `-4px`); `0` stays unitless.

Several shadows on one element use `;` as the layer separator (a comma would
clash with `rgb()`/`rgba()` and `|` is already the field separator). Each layer
is parsed like a single shadow and the layers are joined with a comma in the
output:

```
sh=7px|7px|14px|0|#c6cbd0;-7px|-7px|14px|0|#ffffff
# box-shadow: 7px 7px 14px 0 #c6cbd0, -7px -7px 14px 0 #ffffff
```

The same `;` separator works for `t-shadow` and for `bg-gradient`
(multiple gradients stack as background layers).

CSS has no longhands for `box-shadow`, so QuickDesign exposes component
utilities that set one custom property each and re-emit the same composed
shadow. Because every rule writes the same `box-shadow` value, the class order
does not matter:

| Utility | Default |
| :--- | :--- |
| `sh-x=2px` | `0` |
| `sh-y=4px` | `4px` |
| `sh-blur=8px` | `8px` |
| `sh-spread=0` | `0` |
| `sh-color=line` | `rgba(0,0,0,0.15)` |

```python
Class="sh-x=0 sh-y=6px sh-blur=18px sh-color=slate-12"
```

Do not combine these with the `sh=` shorthand on the same element; the
shorthand writes `box-shadow` directly and wins over the composed value.

`t-shadow` has the same component utilities: `t-shadow-x`,
`t-shadow-y`, `t-shadow-blur`, `t-shadow-color`.

## Container

`container=value` builds a centered container. The named tokens `sm md lg ws ul
uw` are max-width sizes that match the breakpoint names and widths.

| Value | Result |
| :--- | :--- |
| `container=100%` | `width:100%`, no cap, centered |
| `container=sm` | `max-width:640px` |
| `container=md` | `max-width:768px` |
| `container=lg` | `max-width:1024px` |
| `container=ws` | `max-width:1280px` |
| `container=ul` | `max-width:1536px` |
| `container=uw` | `max-width:1920px` |
| `container=800px` | `max-width:800px` (raw value also works) |

Every container is centered with `margin-left:auto; margin-right:auto`.

To get a mobile-sized container only at large screens, use a breakpoint prefix
before the container token:

```
lg:container=sm   # @media (min-width:1024px){ .lg\:container\=sm { max-width:640px ... } }
md:container=uw   # a wide container on tablets and up
container=100% md:container=lg   # full width, capped at 1024px from md up
```

## Columns

`col=<n>` is the Bootstrap-style 12-column primitive. It only sets the width
and flex basis — it does **not** turn the element into a flex container:

| Class | Result |
| :--- | :--- |
| `col=2` | `flex:0 0 16.666667%; width:16.666667%; max-width:16.666667%` |
| `col=9` | 9/12 width |
| `col=auto` | `flex:1 1 0%` (fill remaining space) |
| `col=full` | 100% width |

Because it is width-only, normal block children fill the column automatically.
Compose it with `flex=col` only when the column itself must also be a flex
container:

```python
x.aside(Class="col=2 flex=col")
x.ul(Class="flex=col flex-gap=0.25rem")
```

For multi-column text, `t-column` is the `columns` shorthand. Its longhands
are available separately:

| Class | CSS |
| :--- | :--- |
| `t-column=2\|16px` | `columns:2 16px` |
| `t-column-count=2` | `column-count:2` |
| `t-column-width=16px` | `column-width:16px` |

## Flex

`flex=value` builds a flex row or column. Two families:

- Rows: `row`, or `row-<x>-<y>`.
- Columns: `col`, or `col-<x>-<y>`.

Both defaults are `start-start`. Column width is not part of `flex=`; use the
separate `col=<n>` primitive when you need a 12-column width.

Axis order (project convention, deliberately different from Bootstrap and from
CSS `flex`): the first token aligns the X axis, the second token aligns the Y
axis.

For a row, X is the main axis:

- X tokens: `start` `center` `end` `between` `around` `evenly`
  -> `justify-content`.
- Y tokens: `start` `center` `end` -> `align-items`.

For a column, Y is the main axis, but the first token still means X:

- X tokens: `start` `center` `end` -> `align-items`.
- Y tokens: `start` `center` `end` `between` `around` `evenly`
  -> `justify-content`.

Rows:

| Value | X | Y |
| :--- | :--- | :--- |
| `flex=row` | start | start |
| `flex=row-start-start` | start | start |
| `flex=row-center-center` | center | center |
| `flex=row-center-end` | center | end |
| `flex=row-between-center` | between | center |
| `flex=row-evenly-end` | evenly | end |

Columns:

| Value | X | Y |
| :--- | :--- | :--- |
| `flex=col` | start | start |
| `flex=col-start-start` | start | start |
| `flex=col-center-between` | center | between |
| `flex=col-start-end` | start | end |
| `flex=col-center-center` | center | center |
| `flex=col-end-evenly` | end | evenly |

Row and column presets include `flex-wrap:wrap` and set
`align-content:flex-start`, so wrapped lines stay packed at the start instead
of stretching across a fixed height. Override with `flex-content=...` when
needed.

For a fixed 12-column width, compose the primitive with the flex container:

```python
x.div(Class="col=6 flex=col-start-start")
```

Invalid combinations return nothing, matching the source grids: for a row the
Y token only accepts `start/center/end`, and for a column the X token only
accepts `start/center/end`.

### Stretching a child to the parent height

`flex=row` defaults to `align-items:flex-start`, so children keep their own
height. To make one child fill the row's height (for example, a column that
should match its taller sibling), add `flex-self=stretch` to that child:

```python
with x.div(Class="flex=row"):
    with x.div(Class="col=6 flex=col-center-center p=4rem"):
        ...
    with x.div(Class="col=6 flex=col-center-center flex-self=stretch"):
        x.img(src="/static/logo.png", Class="w=400px")
```

`flex-self=stretch` maps to `align-self:stretch`, which fills the flex line's
cross size without touching the parent or the sibling.

Do not use `h=100%` for this. Percentage height resolves against a definite
parent height; here the row's height is `auto` (driven by the tallest child),
so `h=100%` collapses to `auto`. `align-self:stretch` is flex-native and needs
no definite parent height.

### Flex properties

`flex=` covers the common layout presets. For everything else use these
individual utilities. Values may be raw CSS or the short tokens below.

| Utility | CSS property | Example |
| :--- | :--- | :--- |
| `flex-short` | `flex` | `flex-short=1\|1\|auto` |
| `flex-grow` | `flex-grow` | `flex-grow=1` |
| `flex-shrink` | `flex-shrink` | `flex-shrink=0` |
| `flex-basis` | `flex-basis` | `flex-basis=240px` |
| `flex-order` | `order` | `flex-order=-1` |
| `flex-self` | `align-self` | `flex-self=center` |
| `flex-content` | `align-content` | `flex-content=between` |
| `flex-justify` | `justify-content` | `flex-justify=between` |
| `flex-items` | `align-items` | `flex-items=center` |
| `flex-dir` | `flex-direction` | `flex-dir=row-reverse` |
| `flex-wrap` | `flex-wrap` | `flex-wrap=nowrap` |
| `flex-flow` | `flex-flow` | `flex-flow=row\|nowrap` |
| `flex-gap` | `gap` | `flex-gap=12px` |
| `flex-gap-x` | `column-gap` | `flex-gap-x=12px` |
| `flex-gap-y` | `row-gap` | `flex-gap-y=8px` |

Token aliases:

- `flex-dir`: `row` `col` `row-reverse` `col-reverse` (also `column` /
  `column-reverse`).
- `flex-wrap`: `wrap` `nowrap` `reverse` (or `wrap-reverse`).
- `flex-justify` / `flex-content`: `start` `center` `end` `between` `around`
  `evenly` (plus `stretch` for `flex-content`).
- `flex-items` / `flex-self`: `start` `center` `end` `stretch` `baseline`.
- `flex-flow` takes `dir|wrap`, e.g. `col|reverse`.

## Grid

Same style as flex: a `grid=` preset for common layouts plus `grid-*`
properties. The preset is a base layer, so `grid-cols=` and friends override it.

| Preset | Result |
| :--- | :--- |
| `grid=3` | `display:grid` + three equal columns |
| `grid=2x3` | two columns, three rows |
| `grid=auto-200px` | `repeat(auto-fit,minmax(200px,1fr))` |
| `grid=center` | `display:grid;place-items:center` |

| Utility | CSS property | Example |
| :--- | :--- | :--- |
| `grid-cols` | `grid-template-columns` | `grid-cols=1fr\|2fr\|1fr` |
| `grid-rows` | `grid-template-rows` | `grid-rows=repeat(2,1fr)` |
| `grid-flow` | `grid-auto-flow` | `grid-flow=col-dense` |
| `grid-auto-cols` | `grid-auto-columns` | `grid-auto-cols=120px` |
| `grid-auto-rows` | `grid-auto-rows` | `grid-auto-rows=80px` |
| `grid-gap` | `gap` | `grid-gap=16px` |
| `grid-gap-x` | `column-gap` | `grid-gap-x=12px` |
| `grid-gap-y` | `row-gap` | `grid-gap-y=8px` |
| `grid-justify` | `justify-content` | `grid-justify=between` |
| `grid-content` | `align-content` | `grid-content=center` |
| `grid-items` | `align-items` | `grid-items=center` |
| `grid-self` | `align-self` | `grid-self=end` |
| `grid-justify-items` | `justify-items` | `grid-justify-items=start` |
| `grid-justify-self` | `justify-self` | `grid-justify-self=center` |
| `grid-col` | `grid-column` | `grid-col=2` or `grid-col=1/3` |
| `grid-row` | `grid-row` | `grid-row=2` |
| `grid-area` | `grid-area` | `grid-area=header` |

Token aliases:

- `grid-flow`: `row` `col` `dense` `row-dense` `col-dense`.
- `grid-justify` / `grid-content`: `start` `center` `end` `between` `around`
  `evenly` `stretch`.
- `grid-items` / `grid-self` / `grid-justify-items` / `grid-justify-self`:
  `start` `center` `end` `stretch`.
- `grid-col` / `grid-row`: a bare number means `span n / span n`; raw line
  values like `1/3` pass through.
- `grid-cols` / `grid-rows`: `|` becomes a space, so `1fr|2fr|1fr` works.

```python
x.div(Class="grid=2x3 grid-gap=16px")
x.div(Class="grid-cols=240px|1fr grid-gap=12px")
x.div(Class="grid=3")
x.div(Class="grid-col=2 grid-row=1")
```

## Typography

All typography utilities share the `t-*` prefix. `fs` and `lh` were removed;
use `t-size` and `t-leading`.

| Utility | CSS property | Example |
| :--- | :--- | :--- |
| `t` | shorthand: size / color / weight / style / line-height / family | `t=18px\|slate-20\|600` |
| `t-font` | `font-family` | `t-font=Vazirmatn` |
| `t-size` | `font-size` | `t-size=18px` |
| `t-weight` | `font-weight` | `t-weight=600` |
| `t-style` | `font-style` | `t-style=italic` |
| `t-variant` | `font-variant` | `t-variant=small-caps` |
| `t-stretch` | `font-stretch` | `t-stretch=condensed` |
| `t-leading` | `line-height` | `t-leading=1.8` |

Inside the `t=` shorthand each `|` part is classified automatically:
a palette/hex/rgb value is `color`, a length (`18px`, `1.2rem`) is `font-size`,
a bare number is `line-height` (`t=1.5`) unless it is a valid weight
(`100`–`900` step 100, e.g. `t=700`), weight keywords (`bold`, `light`, …)
are `font-weight`, `italic`/`oblique` are `font-style`, and anything else is
`font-family`.

Because class tokens are whitespace-separated, a multi-word family name uses
`_` for spaces, and `;` separates fallback families:

```python
x.bodyTag.attribute["class"] = "t-font=DejaVu_Sans;sans-serif"
# font-family:DejaVu Sans, sans-serif;
```

To load a font file from disk, declare it with `font-face` (family, path,
optional weight and style) and then reference the family with `t-font`:

```python
x.bodyTag.attribute["class"] = (
    "font-face=Vazirmatn|/static/fonts/Vazirmatn.woff2;"
    "t-font=Vazirmatn"
)
# @font-face{font-family:Vazirmatn;src:url("/static/fonts/Vazirmatn.woff2");font-display:swap;}
```

`font-face=Family|/path.woff2|700|italic` also accepts optional weight and
style.

| `t-tracking` | `letter-spacing` | `t-tracking=0.5px` |
| `t-word-spacing` | `word-spacing` | `t-word-spacing=2px` |
| `t-align` | `text-align` + `vertical-align` | `t-align=center` |
| `t-align-x` | `text-align` | `t-align-x=center` |
| `t-align-y` | `vertical-align` | `t-align-y=top` |
| `t-align-last` | `text-align-last` | `t-align-last=justify` |
| `t-valign` | `vertical-align` | `t-valign=center` |
| `t-indent` | `text-indent` | `t-indent=2rem` |
| `t-transform` | `text-transform` | `t-transform=uppercase` |
| `t-decoration` | shorthand: line / style / color / thickness | `t-decoration=underline\|dashed\|teal-6\|2px` |
| `t-decoration-line` | `text-decoration-line` | `t-decoration-line=underline` |
| `t-decoration-style` | `text-decoration-style` | `t-decoration-style=dashed` |
| `t-decoration-color` | `text-decoration-color` | `t-decoration-color=teal-6` |
| `t-decoration-thickness` | `text-decoration-thickness` | `t-decoration-thickness=2px` |
| `t-underline` | underline line + position / color / offset | `t-underline=under\|teal-6\|3px` |
| `t-underline-position` | `text-underline-position` | `t-underline-position=under` |
| `t-underline-color` | `text-decoration-color` | `t-underline-color=red-5` |
| `t-underline-offset` | `text-underline-offset` | `t-underline-offset=3px` |
| `t-overflow` | `text-overflow` | `t-overflow=ellipsis` |
| `t-white-space` | `white-space` | `t-white-space=nowrap` |
| `t-break` | `word-break` | `t-break=break-all` |
| `t-wrap` | `text-wrap` | `t-wrap=balance` |
| `t-overflow-wrap` | `overflow-wrap` | `t-overflow-wrap=anywhere` |
| `t-hyphens` | `hyphens` | `t-hyphens=auto` |
| `t-dir` | `direction` | `t-dir=rtl` |
| `t-bidi` | `unicode-bidi` | `t-bidi=isolate` |
| `t-writing` | `writing-mode` | `t-writing=vertical-rl` |
| `t-color` | `color` | `t-color=navy` |
| `t-shadow` | `text-shadow` | `t-shadow=1px\|1px\|2px\|slate-12` |
| `t-shadow-x/y/blur/color` | `text-shadow` components | `t-shadow-blur=4px` |
| `t-rendering` | `text-rendering` | `t-rendering=optimizeLegibility` |
| `t-feature` | `font-feature-settings` | `t-feature="ss01"` |
| `t-tab` | `tab-size` | `t-tab=4` |
| `t-truncate` | ellipsis truncation | `t-truncate=1` |
| `t-clamp` | line clamp | `t-clamp=2` |
| `t-selection` | `::selection` color | `t-selection=blue-5` |
| `t-numeric` | `font-variant-numeric` | `t-numeric=tabular-nums` |
| `t-column` | `columns` | `t-column=2\|16px` |
| `t-orient` | `text-orientation` | `t-orient=upright` |
| `placeholder` | `::placeholder` color/size | `placeholder=pink-10\|1rem` |

`t-align` takes `x-y` in fixed order: X first, then Y (like flex):

```
t-align=center            # text-align:center
t-align=start-top         # text-align:start; vertical-align:top
t-align=end-bottom        # text-align:end; vertical-align:bottom
t-align=center-center     # text-align:center; vertical-align:middle
```

X tokens: `start` `end` `left` `right` `center`. Y tokens: `top` `center`
`bottom` (`center`→`middle`). A single token sets only its own axis; any other
value (e.g. `justify`) is passed straight to `text-align`.

Compact shorthands use `|` and are order-independent:

```python
x.p("متن", Class="t=18px|slate-20|600")
x.a("لینک", Class="t-decoration=underline|dashed|teal-6|2px")
x.a("لینک", Class="t-underline=under|teal-6|3px")
```

## Display

`d=value` sets `display`. Common values: `block` `inline` `inline-block`
`flex` `inline-flex` `grid` `inline-grid` `none` `contents` `table`
`table-row` `table-cell`.

```python
x.div(Class="d=flex flex-dir=col flex-gap-y=8px")
x.div(Class="d=inline-flex flex-items=center flex-justify=between")
```

## Layout & box

| Utility | CSS property | Example |
| :--- | :--- | :--- |
| `pos` | `position` | `pos=sticky` |
| `z` | `z-index` | `z=10` |
| `overflow` / `overflow-x` / `overflow-y` | `overflow*` | `overflow=hidden` |
| `inset` | `inset` | `inset=0` یا `inset=0\|0\|0\|0` |
| `inset-x` / `inset-y` | `left/right` or `top/bottom` | `inset-x=0` |
| `visible` | `visibility` | `visible=hidden` |
| `aspect` | `aspect-ratio` | `aspect=16/9` |
| `float` / `clear` | `float` / `clear` | `float=left` |
| `clip` | `clip-path` | `clip=circle-50%` |
| `blend` | `mix-blend-mode` | `blend=multiply` |
| `isolate` | `isolation` | `isolate=1` |
| `object` | `object-fit` + `object-position` | `object=cover-center-30%` |
| `object-fit` | `object-fit` | `object-fit=cover` |
| `object-pos` | `object-position` | `object-pos=center` |
| `circle` | fixed circle with centered content | `circle=3rem` |
| `reader` | visually hidden / visible | `reader=screen-only` |

`d=flow-root` works like any other display value.

`reader=screen-only` hides content visually but keeps it for screen readers
(the classic "sr-only" pattern). `reader=visible` undoes it.

```python
x.div(Class="pos=relative z=10 overflow=hidden")
x.div(Class="inset=0")                 # inset:0
x.div(Class="inset=0|0|0|0")           # inset:0 0 0 0
x.div(Class="inset-x=0")               # left:0;right:0
x.img(Class="aspect=16/9 object=cover-center-30%")
x.img(Class="circle=3rem object=cover")
x.button("+", Class="btn=blue-8 circle=3rem")
x.div(Class="clip=circle-50%")
x.div(Class="clip=polygon|0|0|100%|0|100%|80%|0|100%")
x.div(Class="clip=inset-0|round|12px")
```

`clip` accepts both dash and pipe forms:

```
clip=polygon-0-0-100%-0-100%-80%-0-100%
clip=polygon|0|0|100%|0|100%|80%|0|100%
clip=circle-50%
clip=inset-0|round|12px
```

`circle=<length>` sets `width` and `height` to the same value, adds
`aspect-ratio:1/1`, `border-radius:50%`, `overflow:hidden`, and centers the
content on both axes with `display:inline-flex`. It works on `div`, `button`,
`img` and any other element. `circle=auto` only applies the aspect ratio and
rounding, so you can size it with `w=` or `h=`.

```python
x.div(Class="circle=4rem bg=blue-4 d=inline-flex")
x.button("A", Class="btn=blue-8 circle=3rem")
x.img(Class="circle=3rem object=cover")
```

## Popups

`popup=<position>` adds a triangle pointer to a container. The triangle
inherits the container's `background-color` and is drawn with a `::before`
pseudo-element, so it works with any `bg=` color.

Positions use QuickEvent-style names:

| Position | Triangle edge |
| :--- | :--- |
| `start-top` / `center-top` / `end-top` | top edge |
| `start-center` / `end-center` | left / right edge |
| `start-bottom` / `center-bottom` / `end-bottom` | bottom edge |

Short forms `top`, `bottom`, `left`, `right` are centered on that edge.
`start-start`, `start-center`, `start-end`, `center-start`, `center-end`,
`end-start`, `end-center`, `end-end` are also accepted.

```python
x.div(Class="popup=center-top bg=surface p=1rem br=0.5rem")
x.div(Class="popup=start-center bg=blue-8 p=1rem br=0.5rem")
x.div(Class="popup=end-bottom bg=surface p=1rem popup-size=1rem popup-offset=1.2rem")
```

`popup-size` sets the triangle size (default `0.6rem`) and `popup-offset`
sets its distance from the corner for corner positions (default `0.75rem`).

## Dividers & rings

| Utility | CSS | Example |
| :--- | :--- | :--- |
| `divide` / `divide-y` | `border-top` between children | `divide=1px\|slate-6` |
| `divide-x` | `border-left` between children | `divide-x=1px\|slate-6` |
| `hr` | horizontal rule (filled block) | `hr=2px\|80%\|blue-6\|solid` |
| `vr` | vertical rule (filled block) | `vr=2px\|60%\|blue-6\|solid` |
| `hr-gradient` | override `hr` color with a gradient | `hr-gradient=linear\|to-right\|blue-6\|pink-6` |
| `vr-gradient` | override `vr` color with a gradient | `vr-gradient=linear\|to-bottom\|blue-6\|pink-6` |
| `hr-shadow` | shadow on the line (same syntax as `sh`) | `hr-shadow=0\|2px\|8px\|rgba(0,0,0,0.25)` |
| `vr-shadow` | shadow on the line (same syntax as `sh`) | `vr-shadow=blue-6` |
| `ring` | `box-shadow` ring | `ring=2px\|blue-5` |
| `ring-width` | ring width | `ring-width=2px` |
| `ring-color` | ring color | `ring-color=blue-5` |

`hr` and `vr` draw a standalone line on a `div` or container. The value is
`thickness|length|color|style`, where `length` is `width` for `hr` and
`height` for `vr`. Parts are detected, so they may be given in any order and
any tail may be omitted. Defaults: thickness `1px`, length `100%`, color
`line`, style `solid`. Style accepts any CSS border style plus the aliases
`dash` (`dashed`) and `dot` (`dotted`).

The default `solid` style is painted as a filled block (`background-color`)
with `border:0`, so it pairs cleanly with `br=` and gradients. Non-solid
styles (`dashed`, `dotted`, …) are drawn with a `border-top`/`border-left`
instead.

```python
x.div(Class="hr=2px|80%|blue-6|solid")     # 2px line, 80% wide
x.div(Class="vr=2px|60%|blue-6|dashed")    # 2px line, 60% tall
x.div(Class="hr=blue-6")                    # 1px solid, full width
```

`hr-gradient` / `vr-gradient` are not part of the shorthand; pair them with
`hr` / `vr` to replace the line color with a gradient (drawn via
`background-image`, so `br=` still rounds the line ends). They use the same
gradient syntax as `bg-gradient`:

```python
x.div(Class="hr=2px|80% hr-gradient=linear|to-right|blue-6|pink-6")
x.div(Class="vr=2px|60% vr-gradient=linear|to-bottom|blue-6|pink-6")
```

`hr-shadow` / `vr-shadow` accept the same values as `sh` (a color, a length or
a `|` compact list) and set `box-shadow` on the line. To round the line ends,
compose `hr`/`vr` with `br=` (it sets `border-radius`; works with both solid
lines and gradients):

```python
x.div(Class="hr=2px|80%|blue-6 br=999px")                   # rounded ends
x.div(Class="hr=2px|80%|blue-6 br=999px hr-shadow=blue-6")  # rounded + shadow
```

`ring` is a layout-safe highlight drawn with `box-shadow` (it does not take
space like a border). It is useful for focus/hover highlights. Since it uses
`box-shadow`, a later `sh` or `ring` class overrides an earlier one.
Use either `ring=` or the `ring-width`/`ring-color` pair, not both.

```python
x.div(Class="divide=1px|slate-6")          # rows separated by a top border
x.div(Class="divide-x=1px|slate-6")        # columns separated by a left border
x.button(Class="ring=2px|blue-5")
x.button(Class="ring-width=2px ring-color=blue-5")
```

## Tables

Two layers live here: low-level table properties, and a table *component* that
you apply to the `<table>` tag only. The component styles `th`, `td` and rows
through descendant selectors, so you never put classes on `tr`/`td`/`th`.

Low-level properties:

| Utility | CSS property | Example |
| :--- | :--- | :--- |
| `table-layout` | `table-layout` | `table-layout=fixed` |
| `border-collapse` | `border-collapse` | `border-collapse=collapse` |
| `border-spacing` | `border-spacing` | `border-spacing=0\|8px` |
| `caption-side` | `caption-side` | `caption-side=bottom` |
| `empty-cells` | `empty-cells` | `empty-cells=hide` |

Component (one class on `<table>`):

| Utility | Effect | Example |
| :--- | :--- | :--- |
| `table=<color>` | base skin: full width, collapsed borders, tinted header, row separators | `table=slate-6` |
| `table-strip=<c1>\|<c2>` | zebra rows; a single color tints odd rows only | `table-strip=blue-3\|teal-3` |
| `table-hover=<color>` | row background on hover | `table-hover=blue-2` |
| `table-border=<color>` | full cell grid on `th`/`td` | `table-border=slate-5` |
| `table-size=sm\|md\|lg` | padding + font scale | `table-size=sm` |

```python
x.table(Class="table=slate-6 table-strip=blue-3|teal-3 table-hover=blue-2")
```

The component emits descendant rules from the single table class, e.g.
`table-strip=blue-3|teal-3` produces:

```css
.table-strip\=blue-3\|teal-3 tbody tr:nth-child(odd){background-color:...}
.table-strip\=blue-3\|teal-3 tbody tr:nth-child(even){background-color:...}
```

`table-strip` and `table-hover` have equal selector specificity, so write
`table-hover` after `table-strip` (in the `Class` value) to let hover win.

The base component sets `overflow:hidden`, so `br=1rem` on the same
`<table>` actually clips the header and row backgrounds into rounded corners.
`w=50%` also works: utilities are emitted after the component base, so they
override its default `width:100%`.

## Gradients

Syntax: `type|direction|stop:color|color|...`. `|` separates arguments, the
type comes first, direction is optional, and each color may carry an optional
`stop:` prefix. At least two colors are required.

| Utility | CSS | Example |
| :--- | :--- | :--- |
| `bg-gradient` | `background-image` | `bg-gradient=linear\|to-right\|teal-4\|teal-12` |
| `t-gradient` | `background-image` + `background-clip:text` | `t-gradient=linear\|to-right\|teal-4\|teal-12` |
| `border-gradient` | `background-clip:border-area` ring (+ fallback) | `border-gradient=3px\|linear\|to-right\|teal-4\|teal-12` |

Types: `linear` `radial` `conic` `repeat-linear` `repeat-radial`
`repeat-conic`.

Direction is any token that is not a color or `stop:color`; dashes become
spaces:

- linear: `to-right` `to-bottom-left` `45deg`
- radial: `circle` `ellipse` `at-center`
- conic: `from-45deg` `at-center`

```python
x.div(Class="bg-gradient=linear|to-right|teal-4|teal-12")
x.div(Class="bg-gradient=linear|45deg|0%:teal-4|100%:teal-12")
x.div(Class="bg-gradient=radial|circle|at-center|orange-3|orange-13")
x.div(Class="bg-gradient=conic|from-45deg|at-center|red-5|yellow-5|blue-5")
x.h1("Title", Class="t-gradient=linear|to-right|teal-4|teal-12")
x.div(Class="border-gradient=3px|linear|to-right|teal-4|teal-12 br=16px")
```

`border-gradient` respects `border-radius` and works on transparent surfaces.
The optional leading length sets the ring width (default `2px`). It uses
`background-clip: border-area` on the element itself (no pseudo-element, so it
never collides with your own `::before`/`::after`). Browsers without
`border-area` get a masked `::before` fallback through `@supports`, so the ring
still renders everywhere.

`bg-gradient`, `bg-img`/`bg-img-url` and `border-gradient` all compose on one
element. Each writes its layer to a CSS variable (`--qd-gradient`,
`--qd-image`, `--qd-border`) and every one of them emits the same three-layer
`background-image` with `background-clip: border-area, border-box, border-box`.
So the border ring, the background image and the background gradient stack
correctly and class order does not matter.

`t-gradient` sets `color:transparent` plus `background-clip:text`. A later
`t-color` overrides it back to solid text (predictable "later wins"), so put
`t-gradient` last when both are used.

`outline-gradient`, `sh-gradient` and `t-shadow-gradient` are not
supported because CSS has no native gradient color for those properties. Use
`border-gradient` instead of an outline gradient.

## Interaction

| Utility | CSS property | Example |
| :--- | :--- | :--- |
| `t-select` | `user-select` | `t-select=none` |
| `cursor` | `cursor` | `cursor=pointer` |
| `opacity` | `opacity` | `opacity=0.6` |
| `pointer` | `pointer-events` | `pointer=none` |
| `zoom` | `zoom` | `zoom=1.1` |
| `transition` | `transition` | `transition=fast` |

### `zoom` (real size change)

`zoom` changes the element's **actual layout size**: unlike `scale`, which
only scales the visual rendering and leaves the surrounding layout untouched,
`zoom` makes the element take up more or less space. Use `zoom` when you want
the layout to reflow around the resized element (for example, to shrink a
whole card or a form), and `scale` when you only want a visual effect.

Accepted values are a bare number (`zoom=1.1` → `zoom:1.1`) or a percentage
(`zoom=90%` → `zoom:90%`). It works with variants too:

```python
x.div(Class="zoom=1.1")
x.div(Class="zoom=90%")
x.div(Class="hover:zoom=1.05")
```

`zoom` also participates in `response-scale` (bare numbers are left as-is,
percentages are untouched).

**Browser support:**

| Browser | Supported from |
| :--- | :--- |
| Chrome | 1 |
| Edge (Chromium) | 79 |
| Safari | 3.1 (prefixed `-webkit-zoom` in old versions; unprefixed in modern versions) |
| Firefox | 126 (May 2024) |
| Opera | 15 (Chromium) |
| Internet Explorer | 5.5 |

`zoom` is now standardized in the CSS Viewport Module Level 1, but older
Firefox versions (before 126) ignore it completely. If you need visual
scaling on those browsers, use `scale` instead.

`transition` has presets and a custom form. Presets:

`none`, `fast` (150ms), `normal` (200ms), `slow` (300ms), `all`,
`colors` (color, background-color, border-color, box-shadow), `transform`,
`shadow`, `opacity`.

Custom form is `property|duration|easing|delay` (duration/easing/delay may be
omitted). Several transitions are separated with `;`. QuickDesign aliases
`bg`, `t`, `sh`, `br` map to `background-color`, `color`, `box-shadow`,
`border-radius`. The group names `colors` and `transform` expand in custom
form too: `transition=colors|1s|ease` animates color, background-color,
border-color and box-shadow; `transition=transform|1s|ease` animates
transform, scale, rotate and translate.

```python
x.button(Class="btn=blue-8 transition=fast")
x.div(Class="bg=surface transition=bg|0.2s|ease-out")
x.div(Class="transition=transform|300ms|cubic-bezier(0.4,0,0.2,1)|50ms")
x.div(Class="transition=bg|0.2s|ease;transform|0.3s|ease-out")
```

`t-select` values: `none` `text` `all` `auto` `contain`.

## Transforms

| Utility | CSS property | Example |
| :--- | :--- | :--- |
| `rotate` | `rotate` | `rotate=45` → `45deg` |
| `rotate-x` | `rotate: 1 0 0` | `rotate-x=45` |
| `rotate-y` | `rotate: 0 1 0` | `rotate-y=45` |
| `rotate-z` | `rotate: 0 0 1` | `rotate-z=45` |
| `perspective` | `perspective` | `perspective=500px` |
| `scale` | `scale` | `scale=1.2` یا `scale=1.2\|0.8` |
| `translate` | `translate` | `translate=10px\|20px` |
| `skew` | `transform: skew()` | `skew=10\|5` → `skew(10deg, 5deg)` |
| `origin` | `transform-origin` | `origin=center` |

Bare numbers in `rotate` and `skew` get a `deg` unit. `rotate`, `scale` and
`translate` use the independent CSS properties, so they compose with each
other and with `skew`. Do not stack two separate `skew` utilities; use the
compact `skew=x|y` form instead.

`rotate` also accepts a shorthand: `rotate=axis|angle` where axis is `x`, `y`
or `z`, or a full vector `rotate=x|y|z|angle`.

```
rotate=x|45      # rotate: 1 0 0 45deg
rotate=y|45      # rotate: 0 1 0 45deg
rotate=z|45      # rotate: 0 0 1 45deg
rotate=1|0|0|45  # rotate: 1 0 0 45deg
```

Put `perspective` on the parent so 3D rotations are visible:

```python
x.div(Class="perspective=500px")
x.div(Class="rotate-y=45")
```

```python
x.div(Class="rotate=45 scale=1.2|0.8 translate=10px|20px origin=center")
```

## Lists

| Utility | CSS property | Example |
| :--- | :--- | :--- |
| `list` | `list-style` shorthand | `list=disc\|inside\|/static/icon.png` |
| `list-type` | `list-style-type` | `list-type=square` |
| `list-img` | `list-style-image` | `list-img=/static/icon.png` |
| `list-position` | `list-style-position` | `list-position=inside` |

`list` is order-independent: `inside`/`outside` becomes position, a path or
`url(...)` becomes image, and anything else becomes type. `list-img` wraps a
bare path in `url(...)` automatically.

## Background image

| Utility | CSS property | Example |
| :--- | :--- | :--- |
| `bg-img` | `background-image` (alias) | `bg-img=/static/back.png` |
| `bg-img-url` | `background-image` | `bg-img-url=/static/back.png` |
| `bg-img-size` | `background-size` | `bg-img-size=cover` |
| `bg-img-pos` | `background-position` | `bg-img-pos=center` |
| `bg-img-repeat` | `background-repeat` | `bg-img-repeat=no-repeat` |
| `bg-img-attach` | `background-attachment` | `bg-img-attach=fixed` |
| `bg-img-clip` | `background-clip` | `bg-img-clip=text` |
| `bg-origin` | `background-origin` | `bg-origin=border-box` |

`bg-img-url` wraps a bare path in `url(...)`; an existing `url(...)` or `none`
is kept as-is. `bg=` stays a color utility.

```python
x.div(Class="bg-img-url=/static/back.png bg-img-size=cover bg-img-pos=center bg-img-repeat=no-repeat")
```

## Filters

Write each filter as `name-value`, separated by `|`. Dashes in the value become
spaces, so `drop-shadow` works too.

| Utility | CSS property | Example |
| :--- | :--- | :--- |
| `filter` | `filter` | `filter=blur-4px\|grayscale-50%` |
| `backdrop-filter` | `backdrop-filter` | `backdrop-filter=blur-8px` |

```python
x.div(Class="filter=blur-4px|grayscale-50%|brightness-1.2")
x.div(Class="backdrop-filter=blur-8px|saturate-1.5")
x.div(Class="filter=drop-shadow-2px-2px-4px-black")
x.div(Class="filter=drop-shadow-2px-2px-4px-rgba(0,0,0,0.3)")
x.div(Class="filter=drop-shadow-2px-2px-4px-#00000066")
x.div(Class="filter=none")
```

Raw function form is also accepted: `filter=blur(4px)|grayscale(50%)`.
`drop-shadow` takes `x-y-blur-color`, and the color may be a palette key, a
hex value, or `rgba(...)` (parentheses/commas are fine inside the token).

Negative values use a double dash (`--` = separator + minus):

```
filter=hue-rotate-90deg  # hue-rotate(90deg)
filter=hue-rotate--45    # hue-rotate(-45deg)
filter=brightness--0.5 # brightness(-0.5)
filter=drop-shadow-2px--2px-4px-black  # drop-shadow(2px -2px 4px black)
```

## Masks & SVG icons

An `<img src="...svg">` cannot be recolored with CSS: the SVG is a separate
document. Use `svg-url` instead, which paints the SVG as a CSS mask over a
`currentColor` background, so the icon inherits `color` (and `t-color`,
`hover:t-color`, ...).

| Utility | CSS | Example |
| :--- | :--- | :--- |
| `mask` | `mask-image` (+ webkit), `no-repeat`, `center`, `contain` | `mask=/static/icon/home.svg` |
| `svg-url` | `mask` + `background-color:currentColor` + `inline-block` + `1em` size | `svg-url=/static/icon/home.svg` |
| `svg-color` | like `svg-url`, accepts a URL, `var(...)`, or `*` for `var(--svg-url)` | `svg-color=*` |
| `svg-w` | `width` | `svg-w=24px` |
| `svg-h` | `height` | `svg-h=24px` |
| `svg-size` | `width` + `height` | `svg-size=24px&24px` or `svg-size=1rem` |
| `svg-fill` / `svg-stroke` | `background-color` (mask tint) | `svg-fill=blue-6` |

`svg-fill` and `svg-stroke` both tint the masked icon (a mask has one color);
use whichever matches the icon style.
For an inline `<svg>` element, use the plain `fill=` / `stroke=` utilities.

```python
# Icon inside a link; color inherits from the link and changes on hover.
with x.a(href="/", Class="flex=row-center-center gap=0.5rem t-color=blue-14 hover:t-color=blue-6"):
    x.span(Class="svg-url=/static/icon/home-40.svg svg-size=30px&30px")
    x.span("Home")
```

`svg-size` accepts a single length (sets both width and height) or two lengths
separated by `&` or `|`. `svg-url` defaults to `1em` so the icon follows the
font size until overridden by `svg-w`/`svg-h`.

`svg-color` is the dynamic-friendly form. Use `svg-color=*` (or `1`) and set
the URL through the `--svg-url` custom property, which can be built with an
f-string because it lives in `style`, not in `Class`:

```python
x.span(
    Class="svg-color=* svg-size=30px t-color=red",
    style=f"--svg-url:url('/static/icon/{i[2]}')",
)
```

You can also pass a URL directly (`svg-color=/static/icon/home.svg`) or a
custom variable (`svg-color=var(--icon)` with `style=f"--icon:url(...)"`).

## Inheritance

`inherit` and `no-inherit` set CSS properties to `inherit` and `initial`
respectively. The value is a `|`-separated list of utility names (their CSS
properties are looked up from the registry), or `*`/`all` for every
*inheritable* property.

| Class | Result |
| :--- | :--- |
| `inherit=*` / `inherit=all` | `font:inherit; color:inherit; ...` |
| `no-inherit=*` / `no-inherit=all` | `font:initial; color:initial; ...` |
| `inherit=t-color\|bg\|m\|sh\|border` | `color`, `background-color`, `margin`, `box-shadow`, `border` all `inherit` |
| `no-inherit=bg\|m` | `background-color:initial;margin:initial` |

```python
x.div(Class="inherit=t-color|bg")
x.div(Class="no-inherit=sh|border")
```

`*`/`all` deliberately targets only typographic inheritable properties (font,
color, line-height, t-*, visibility, cursor, ...). It does **not** use
`all:initial`, so layout properties such as `display`, `width` and `position`
are preserved — an `h1` stays block-level instead of collapsing to inline.
Direction (`rtl`/`ltr`) is also preserved.

## Components

Components generate several rules at once (base, hover, active, focus and
disabled). They are meant to be used on `<button>` or `<a>`.

### Button

```python
x.button("Save", Class="btn=red-14")
x.a("Link", Class="btn=blue-8")
```

Button sizing is controlled by `btn-size=<length>` (default `1rem`). Padding,
gap and radius use `em`, so changing the font size scales the whole button:

```python
x.button("Normal", Class="btn=blue-8")              # 1rem
x.button("Large", Class="btn=blue-8 btn-size=1.2rem")
x.button("Compact", Class="btn=blue-8 btn-size=14px")
```

`btn=<color>` accepts a palette key (`red-14`, `blue-8`, `slate-2`) or any raw
CSS color (`#7c3aed`). It generates:

- base: inline-flex layout, padding, radius, border, font, cursor, transition,
  background, contrast text color and a soft shadow
- `:hover`: darker background and stronger shadow (no movement)
- `:active`: pressed state
- `:focus-visible`: colored outline ring
- `:disabled`: dimmed, `not-allowed` cursor

For palette keys with a step, hover/active use darker steps (`+2`, `+4`). For
raw colors, `color-mix()` darkens them. Text color is chosen automatically
(`#fff` or `#111`) from the background luminance.

```python
x.button("Delete", Class="btn=red-14")
x.button("Cancel", Class="btn=slate-2")
x.button("Disabled", Class="btn=blue-8", disabled=True)
```

### Glass button

`btn-glass=<color>` keeps the normal button skeleton (padding, radius, shadow,
focus, disabled) and only changes the background. The border uses the chosen
color and the text uses the theme foreground.

`btn-glass` with no number has a transparent background and no blur. Add a
level `1`–`10` for a frosted background: `btn-glass-<level>=<color>`. The level
raises the blur (`level * 0.35px`) and saturation (`100% + level * 10%`), while a
very light tint of the chosen color is applied to the background.

```python
x.button("Outline glass", Class="btn-glass=blue-4")      # no background, no blur
x.button("Glass", Class="btn-glass-5=blue-4")            # blur(1.75px)
x.button("Heavy glass", Class="btn-glass-10=blue-4")     # blur(3.5px)
```

On hover the background gets a light tint of the chosen color and the text
switches to that color. It also uses `text-decoration:none`, so it works on
`<a>` without an underline.

### Neumorphic button

`btn-neu=<1..10>` draws a raised (convex) button and `btn-neu-inset=<1..10>`
draws an inset (concave) one. The
value may also be any CSS length (for example `btn-neu=1rem`); a number `1..10`
is treated as that many `px`. The distance controls the shadow size
(`offset = distance`, `blur = distance * 2`).

The background is transparent so the parent surface shows through; the button
is defined by its shadow and highlight. Shadow colors come from the theme
tokens `neu-shadow` and `neu-highlight`, so light and dark themes
(`data-theme="dark"`) switch automatically. On hover the shadows compress; on
press the raised variant becomes inset. There is no movement transform.

```python
x.button("Raised", Class="btn-neu=3")
x.button("Inset", Class="btn-neu-inset=3")
x.button("Rem", Class="btn-neu=1rem")
x.button("Soft", Class="btn-neu=1")
x.button("Deep", Class="btn-neu=10")
```

### Surface components (`neu` / `glass`)

For cards, sections and containers, use `neu=<1..10>` (neumorphic) and
`glass=<1..10>` (glassmorphic). Both are skins: they set border radius,
background, shadow/backdrop-filter and transition, but no padding or layout.
Utilities such as `p=...`, `br=...` and `bg=...` override their defaults.

`neu` uses the same shadow tokens as `btn-neu`, keeps the background
transparent, and accepts a number `1..10` or any CSS length. `neu-inset` draws
the concave variant.

```python
x.div(Class="neu=3 p=1.5rem")
x.div(Class="neu-inset=2 p=1.5rem")
```

`glass` uses a translucent surface token, a soft border and a backdrop blur
that grows with the level (`level * 0.35px`, saturation `100% + level * 10%`).
It adapts to light/dark themes through `--qd-surface` and `--qd-line`.

```python
x.div(Class="glass=5 p=1.5rem")
```

### Form controls

Form controls share the button design language: colored border (where
applicable), a small shadow, a tinted focus ring and `em`-based sizing. The
value is the accent color (palette key or raw color).

| Utility | Element | Example |
| :--- | :--- | :--- |
| `input-text` | `<input type="text">` | `input-text=pink-10` |
| `input-area` | `<textarea>` | `input-area=pink-10` |
| `input-select` | `<select>` | `input-select=pink-10` |
| `input-check` | `<input type="checkbox">` | `input-check=pink-10` |
| `input-radio` | `<input type="radio">` | `input-radio=pink-10` |
| `input-switch` | `<input type="checkbox">` | `input-switch=pink-10` |
| `input-range` | `<input type="range">` | `input-range=pink-10` |
| `input-file` | `<input type="file">` | `input-file=pink-10` |
| `input-color` | `<input type="color">` | `input-color=pink-10` |

All of them are sized with `input-<kind>-size=<length>` (default `1rem`).
Padding, radius and toggle dimensions use `em`, so changing the size scales the
whole control:

```python
x.input(type="text", Class="input-text=pink-10")
x.input(type="text", Class="input-text=pink-10 input-text-size=1.2rem")
x.input(type="text", Class="input-text=pink-10 input-text-size=14px")
```

```python
x.input(type="checkbox", Class="input-check=pink-10")
x.input(type="radio", Class="input-radio=pink-10")
x.input(type="checkbox", Class="input-switch=pink-10")
x.input(type="range", Class="input-range=pink-10")
x.textarea(Class="input-area=pink-10")
x.select(Class="input-select=pink-10")
x.input(type="file", Class="input-file=pink-10")
x.input(type="color", Class="input-color=pink-10")
```

Every control also has glass and neumorphic variants, mirroring the buttons:

| Variant | Example |
| :--- | :--- |
| `input-<kind>-glass=<color>` | transparent background, colored border, no blur |
| `input-<kind>-glass-1` … `-10=<color>` | frosted tint + blur levels |
| `input-<kind>-neu=<1..10 or length>` | raised neumorphic |
| `input-<kind>-neu-inset=...` | inset neumorphic |

```python
x.input(Class="input-text-glass-5=pink")
x.input(Class="input-text-neu=1rem")
x.select(Class="input-select-neu-inset=3")
x.input(type="radio", Class="input-radio-neu=3")
x.input(type="checkbox", Class="input-check-neu=3")
x.input(type="checkbox", Class="input-switch-neu=3")
x.textarea(Class="input-area-glass=pink")
```

Text-like controls get a tinted `:focus` ring plus the small shadow,
placeholder styling and disabled state. For neumorphic controls, a raised
control becomes inset on focus and an inset control gets stronger shadows.
Check/radio/switch use `appearance:none` with a custom checkmark/dot/knob.
In neumorphic mode, checking a checkbox, radio or switch does not add color:
it swaps the shadow between raised and inset (a raised control becomes inset
when checked, and an inset control becomes raised), while the switch knob still
slides. Radio/checkbox/switch are sized with `input-<kind>-size=<length>` just
like the text input (e.g. `input-radio-size=1rem`), which scales their `em`
dimensions. Select styles its dropdown container, options and option groups
(`::picker(select)`, `option`, `option:hover`, `option:checked`, `optgroup`) with the accent
color. In glass mode the picker keeps a translucent tinted background and
backdrop blur; in neumorphic mode it uses the theme surface with an inset
shadow. Range styles the thumb
for WebKit and Firefox. File styles `::file-selector-button`. In neumorphic
mode the range thumb uses the theme surface with the neu shadow instead of the
accent color, and the file button is an inset neu button.

## Examples

```python
# page shell, wider from md up
x.div(Class="container=100% md:container=lg p=20px")

# header row, spaced, vertically centered
x.div(Class="flex=row-between-center gap=12px")

# two half columns in a row
x.div(Class="flex=row gap=16px")
x.div(Class="col=6 flex=col-start-start bg=slate-1 p=16px br=10px")
x.div(Class="col=6 flex=col-center-end bg=slate-3 p=16px br=10px")

# a card
x.div(Class="bg=#fff border=1px border=slate-6 br=12px sh=0|2px|8px|rgba(0,0,0,0.15) p=18px")

# button with horizontal padding and states
x.button(Class="bg=blue-6 t-color=#fff br=8px px=18px py=10px hover:bg=blue-8")

# responsive heading
x.h1("Title", Class="t-color=navy t-size=28px sm:t-size=40px hover:t-color=blue-5")
```

Example output:

```css
.container\=100\%{width:100%;margin-left:auto;margin-right:auto;}
.flex\=row-between-center{display:flex;flex-direction:row;flex-wrap:wrap;width:100%;justify-content:space-between;align-items:center;}
.col\=6{flex:0 0 50.000000%;width:50.000000%;max-width:50.000000%;min-width:0;box-sizing:border-box;}
.flex\=col-start-start{display:flex;flex-direction:column;flex:0 0 auto;width:auto;max-width:none;min-width:0;box-sizing:border-box;justify-content:flex-start;align-items:flex-start;}
.br\=10px{border-radius:10px;}
.sh\=0\|2px\|8px\|rgba(0,0,0,0.15){box-shadow:0 2px 8px rgba(0,0,0,0.15);}
@media (min-width:768px){.md\:container\=lg{width:100%;max-width:1024px;margin-left:auto;margin-right:auto;}}
@media (min-width:640px){.sm\:t-size\=40px{font-size:40px;}}
```

## How it runs

The package is split into small modules:

- `quickdesign.py` — the `Quickdesign` class (orchestrator).
- `paths.py` — project-root and output-path resolution.
- `inputs.py` — merge a dict or a list of dicts.
- `tokens/variables.py` — `@name` substitution.
- `tokens/macros.py` — `@@name` macro table.
- `pipeline/renderer.py` — tokens -> ordered CSS rules (layers, macros, dedupe).
- `pipeline/writer.py` — write the CSS file.
- `scanner.py` — AST scan of `Class="..."` literals.
- `maps/utilities.py` — the utility registry (word before `=`).
- `map.py` / `converter.py` — value builders and rule assembly.

Other behaviour:

- Project root comes from the `.nexelpy` marker; otherwise the file's folder.
- Skips `.git`, `__pycache__`, `node_modules`, venvs and `ignore_dirs`.
- Only static string literals in `Class="..."` are scanned. Values built with
  `f"..."` or variables are not collected, so write full class strings as
  literals when they need to be found.
- Source files are scanned in sorted path order, so cross-file rule order (and
  therefore override behaviour) is deterministic.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

The suite covers syntax modifiers, variants, filters, background composition,
typography shorthand, box utilities, alpha handling, the switch component,
table component, and the `Quickdesign` class (variables, macros, output paths).
