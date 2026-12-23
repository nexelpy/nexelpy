"""Turn scanned class tokens into ordered CSS rules.

Responsibilities:
* emit the theme custom-property blocks (light default, optional dark),
* substitute ``@variables`` inside values,
* expand ``@@macros`` into one class rule (``.@@btn``),
* keep the two-layer order (base components first, utilities after),
* de-duplicate identical rules.
"""

from ..converter import (
    build_rule,
    css_escape,
    is_base_component,
    is_response_scale_token,
    order_rules,
    split_classes,
)
from ..settings import MAX_EXPANSION_DEPTH
from ..theme import theme_rules


def render_tokens(tokens, variables, macros, dark=None) -> list[str]:
    base_rules = []
    util_rules = []
    seen = set()
    scale = any(is_response_scale_token(token) for token in tokens)
    if not scale:
        scale = any(
            "response-scale=" in macros.value(name)
            for name in macros.names()
        )

    for token in tokens:
        for rule, is_base in _render_token(
            token, variables, macros, depth=0, scale=scale
        ):
            if rule in seen:
                continue
            seen.add(rule)
            (base_rules if is_base else util_rules).append(rule)

    return (
        theme_rules(dark)
        + order_rules(_merge_simple_rules(base_rules))
        + order_rules(_merge_simple_rules(util_rules))
    )


def _merge_simple_rules(rules):
    """Merge plain ``selector{body}`` rules that share the same selector.

    This keeps a macro like ``@@btn`` as one ``.@@btn{...}`` rule. Rules with
    at-rules (``@media``/``@supports``) or descendant selectors are left alone.
    """
    merged = []
    index = {}
    for rule in rules:
        if rule.startswith("@") or rule.count("{") != 1 or not rule.endswith("}"):
            merged.append(rule)
            continue
        selector, body = rule[:-1].split("{", 1)
        if selector in index:
            position = index[selector]
            previous = merged[position]
            merged[position] = previous[:-1] + body + "}"
        else:
            index[selector] = len(merged)
            merged.append(rule)
    return merged


def _render_token(token, variables, macros, depth, scale=False):
    """Render a top-level token. Macro tokens become ``.@@name`` rules."""
    if macros.is_macro_token(token):
        selector = "." + css_escape(token)
        return _expand_macro(
            token, selector, variables, macros, depth, scale
        )

    resolved = variables.substitute_token(token)
    rule = build_rule(resolved, selector_token=token, scale=scale)
    if rule is None:
        return []
    return [(rule, is_base_component(resolved))]


def _render_token_as(token, selector, variables, macros, depth, scale=False):
    """Render a token under a fixed selector (used inside a macro)."""
    if macros.is_macro_token(token):
        return _expand_macro(
            token, selector, variables, macros, depth, scale
        )

    resolved = variables.substitute_token(token)
    rule = build_rule(resolved, selector_override=selector, scale=scale)
    if rule is None:
        return []
    # Everything inside a macro belongs to the base layer so utilities win.
    return [(rule, True)]


def _expand_macro(token, selector, variables, macros, depth, scale=False):
    if depth > MAX_EXPANSION_DEPTH:
        return []
    results = []
    for sub in split_classes(macros.value(token)):
        results.extend(
            _render_token_as(
                sub, selector, variables, macros, depth + 1, scale
            )
        )
    return results
