"""Accessibility guard rails (static checks): contrast of the live colour tokens,
focus visibility, labelled icon controls, skip link and focus on page change."""
import re, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSS = (ROOT / 'app.css').read_text(encoding='utf-8')
JS = (ROOT / 'app.js').read_text(encoding='utf-8')
BOOT = (ROOT / 'app-boot.js').read_text(encoding='utf-8')
HTML = (ROOT / 'index.html').read_text(encoding='utf-8')


def lum(hex_):
    h = hex_.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def last_block(selector):
    """Tokens of the LAST rule with this exact selector: it is the one that wins."""
    start = CSS.rindex(selector + ' {')
    body = CSS[start:CSS.index('}', start)]
    return dict(re.findall(r'--([\w-]+):\s*(#[0-9A-Fa-f]{6})\b', body))


DARK = last_block(':root')
LIGHT = {**DARK, **last_block(':root[data-theme="light"]')}
ACCENTS = re.findall(r"dark: '(#[0-9A-Fa-f]{6})', light: '(#[0-9A-Fa-f]{6})'", BOOT)
BACKGROUNDS = ('bg', 'surface', 'surface2')


class Contrast(unittest.TestCase):
    def check(self, theme, tokens, minimum, name):
        for k in tokens:
            for bg in BACKGROUNDS:
                r = contrast(theme[k], theme[bg])
                self.assertGreaterEqual(r, minimum, f'{name} --{k} {theme[k]} on --{bg} {theme[bg]}: {r:.2f}:1')

    def test_text_and_signal_colours_meet_aa(self):
        tokens = ('text', 'text2', 'text3', 'green', 'red', 'amber', 'accent')
        self.check(DARK, tokens, 4.5, 'dark')
        self.check(LIGHT, tokens, 4.5, 'light')

    def test_appearance_accents_meet_aa(self):
        self.assertTrue(ACCENTS)
        for dark, light in ACCENTS:
            for bg in BACKGROUNDS:
                self.assertGreaterEqual(contrast(dark, DARK[bg]), 4.5, f'accent {dark} on dark --{bg}')
                self.assertGreaterEqual(contrast(light, LIGHT[bg]), 4.5, f'accent {light} on light --{bg}')

    def test_form_field_borders_are_visible(self):
        self.check(DARK, ('field-border',), 3.0, 'dark')
        self.check(LIGHT, ('field-border',), 3.0, 'light')
        self.assertRegex(CSS, r'select,\s*textarea\s*\{[^}]*border-color:\s*var\(--field-border\)\s*!important')


class Focus(unittest.TestCase):
    def test_focus_ring_beats_every_outline_none(self):
        # inline style="outline:none" and specific class rules must not hide the keyboard focus ring
        self.assertRegex(CSS, r':focus-visible\s*\{[^}]*outline:\s*2px solid var\(--accent\)\s*!important')

    def test_skip_link_is_first_and_targets_main(self):
        body = HTML.split('<body>', 1)[1]
        first = re.search(r'<(a|button)\b[^>]*>', body).group(0)
        self.assertIn('skip-link', first)
        self.assertIn('skipToMain()', first)
        self.assertRegex(HTML, r'<main class="main" id="main"')
        self.assertIn('function skipToMain(', JS)

    def test_page_change_moves_focus_and_marks_current(self):
        nav_to = JS.split('function navTo(', 1)[1].split('\n}\n', 1)[0]
        self.assertIn('focusPage(', nav_to)
        show = JS.split('function showPage(', 1)[1].split('\n}\n', 1)[0]
        self.assertIn("'aria-current'", show)


class Labels(unittest.TestCase):
    ICON_ONLY = re.compile(r'<(button|a)\b([^>]*)>\s*(?:&[#\w]+;|[^\w<\s]{1,2})\s*</\1>')

    def test_icon_only_controls_have_accessible_names(self):
        for src, text in (('index.html', HTML), ('app.js', JS)):
            for m in self.ICON_ONLY.finditer(text):
                self.assertIn('aria-label=', m.group(2), f'{src}: unlabelled icon control {m.group(0)[:80]}')

    def test_clickable_spans_are_buttons(self):
        self.assertNotRegex(JS, r'<span class="del-ann"')
        self.assertRegex(JS, r'<button type="button" class="del-ann" aria-label="[^"]+"')



class PhoneMarketSummary(unittest.TestCase):
    def phone_rules(self):
        return CSS.split('/* phones: the inline styles on #ms-body', 1)[1].split('\n  }\n', 1)[0]

    def test_tables_stack_on_phones_despite_inline_grid(self):
        self.assertRegex(self.phone_rules(), r'#ms-body \{ grid-template-columns: 1fr !important; \}')

    def test_headers_share_row_columns(self):
        self.assertIn('class="ms-head"', HTML)
        self.assertIn('class="ms-head-3"', HTML)
        self.assertRegex(self.phone_rules(), r'\.ms-row, \.ms-head \{ grid-template-columns:[^}]*!important')


if __name__ == '__main__':
    unittest.main()
