"""The catalog a regional variant inherits its untranslated strings from.

Seven of this site's 113 catalogs — `de_CH`, `es_MX`, `bn_IN`, `pt_BR`, `ca@valencia`, `sr@ije`,
`zh_HK` — hold about sixty percent of the strings their base language holds, and every page they
render reads the base catalog for the rest. The rule used to be three lines inside `translation()`
in `build.py`, which no test could reach without building the whole site first, so a change to it
would have halved those locales in silence; it lives here so `tests/test_site.py` can assert the
merge against the catalogs themselves. The documentation site states the same rule in
`docs/scripts/locales.mjs` and asserts it in `docs/scripts/assert-catalog.mjs`.
"""

# Written out by name, not derived: `ca@valencia` is not a region of `ca` that could supply the
# same words, and `zh_HK` is Traditional, which a Simplified base would be wrong to hand it.
OVERRIDES = {'ca@valencia': 'ca', 'sr@ije': 'sr', 'zh_HK': 'zh_TW'}

# Codes that look like a region of another catalog and are not: a different script or a different
# standard, where inheriting would put the wrong written form on the page.
SEPARATE = {'az_IR', 'zh_CN', 'zh_TW'}


def parent_of(lang):
    """The catalog `lang` falls back to, or `None` when it is its own base language."""
    if lang in OVERRIDES:
        return OVERRIDES[lang]
    if '_' in lang and lang not in SEPARATE:
        return lang.split('_')[0]
    return None
