# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

import gettext
import sys
from html import escape
from pathlib import Path

from docutils import nodes
from sphinx import locale as sphinx_locale

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = 'OPTiBAR'
copyright = '2023, Sina Hajikazemi, Amir Salar'
author = 'Sina Hajikazemi, Amir Salar'

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

sys.path.insert(0, str(Path(__file__).parent / '_ext'))

extensions = [
    "design_codes", # of _ext/: the menu that shows the rules of one design code
    "myst_parser",
    "sphinxcontrib.mermaid",
    "sphinx_proof",
]

myst_enable_extensions = [
    "amsmath",
    "dollarmath",
]

templates_path = ['_templates']
exclude_patterns = []


# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = 'furo'
html_title = 'OPTiBAR'
html_static_path = ['_static', '../../assets/logo.svg', '../../assets/logo-dark.svg'] # the logos: one copy, in assets/
html_css_files = ['custom.css']
html_theme_options = {
    # the logos of assets/ (see assets/README.md), the dark one for dark mode
    "light_logo": "logo.svg",
    "dark_logo": "logo-dark.svg",
    "sidebar_hide_name": True, # the logo has the name
    # the orange of the logo, darkened in light mode so links keep a 4.5:1 contrast with the page
    "light_css_variables": {
        "color-brand-primary": "#b5480d",
        "color-brand-content": "#b5480d",
    },
    "dark_css_variables": {
        "color-brand-primary": "#f07a3a",
        "color-brand-content": "#f07a3a",
    },
}
html_context = {'github_url': 'https://github.com/OPTiBAR/OPTiBAR'} # for components/view-this-page.html
html_sidebars = {
    "**": [
        "sidebar/brand.html",
        "sidebar/search.html",
        "sidebar/languages.html", # the language menu, see below
        "sidebar/design-codes.html", # see _ext/design_codes.py
        "sidebar/scroll-start.html",
        "sidebar/navigation.html",
        "sidebar/ethical-ads.html",
        "sidebar/scroll-end.html",
        "sidebar/variant-selector.html",
    ]
}


# -- Translations ------------------------------------------------------------
# The docs are written in English. The translations are gettext catalogs in locale/<language>/,
# kept up to date with docs/i18n.py (see docs/README.md); untranslated text stays English. Every
# language is built as its own site: English at the root, the others in a folder named after them.

locale_dirs = ['locale/']
LANGUAGES = [('en', 'English'), ('fa', 'فارسی')] # (code, name in that language), English first
RTL_LANGUAGES = {'fa', 'ar', 'he', 'ur'}
ENGLISH_DOCS = 'https://optibar.github.io/OPTiBAR/'

# the banner at the top of every page of a translation, in its language: every translated language needs one
TRANSLATION_NOTICES = {
    'fa': 'این ترجمه با هوش مصنوعی تهیه شده و بازبینی نشده است. تنها '
          f'<a href="{ENGLISH_DOCS}">نسخهٔ انگلیسی</a> بررسی شده است و در صورت تفاوت، آن نسخه معتبر است.',
}


def _link_prefix(target: str, current: str) -> str:
    """the path from the root of the current language's site to the root of the target's"""
    up = '' if current == 'en' else '../'
    return up + ('' if target == 'en' else target + '/')


# -- Search engines ----------------------------------------------------------
# Every page gets a description, its canonical address and links to its translations, and the English
# build writes a sitemap.xml of all the languages, to submit in Google Search Console.

# the title and description of the home page in the search results, by language
HOME_TITLES = {'en': 'OPTiBAR: open-source rebar detailing for CSI SAFE mat foundations'}
HOME_DESCRIPTIONS = {
    'en': 'OPTiBAR is free, open-source software that turns CSI SAFE design results of a concrete mat foundation '
          'into an optimized rebar detailing map, as DXF, PDF and Excel.',
}
# proves to Google Search Console that the site is ours: it checks again from time to time, so keep it
GOOGLE_SITE_VERIFICATION = 'LkR7DCLwLsOEAiqRmvJxCeGeORDizwooXAMA3IwUL3w'
DESCRIPTION_LENGTH = 160 # about what the search results show


def _site_url(language: str) -> str:
    return ENGLISH_DOCS + _link_prefix(language, 'en')


def _page_uri(app, pagename: str) -> str:
    # the home page is linked as the folder, not as its index.html
    return '' if pagename == app.config.root_doc else app.builder.get_target_uri(pagename)


def _description(doctree) -> str:
    """the first paragraph of the text of a page, cut at a word"""
    for paragraph in doctree.findall(nodes.paragraph):
        if isinstance(paragraph.parent, nodes.section):
            text = ' '.join(paragraph.astext().split())
            if len(text) > DESCRIPTION_LENGTH:
                text = text[:DESCRIPTION_LENGTH].rsplit(' ', 1)[0] + '…'
            return text
    return ''


def _add_page_metadata(app, pagename, templatename, context, doctree):
    if doctree is None: # the search page and the index
        return
    language = app.config.language or 'en'
    description = _description(doctree)
    if pagename == app.config.root_doc:
        context['home_title'] = HOME_TITLES.get(language, context['title'])
        description = HOME_DESCRIPTIONS.get(language, description)
    tags = []
    if pagename == app.config.root_doc:
        tags.append(f'<meta name="google-site-verification" content="{GOOGLE_SITE_VERIFICATION}">')
    if description:
        tags.append(f'<meta name="description" content="{escape(description)}">')
    page = _page_uri(app, pagename)
    context['pageurl'] = _site_url(language) + page # the canonical address
    languages = [lang['code'] for lang in app.config.html_context['languages']]
    if len(languages) > 1:
        tags += [f'<link rel="alternate" hreflang="{code}" href="{_site_url(code)}{page}">' for code in languages]
        tags.append(f'<link rel="alternate" hreflang="x-default" href="{ENGLISH_DOCS}{page}">')
    context['metatags'] = context.get('metatags', '') + '\n' + '\n'.join(tags) + '\n'


def _add_home_effect(app, pagename, templatename, context, doctree):
    if pagename == app.config.root_doc: # only this page: on the others it would distract from the text
        app.add_js_file('rebar-effect.js')


def _write_sitemap(app, exception):
    if exception or app.builder.name != 'html' or (app.config.language or 'en') != 'en':
        return
    urls = [
        _site_url(lang['code']) + _page_uri(app, page)
        for lang in app.config.html_context['languages'] for page in sorted(app.env.found_docs)
    ]
    Path(app.outdir, 'sitemap.xml').write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + ''.join(f'  <url><loc>{escape(url)}</loc></url>\n' for url in urls) + '</urlset>\n',
        encoding='utf-8',
    )


def setup(app):
    # the language is known only after the command line overrides (-D language=fa) are applied
    def configure_language(app):
        current = app.config.language or 'en'
        # only the languages that are built: English, and those with catalogs in locale/
        locale = Path(app.confdir) / 'locale'
        built = [(code, name) for code, name in LANGUAGES if code == 'en' or (locale / code / 'LC_MESSAGES').is_dir()]
        app.config.html_context['languages'] = [
            {'code': code, 'name': name, 'prefix': _link_prefix(code, current), 'current': code == current}
            for code, name in built
        ]
        if current != 'en':
            # the algorithms stay English (docs/i18n.py leaves them out of the catalogs): so do their
            # labels, which sphinx-proof would translate with its own catalog ("Algorithm 7")
            sphinx_locale.translators[('general', 'proof')] = gettext.NullTranslations()
            if current not in TRANSLATION_NOTICES:
                raise ValueError(f'add a notice for the {current!r} translation to TRANSLATION_NOTICES in conf.py')
            app.config.html_theme_options['announcement'] = TRANSLATION_NOTICES[current]
        if current in RTL_LANGUAGES:
            app.add_js_file('rtl.js')
            app.add_css_file('rtl.css')
    app.connect('builder-inited', configure_language)
    app.connect('html-page-context', _add_page_metadata)
    app.connect('html-page-context', _add_home_effect)
    app.connect('build-finished', _write_sitemap)
