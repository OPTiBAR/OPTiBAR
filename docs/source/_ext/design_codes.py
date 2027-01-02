"""content for some of the design codes only, which the Design code menu of the sidebar shows and hides.

    ```{design-code} aci318
    Only shown for ACI 318 (both editions), or when all codes are shown.
    ```

takes one or more codes. Without content, right after a heading, it is for the whole section. As the only
content of a list item, it is for the item with its bullet. The columns of a table that are headed by the
name of a code need no markup: they are found here.

This only marks the content with classes (code-only and code-<name>). The page shows everything until
_static/design-codes.js and custom.css hide the other codes, so it also works without JavaScript.
"""
from docutils import nodes
from sphinx.errors import ExtensionError
from sphinx.util.docutils import SphinxDirective

# the codes in the order of the menu: the name for the markup, the title in the menu, and the headers of their columns
CODES = {
    'aci318-19': ('ACI 318-19', {'ACI 318', 'ACI 318-19'}),
    'aci318-25': ('ACI 318-25', {'ACI 318', 'ACI 318-25'}),
    'is456': ('IS 456', {'IS 456', 'IS 456:2000'}),
    'ec2': ('Eurocode 2', {'Eurocode 2'}),
}

# names for the markup that stand for several codes: what the editions of ACI 318 have in common
GROUPS = {'aci318': ('aci318-19', 'aci318-25')}

# the texts of the menu, by language; English for a language without them
TEXTS = {
    'en': {
        'label': 'Design code',
        'all': 'All codes',
        'notice': 'Only the rules of {code} are shown on this page.',
        'show_all': 'Show all codes',
    },
    'fa': {
        'label': 'آیین‌نامه',
        'all': 'همهٔ آیین‌نامه‌ها',
        'notice': 'در این صفحه فقط قواعد {code} نمایش داده می‌شود.',
        'show_all': 'نمایش همهٔ آیین‌نامه‌ها',
    },
}


def _classes(codes) -> list[str]:
    return ['code-only'] + [f'code-{name}' for code in codes for name in GROUPS.get(code, (code,))]


class section_codes(nodes.Element):
    """marks the section it is in; removed in _mark"""


class DesignCode(SphinxDirective):
    required_arguments = 1
    optional_arguments = len(CODES) - 1
    has_content = True

    def run(self):
        for code in self.arguments:
            if code not in CODES and code not in GROUPS:
                raise self.error(f'unknown design code {code!r}, use one of: {", ".join([*CODES, *GROUPS])}')
        if not self.content:
            return [section_codes(codes=self.arguments)]
        container = nodes.container(classes=_classes(self.arguments))
        self.set_source_info(container)
        self.state.nested_parse(self.content, self.content_offset, container)
        return [container]


def _mark_columns(table: nodes.table) -> None:
    for head in table.findall(nodes.thead):
        columns = {
            column: [code for code, (_, headers) in CODES.items() if entry.astext().strip() in headers]
            for column, entry in enumerate(head[0])
        }
        for row in table.findall(nodes.row):
            for column, codes in columns.items():
                if codes:
                    row[column]['classes'] += _classes(codes)


def _mark(app, doctree) -> None:
    for marker in list(doctree.findall(section_codes)):
        section = marker.parent
        if not isinstance(section, nodes.section):
            raise ExtensionError(f'{doctree["source"]}: a design-code directive without content belongs right after a heading')
        section['classes'] += _classes(marker['codes'])
        section.remove(marker)
    for item in doctree.findall(nodes.list_item):
        if len(item) == 1 and 'code-only' in item[0].get('classes', ()):
            container = item[0]
            item['classes'] += container['classes']
            item.children = []
            item += container.children
    for table in doctree.findall(nodes.table):
        _mark_columns(table)


def _add_context(app, pagename, templatename, context, doctree) -> None:
    context['design_codes'] = [{'name': name, 'title': title} for name, (title, _) in CODES.items()]
    context['design_code_texts'] = TEXTS.get(app.config.language, TEXTS['en'])
    context['has_design_codes'] = doctree is not None and any(
        'code-only' in node.get('classes', ()) for node in doctree.findall(nodes.Element))


def setup(app):
    app.add_node(section_codes)
    app.add_directive('design-code', DesignCode)
    app.add_js_file('design-codes.js')
    app.connect('doctree-read', _mark)
    app.connect('html-page-context', _add_context)
    return {'version': '1', 'parallel_read_safe': True, 'parallel_write_safe': True}
