"""A small, opinionated CSS reset emitted before every generated stylesheet.

The reset normalizes the box model and the most common browser defaults so
utility classes behave predictably: ``w=100%`` no longer overflows because of
default ``ul`` padding, and ``flex``/``grid`` containers can shrink properly.

It can be disabled with ``Quickdesign(..., preflight=False)``.
"""

PREFLIGHT_RULES = [
    "*,*::before,*::after{box-sizing:border-box;}",
    "*{margin:0;padding:0;}",
    "html{-webkit-text-size-adjust:100%;text-size-adjust:100%;line-height:1.5;}",
    "body{min-height:100vh;-webkit-font-smoothing:antialiased;"
    "text-rendering:optimizeLegibility;}",
    "a{color:inherit;text-decoration:none;}",
    "ul,ol{list-style:none;}",
    "img,svg,video,canvas{display:block;max-width:100%;}",
    "img,video{height:auto;}",
    "button,input,select,textarea{font:inherit;color:inherit;}",
    "button{background:none;border:0;cursor:pointer;}",
    "table{border-collapse:collapse;border-spacing:0;}",
    # Sensible type scale so headings and body text keep their hierarchy even
    # though the reset above zeroes margins and inherits nothing.
    "h1,h2,h3,h4,h5,h6{font-weight:700;line-height:1.25;}",
    "h1{font-size:2rem;}",
    "h2{font-size:1.5rem;}",
    "h3{font-size:1.25rem;}",
    "h4{font-size:1.125rem;}",
    "h5{font-size:1rem;}",
    "h6{font-size:0.875rem;}",
    "p{line-height:1.6;}",
    "small{font-size:0.875em;}",
    "strong,b{font-weight:700;}",
    "fieldset{border:0;}",
    "[hidden]{display:none!important;}",
]


def preflight_rules():
    """Return a fresh copy of the reset rules."""
    return list(PREFLIGHT_RULES)
