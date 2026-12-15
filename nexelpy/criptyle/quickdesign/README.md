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

x.h1("Hi", Class="text=@color1")
x.div(Class="p=@size1")
```

The class name in HTML stays `text=@color1`; only the value `#fff` is written
into the CSS declaration. Variables may reference other variables.

**Macros** use `@@name` and are a named bundle of classes that becomes one CSS
class:

```python
macros = {"@@btn": "bg=red-4 text=red-20 hover:bg=red-6 p=@size1"}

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
__QDmacro__ = {"@@btn": "bg=red-4 text=red-20 p=@size1 radius=2rem"}
```

Both accept a dict or a list of dicts (later dicts win). Files are scanned in
sorted order, so later files override earlier ones. Values must be plain
literals (no f-strings, calls, or names) — non-literal assignments are skipped
silently. Explicit constructor arguments are merged last and therefore override
discovered values.

## Theme

QuickDesign ships a small semantic palette so you do not need a `dark:` class
for every element. These token names are accepted anywhere a color is accepted:

Write them without `@` (`bg=surface`). The `bg=@surface` form is also accepted
as a compatibility alias.

| Token | Meaning | Light | Dark |
| :--- | :--- | :--- | :--- |
| `bg` | page background | near-white | near-black |
| `fg` | main text color | near-black | near-white |
| `surface` / `surface-2` | card / panel background | light gray steps | dark gray steps |
| `muted` | secondary text | mid gray | mid gray |
| `line` | borders and dividers | light border gray | dark border gray |
| `primary` / `primary-fg` | accent and text on it | blue / white | blue / white |

```python
x.div(Class="bg=bg text-color=fg")
x.div(Class="bg=surface border=line radius=12px p=16px")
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
| Color | `bg` `text-color` `fill` `stroke` `caret` `accent` |
| Size | `w` `h` `mw` `mh` `min-w` `min-h` `m` `mt` `mr` `mb` `ml` `p` `pt` `pr` `pb` `pl` `radius` `gap` `gap-x` `gap-y` `space-x` `space-y` `top` `right` `bottom` `left` |
| Shorthand (two props) | `mx` `my` `px` `py` |
| Border / outline | `border` `border-t/r/b/l/x/y` + `border-width/style/color` + per-side longhands `outline` `outline-width/style/color` |
| Shadow | `shadow` `shadow-x` `shadow-y` `shadow-blur` `shadow-spread` `shadow-color` |
| Layout | `container` `flex` `d` `reader` |
| Flex props | `flex-short` `flex-grow` `flex-shrink` `flex-basis` `flex-order` `flex-self` `flex-content` `flex-justify` `flex-items` `flex-dir` `flex-wrap` `flex-flow` `flex-gap` `flex-gap-x` `flex-gap-y` |
| Grid | `grid` `col` `grid-cols` `grid-rows` `grid-flow` `grid-auto-cols` `grid-auto-rows` `grid-gap` `grid-gap-x` `grid-gap-y` `grid-justify` `grid-content` `grid-items` `grid-self` `grid-justify-items` `grid-justify-self` `grid-col` `grid-row` `grid-area` |
| Typography | `text` `text-font` `text-size` `text-weight` `text-style` `text-leading` `text-tracking` `text-align` `text-align-x` `text-align-y` `text-decoration` `text-underline` `text-color` `text-shadow` `text-dir` … |
| Gradients | `bg-gradient` `text-gradient` `border-gradient` |
| Interaction | `text-select` `cursor` `opacity` |
| Inheritance | `inherit` `no-inherit` |
| Transform | `rotate` `scale` `translate` `skew` `origin` |
| Lists | `list` `list-type` `list-img` `list-position` |
| Background image | `bg-img-url` `bg-img-size` `bg-img-pos` `bg-img-repeat` `bg-img-attach` `bg-img-clip` |
| Filters | `filter` `backdrop-filter` |
| Components | `btn` |
| Form controls | `input-text` `input-area` `input-select` `input-check` `input-radio` `input-switch` `input-range` `input-file` `input-color` |
| Layout & box | `pos` `z` `overflow` `overflow-x` `overflow-y` `inset` `inset-x` `inset-y` `visible` `aspect` `float` `clear` `clip` `blend` `isolate` `object` `object-pos` |
| Dividers & rings | `divide` `divide-x` `divide-y` `ring` `ring-width` `ring-color` |
| Tables | `table-layout` `border-collapse` `border-spacing` `caption-side` `empty-cells` |
| Breakpoints | `sm:` `md:` `lg:` `ws:` `ul:` `uw:` and `max-*:` (legacy `xl:` `2k:` `4k:`) |
| States | `hover:` `focus:` `active:` `visited:` `disabled:` `checked:` `focus-visible:` `focus-within:` `first:` `last:` |
| Variants | `dark:` `light:` `print:` `motion-reduce:` `group-hover:` `peer-checked:` `before:` `after:` `placeholder:` `rtl:` `ltr:` `aria-*:` `data-*:` |

## Class syntax

Every class has the shape `[variant:]utility=value`. There is no plain-class
form. Several classes are separated by space.

```python
x.div(Class="container=lg flex=row-center-between bg=slate-2 p=16px")
```

Commas are not separators, so a value such as `bg=rgb(23,23,23)` stays in one
piece. A value cannot contain a real space; see how `shadow` handles that.

Rules are emitted in two layers. Base components/presets (`table*`, `btn*`,
`input-*`, `container`, `flex`) come first; plain utilities come after. So a
utility like `w=50%` or `radius=1rem` always overrides a component default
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
  `bg=rgb(23,23,23)`, `text-color=hsl(200,80%,50%)`.
- Sizes. No lookup at all. Whatever you write after `=` goes verbatim into the
  CSS value, so there is no fixed scale: `w=123px`, `p=1.75rem`, `h=42vh`,
  `text-size=13.5pt`. You provide the unit.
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
| `text-color=slate-1` | near-white text |
| `text-color=slate-20` | near-black text |

## Variants

Variants come before the utility and may stack (`dark:hover:bg=red-5`). They
are parsed only up to the `=`, so a `:` inside a value (like a gradient stop
`0%:teal-4`) is never mistaken for a variant.

**Pseudo-classes:** `hover` `focus` `active` `visited` `disabled` `checked`
`focus-visible` `focus-within` `first` `last`.

**Breakpoints (min-width):**

| Prefix | Min width | Prefix | Min width |
| :--- | :--- | :--- | :--- |
| `sm` | 640px | `ws` | 1280px |
| `md` | 768px | `ul` | 1536px |
| `lg` | 1024px | `uw` | 1920px |

Legacy aliases still work: `xl` (1280px), `2k` (1920px), `4k` (2560px).

**Max-width:** any breakpoint as `max-<name>`, e.g. `max-sm:` `max-md:`
`max-uw:` → `@media (max-width:...)`.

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
dark:bg=slate-18          # only under [data-theme="dark"]
group-hover:bg=red-5      # .group:hover .group-hover\:bg\=red-5 { ... }
peer-checked:bg=green-5   # .peer:checked ~ .peer-checked\:bg\=green-5 { ... }
before:bg=red-5           # .before\:bg\=red-5::before { content:""; ... }
placeholder:text-color=slate-8   # ...::placeholder { ... }
rtl:text-align=right      # .rtl\:text-align\=right:dir(rtl) { ... }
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
in a media query, while a `container=` token sets a max-width. Legacy aliases
`xl` (1280px), `2k` (1920px) and `4k` (2560px) are still accepted.

## Color utilities

The value is a palette key or any raw CSS color.

| Utility | CSS property | Example |
| :--- | :--- | :--- |
| `bg` | `background-color` | `bg=teal-4` |
| `text-color` | `color` | `text-color=navy` |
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
| `radius` | `border-radius` | `radius=12px` |
| `radius-tl` / `radius-tr` / `radius-br` / `radius-bl` | per-corner radius | `radius-tl=12px` |
| `outline-offset` | `outline-offset` | `outline-offset=4px` |
| `gap` | `gap` | `gap=16px` |
| `space-x` | margin between children (horizontal) | `space-x=8px` |
| `space-y` | margin between children (vertical) | `space-y=8px` |
| `top` / `right` / `bottom` / `left` | inset offsets | `top=10px` |

`gap` spaces grid/flex items; `space-x` / `space-y` add a margin to every
child after the first (`> * + *`), so they work on any container, not just
flex/grid. Both accept a negative value.

`radius` accepts a compact four-corner list with `|`:
`radius=1px|2px|3px|4px` → `border-radius:1px 2px 3px 4px`.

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

The older `border-t-width` / `border-t-color` spelling still works as an
alias, but the side-at-the-end form is the documented one.

## Shadow

`shadow` takes one of three forms. Two of them are single values, the third is
the compact list.

Single value, a color (default geometry `0 4px 8px`):

```
shadow=slate-20       # box-shadow: 0 4px 8px rgb(20,20,20)
shadow=red-5          # box-shadow: 0 4px 8px rgb(247,152,152)
shadow=#00000066      # box-shadow: 0 4px 8px #00000066
```

Single value, a length (the **Y offset**; default blur `8px`, default color
`rgba(0,0,0,0.15)`):

```
shadow=1rem           # box-shadow: 0 1rem 8px rgba(0,0,0,0.15)
shadow=8px            # box-shadow: 0 8px 8px rgba(0,0,0,0.15)
```

Compact list, when you want full control. Separate values with a pipe `|`; the
arguments follow CSS `box-shadow` order:

```
offset-x  offset-y  blur-radius  spread-radius  color
```

```
shadow=0|2px|4px|rgba(0,0,0,0.3)      # box-shadow: 0 2px 4px rgba(0,0,0,0.3)
shadow=2px|2px|6px|2px|rgb(0,0,0)     # box-shadow: 2px 2px 6px 2px rgb(0,0,0)
shadow=0|0|0|2px|rgb(0,0,0)           # box-shadow: 0 0 0 2px rgb(0,0,0)  (ring)
shadow=5px|4px|16px|1px|orange-13     # palette color works in the list
shadow=-4|10px|8px|3px|slate-12       # bare numbers get px: -4px ...
shadow=none                           # box-shadow: none
```

How the form is chosen: a palette key, a `#` hex or a color function is
color-only; a lone number-with-unit is a length; anything else is a compact
list. In the compact list the last value may be any palette key (e.g.
`orange-13`) or raw color. The old dash form (`0-2px-4px-rgba(...)`) is still
accepted for backward compatibility, but it cannot hold palette names because a
dash means space. Bare numbers in the compact list are given a `px` unit
(`-4` -> `-4px`); `0` stays unitless.

Several shadows on one element use `;` as the layer separator (a comma would
clash with `rgb()`/`rgba()` and `|` is already the field separator). Each layer
is parsed like a single shadow and the layers are joined with a comma in the
output:

```
shadow=7px|7px|14px|0|#c6cbd0;-7px|-7px|14px|0|#ffffff
# box-shadow: 7px 7px 14px 0 #c6cbd0, -7px -7px 14px 0 #ffffff
```

The same `;` separator works for `text-shadow` and for `bg-gradient`
(multiple gradients stack as background layers).

CSS has no longhands for `box-shadow`, so QuickDesign exposes component
utilities that set one custom property each and re-emit the same composed
shadow. Because every rule writes the same `box-shadow` value, the class order
does not matter:

| Utility | Default |
| :--- | :--- |
| `shadow-x=2px` | `0` |
| `shadow-y=4px` | `4px` |
| `shadow-blur=8px` | `8px` |
| `shadow-spread=0` | `0` |
| `shadow-color=line` | `rgba(0,0,0,0.15)` |

```python
Class="shadow-x=0 shadow-y=6px shadow-blur=18px shadow-color=slate-12"
```

Do not combine these with the `shadow=` shorthand on the same element; the
shorthand writes `box-shadow` directly and wins over the composed value.

`text-shadow` has the same component utilities: `text-shadow-x`,
`text-shadow-y`, `text-shadow-blur`, `text-shadow-color`.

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

For multi-column text, `text-column` is the `columns` shorthand. Its longhands
are available separately:

| Class | CSS |
| :--- | :--- |
| `text-column=2\|16px` | `columns:2 16px` |
| `text-column-count=2` | `column-count:2` |
| `text-column-width=16px` | `column-width:16px` |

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

For a fixed 12-column width, compose the primitive with the flex container:

```python
x.div(Class="col=6 flex=col-start-start")
```

Invalid combinations return nothing, matching the source grids: for a row the
Y token only accepts `start/center/end`, and for a column the X token only
accepts `start/center/end`.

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

All typography utilities share the `text-*` prefix. `fs` and `lh` were removed;
use `text-size` and `text-leading`.

| Utility | CSS property | Example |
| :--- | :--- | :--- |
| `text` | shorthand: size / color / weight / style / line-height / family | `text=18px\|slate-20\|600` |
| `text-font` | `font-family` | `text-font=Vazirmatn` |
| `text-size` | `font-size` | `text-size=18px` |
| `text-weight` | `font-weight` | `text-weight=600` |
| `text-style` | `font-style` | `text-style=italic` |
| `text-variant` | `font-variant` | `text-variant=small-caps` |
| `text-stretch` | `font-stretch` | `text-stretch=condensed` |
| `text-leading` | `line-height` | `text-leading=1.8` |

Inside the `text=` shorthand each `|` part is classified automatically:
a palette/hex/rgb value is `color`, a length (`18px`, `1.2rem`) is `font-size`,
a bare number is `line-height` (`text=1.5`) unless it is a valid weight
(`100`–`900` step 100, e.g. `text=700`), weight keywords (`bold`, `light`, …)
are `font-weight`, `italic`/`oblique` are `font-style`, and anything else is
`font-family`.
| `text-tracking` | `letter-spacing` | `text-tracking=0.5px` |
| `text-word-spacing` | `word-spacing` | `text-word-spacing=2px` |
| `text-align` | `text-align` + `vertical-align` | `text-align=center` |
| `text-align-x` | `text-align` | `text-align-x=center` |
| `text-align-y` | `vertical-align` | `text-align-y=top` |
| `text-align-last` | `text-align-last` | `text-align-last=justify` |
| `text-valign` | `vertical-align` | `text-valign=center` |
| `text-indent` | `text-indent` | `text-indent=2rem` |
| `text-transform` | `text-transform` | `text-transform=uppercase` |
| `text-decoration` | shorthand: line / style / color / thickness | `text-decoration=underline\|dashed\|teal-6\|2px` |
| `text-decoration-line` | `text-decoration-line` | `text-decoration-line=underline` |
| `text-decoration-style` | `text-decoration-style` | `text-decoration-style=dashed` |
| `text-decoration-color` | `text-decoration-color` | `text-decoration-color=teal-6` |
| `text-decoration-thickness` | `text-decoration-thickness` | `text-decoration-thickness=2px` |
| `text-underline` | underline line + position / color / offset | `text-underline=under\|teal-6\|3px` |
| `text-underline-position` | `text-underline-position` | `text-underline-position=under` |
| `text-underline-color` | `text-decoration-color` | `text-underline-color=red-5` |
| `text-underline-offset` | `text-underline-offset` | `text-underline-offset=3px` |
| `text-overflow` | `text-overflow` | `text-overflow=ellipsis` |
| `text-white-space` | `white-space` | `text-white-space=nowrap` |
| `text-break` | `word-break` | `text-break=break-all` |
| `text-wrap` | `text-wrap` | `text-wrap=balance` |
| `text-overflow-wrap` | `overflow-wrap` | `text-overflow-wrap=anywhere` |
| `text-hyphens` | `hyphens` | `text-hyphens=auto` |
| `text-dir` | `direction` | `text-dir=rtl` |
| `text-bidi` | `unicode-bidi` | `text-bidi=isolate` |
| `text-writing` | `writing-mode` | `text-writing=vertical-rl` |
| `text-color` | `color` | `text-color=navy` |
| `text-shadow` | `text-shadow` | `text-shadow=1px\|1px\|2px\|slate-12` |
| `text-shadow-x/y/blur/color` | `text-shadow` components | `text-shadow-blur=4px` |
| `text-rendering` | `text-rendering` | `text-rendering=optimizeLegibility` |
| `text-feature` | `font-feature-settings` | `text-feature="ss01"` |
| `text-tab` | `tab-size` | `text-tab=4` |
| `text-truncate` | ellipsis truncation | `text-truncate=1` |
| `text-clamp` | line clamp | `text-clamp=2` |
| `text-selection` | `::selection` color | `text-selection=blue-5` |
| `text-numeric` | `font-variant-numeric` | `text-numeric=tabular-nums` |
| `text-column` | `columns` | `text-column=2\|16px` |
| `text-orient` | `text-orientation` | `text-orient=upright` |
| `placeholder` | `::placeholder` color/size | `placeholder=pink-10\|1rem` |

`text-align` takes `x-y` in fixed order: X first, then Y (like flex):

```
text-align=center            # text-align:center
text-align=start-top         # text-align:start; vertical-align:top
text-align=end-bottom        # text-align:end; vertical-align:bottom
text-align=center-center     # text-align:center; vertical-align:middle
```

X tokens: `start` `end` `left` `right` `center`. Y tokens: `top` `center`
`bottom` (`center`→`middle`). A single token sets only its own axis; any other
value (e.g. `justify`) is passed straight to `text-align`.

Compact shorthands use `|` and are order-independent:

```python
x.p("متن", Class="text=18px|slate-20|600")
x.a("لینک", Class="text-decoration=underline|dashed|teal-6|2px")
x.a("لینک", Class="text-underline=under|teal-6|3px")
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

## Dividers & rings

| Utility | CSS | Example |
| :--- | :--- | :--- |
| `divide` / `divide-y` | `border-top` between children | `divide=1px\|slate-6` |
| `divide-x` | `border-left` between children | `divide-x=1px\|slate-6` |
| `ring` | `box-shadow` ring | `ring=2px\|blue-5` |
| `ring-width` | ring width | `ring-width=2px` |
| `ring-color` | ring color | `ring-color=blue-5` |

`ring` is a layout-safe highlight drawn with `box-shadow` (it does not take
space like a border). It is useful for focus/hover highlights. Since it uses
`box-shadow`, a later `shadow` or `ring` class overrides an earlier one.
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

The base component sets `overflow:hidden`, so `radius=1rem` on the same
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
| `text-gradient` | `background-image` + `background-clip:text` | `text-gradient=linear\|to-right\|teal-4\|teal-12` |
| `border-gradient` | `background-clip:border-area` ring (+ fallback) | `border-gradient=3px\|linear\|to-right\|teal-4\|teal-12` |

Types: `linear` `radial` `conic` `repeat-linear` `repeat-radial`
`repeat-conic` (also `linear-repeat` etc. as aliases).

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
x.h1("Title", Class="text-gradient=linear|to-right|teal-4|teal-12")
x.div(Class="border-gradient=3px|linear|to-right|teal-4|teal-12 radius=16px")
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

`text-gradient` sets `color:transparent` plus `background-clip:text`. A later
`text-color` overrides it back to solid text (predictable "later wins"), so put
`text-gradient` last when both are used.

`outline-gradient`, `shadow-gradient` and `text-shadow-gradient` are not
supported because CSS has no native gradient color for those properties. Use
`border-gradient` instead of an outline gradient.

## Interaction

| Utility | CSS property | Example |
| :--- | :--- | :--- |
| `text-select` | `user-select` | `text-select=none` |
| `cursor` | `cursor` | `cursor=pointer` |
| `opacity` | `opacity` | `opacity=0.6` |

`text-select` values: `none` `text` `all` `auto` `contain`.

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

## Inheritance

`inherit` and `no-inherit` set CSS properties to `inherit` and `initial`
respectively. The value is a `|`-separated list of utility names (their CSS
properties are looked up from the registry), or `*`/`all` for every
*inheritable* property.

| Class | Result |
| :--- | :--- |
| `inherit=*` / `inherit=all` | `font:inherit; color:inherit; ...` |
| `no-inherit=*` / `no-inherit=all` | `font:initial; color:initial; ...` |
| `inherit=text-color\|bg\|m\|shadow\|border` | `color`, `background-color`, `margin`, `box-shadow`, `border` all `inherit` |
| `no-inherit=bg\|m` | `background-color:initial;margin:initial` |

```python
x.div(Class="inherit=text-color|bg")
x.div(Class="no-inherit=shadow|border")
```

`*`/`all` deliberately targets only typographic inheritable properties (font,
color, line-height, text-*, visibility, cursor, ...). It does **not** use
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

Four sizes are available. `md` (no suffix) is the normal size:

| Utility | Size |
| :--- | :--- |
| `btn-sm` | small |
| `btn` | normal |
| `btn-lg` | large |
| `btn-xl` | extra large |

```python
x.button("Small", Class="btn-sm=blue-8")
x.button("Normal", Class="btn=blue-8")
x.button("Large", Class="btn-lg=blue-8")
x.button("Extra large", Class="btn-xl=blue-8")
```

`btn=<color>` accepts a palette key (`red-14`, `blue-8`, `slate-2`) or any raw
CSS color (`#7c3aed`). It generates:

- base: inline-flex layout, padding, radius, border, font, cursor, transition,
  background, contrast text color and a soft shadow
- `:hover`: darker background, slight lift and stronger shadow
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

`btn-glass=<color>` is a frosted-glass variant: translucent tint, backdrop
blur, and a hover that only changes opacity/blur (not the hue).

```python
x.button("Glass", Class="btn-glass=blue-4")
x.button("Glass small", Class="btn-glass-sm=blue-4")
x.button("Glass large", Class="btn-glass-lg=blue-4")
```

It also uses `text-decoration:none`, so it works on `<a>` without an underline.

### Form controls

Form controls share the button design language: same radius, font scale, focus
ring and transition. The value is the accent color (palette key or raw color).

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

All of them accept `-sm`, `-lg` and `-xl` suffixes:

```python
x.input(type="text", Class="input-text-sm=pink-10")
x.input(type="text", Class="input-text=pink-10")
x.input(type="text", Class="input-text-lg=pink-10")
x.input(type="text", Class="input-text-xl=pink-10")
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

Text-like controls get `:focus` border + ring, placeholder styling and disabled
state. Check/radio/switch use `appearance:none` with a custom checkmark/dot/knob.
Range styles the thumb for WebKit and Firefox. File styles
`::file-selector-button`.

## Examples

```python
# page shell, wider from md up
x.div(Class="container=100% md:container=lg p=20px")

# header row, spaced, vertically centered
x.div(Class="flex=row-between-center gap=12px")

# two half columns in a row
x.div(Class="flex=row gap=16px")
x.div(Class="col=6 flex=col-start-start bg=slate-1 p=16px radius=10px")
x.div(Class="col=6 flex=col-center-end bg=slate-3 p=16px radius=10px")

# a card
x.div(Class="bg=#fff border=1px border=slate-6 radius=12px shadow=0-2px-8px-rgba(0,0,0,0.15) p=18px")

# button with horizontal padding and states
x.button(Class="bg=blue-6 text-color=#fff radius=8px px=18px py=10px hover:bg=blue-8")

# responsive heading
x.h1("Title", Class="text-color=navy text-size=28px sm:text-size=40px hover:text-color=blue-5")
```

Example output:

```css
.container\=100\%{width:100%;margin-left:auto;margin-right:auto;}
.flex\=row-between-center{display:flex;flex-direction:row;flex-wrap:wrap;width:100%;justify-content:space-between;align-items:center;}
.col\=6{flex:0 0 50.000000%;width:50.000000%;max-width:50.000000%;min-width:0;box-sizing:border-box;}
.flex\=col-start-start{display:flex;flex-direction:column;flex:0 0 auto;width:auto;max-width:none;min-width:0;box-sizing:border-box;justify-content:flex-start;align-items:flex-start;}
.radius\=10px{border-radius:10px;}
.shadow\=0-2px-8px-rgba(0,0,0,0.15){box-shadow:0 2px 8px rgba(0,0,0,0.15);}
@media (min-width:768px){.md\:container\=lg{width:100%;max-width:1024px;margin-left:auto;margin-right:auto;}}
@media (min-width:640px){.sm\:text-size\=40px{font-size:40px;}}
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
