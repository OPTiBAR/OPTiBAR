import re
import tkinter as tk
import webbrowser
from tkinter import ttk
from typing import List, Optional, Sequence, Tuple
from optibar.core.units import METRIC, UnitSystem
from optibar.gui.view.utils.styles import CARD_PADDING, GAP, mono_font, palette, report_font
from optibar.gui.view.utils.windowbar import add_window_bar, show_over
from optibar.gui.view.utils.spacing import px

INDENT = 4
# the report's tables come as lines of cells padded with spaces, at least this many between two cells
CELL_GAP = re.compile(r' {3,}')
NUMBER = re.compile(r'^[-+]?[\d.,]+%?$')
DASHES = ('-', '–')
TITLES = ('HEADING', 'WARNING_HEADING')
TABLE_LINES = ('RULE', 'ROW', 'ROW_ALT', 'TOTAL')
COLUMN_SPACE = 36 # px between the columns of a table
BANNER_PADDING = 12 # px left and right of the text of an error or a warning
SECTION_SPACE = 22 # px above the title of a section
GROUP_SPACE = 16 # px above the title of a group in a section
TABLE_MARGIN = 6 # px before the first column, also the padding of the striped rows


class LogWindow(ttk.Frame):
    """the report: messages, section headings, and tables laid out with tab stops, so they read
    like tables in a proportional font, not like columns of a terminal"""
    def __init__(self, parent):
        ttk.Frame.__init__(self, parent)

        body = report_font()
        self._fonts = {
            'body': body,
            'bold': report_font(semibold=True),
            'mono': mono_font(body.cget('size')),
        }
        self._tables = 0
        self._banners = []
        text = tk.Text(self, wrap= "none", width=40, relief='flat', borderwidth=0, highlightthickness=0,
            padx=0, pady=0, font=body, state='disabled', spacing1=px(1), spacing3=px(1))
        self.text = text
        yscroll = ttk.Scrollbar(self, orient = 'vertical', command = text.yview)
        xscroll = ttk.Scrollbar(self, orient = 'horizontal', command = text.xview)
        text['yscrollcommand'] = yscroll.set
        text['xscrollcommand'] = xscroll.set
        text.grid(column = 0, row = 0, sticky = 'nwes')
        xscroll.grid(column = 0, row = 1, sticky = 'we', pady=px(4, 0))
        # only shown when needed
        self._xscroll_width = None # of the text when the horizontal scrollbar was last needed
        self._autohide(xscroll, 'x')
        self._autohide(yscroll, 'y')
        yscroll.grid(column = 1, row = 0, sticky = 'ns', padx=px(4, 0))
        self.grid_columnconfigure(0, weight = 1)
        self.grid_rowconfigure(0, weight = 1)
        self.grid_columnconfigure(1, weight = 0)
        self.grid_rowconfigure(1, weight = 0)

        # LINK lines open their text, a url, in the browser
        text.tag_bind('LINK', '<Button-1>', self._open_link)
        text.tag_bind('LINK', '<Enter>', lambda e: text.configure(cursor='hand2'))
        text.tag_bind('LINK', '<Leave>', lambda e: text.configure(cursor=''))

        text.bind('<Configure>', self._fit_banners)
        self._apply_colors()
        self.bind('<<ThemeChanged>>', self._apply_colors)

    def _autohide(self, scrollbar: ttk.Scrollbar, axis: str) -> None:
        def set(first, last):
            width = self.text.winfo_width()
            if float(first) > 0 or float(last) < 1:
                if axis == 'x':
                    self._xscroll_width = width
                scrollbar.grid()
            # Tk only counts the lines in view: when this scrollbar covers the only wide one, it seems not to be
            # needed, and hiding it would show the line again, forever. So it stays until the text gets wider
            elif axis == 'y' or self._xscroll_width is None or width > self._xscroll_width:
                scrollbar.grid_remove()
            scrollbar.set(first, last)
        self.text[axis + 'scrollcommand'] = set

    def _open_link(self, event) -> None:
        start, end = self.text.tag_prevrange('LINK', f'@{event.x},{event.y} + 1c')
        webbrowser.open(self.text.get(start, end).strip())

    def _apply_colors(self, *args) -> None:
        colors = palette()
        self.text.configure(background=colors['text_bg'], foreground=colors['text_fg'], insertbackground=colors['text_fg'],
            selectbackground=colors['link'])
        # shown as a banner in place of the text, which is still there to copy
        self.text.tag_configure('BANNER', elide=True)
        # messages wrap; only the tables, which would be unreadable wrapped, scroll sideways
        self.text.tag_configure('SUCCESS', foreground=colors['success'], wrap='word')
        self.text.tag_configure('INFO', foreground=colors['text_fg'], wrap='word')
        # report sections and tables, see gui/control/body/report.py
        # the titles look like those of the settings: large for a section, bold for a group in it
        self.text.tag_configure('HEADING', foreground=colors['text_fg'], font='SunValleyBodyLargeFont', spacing1=px(SECTION_SPACE), spacing3=px(6))
        self.text.tag_configure('WARNING_HEADING', foreground=colors['warning'], font='SunValleyBodyStrongFont', spacing1=px(GROUP_SPACE), spacing3=px(4))
        self.text.tag_configure('TABLE_HEAD', foreground=colors['muted'], font=self._fonts['bold'], spacing1=px(2), spacing3=px(4))
        self.text.tag_configure('RULE', foreground=colors['border'], font=self._fonts['mono'])
        self.text.tag_configure('ROW', foreground=colors['text_fg'], spacing1=px(3), spacing3=px(3))
        self.text.tag_configure('ROW_ALT', foreground=colors['text_fg'], background=colors['stripe'], spacing1=px(3), spacing3=px(3))
        self.text.tag_configure('TOTAL', foreground=colors['text_fg'], font=self._fonts['bold'], spacing1=px(5))
        # a table that couldn't be split into cells keeps its padded columns
        self.text.tag_configure('MONO', font=self._fonts['mono'])
        self.text.tag_configure('MUTED', foreground=colors['muted'], wrap='word')
        self.text.tag_configure('LINK', foreground=colors['link'], underline=True)
        # no space above the first line, nor above a group right below the title of its section
        self.text.tag_configure('NO_SPACE_ABOVE', spacing1=0)
        self.text.tag_raise('NO_SPACE_ABOVE')
    
    def clear(self) -> None:
        self.text['state'] = 'normal'
        self.text.delete('1.0', 'end')
        self.text['state'] = 'disabled'
        self._xscroll_width = None
    
    def write_success(self, data_str: str, indent:int=0) -> None:
        self._write(data_str, 'SUCCESS', indent)

    def write_info(self, data_str: str, indent: int = 0) -> None:
        self._write(data_str, 'INFO', indent)

    def write_error(self, data_str: str, indent:int = 0) -> None:
        self._write(data_str, 'ERROR', indent)

    def write_warning(self, data_str: str, indent:int = 0) -> None:
        self._write(data_str, 'WARNING', indent)

    def write_lines(self, lines: List) -> None:
        """writes (tag, text) pairs, tag being one of SUCCESS, INFO, WARNING, ERROR, or one of the
        lines of a table: TABLE_HEAD, then RULE, ROW, ROW_ALT and TOTAL lines. The empty lines, which
        structure the summary file, are left out: here the titles bring their own space"""
        lines = [line for line in lines if line != ('INFO', '')]
        i = 0
        while i < len(lines):
            if lines[i][0] == 'TABLE_HEAD':
                end = i + 1
                while end < len(lines) and lines[end][0] in TABLE_LINES:
                    end += 1
                self._write_table(lines[i:end])
                i = end
            else:
                tag, text = lines[i]
                first = self.text.index('end-1c') == '1.0'
                if tag in TITLES and (first or (i > 0 and lines[i-1][0] in TITLES)):
                    tag = (tag, 'NO_SPACE_ABOVE')
                self._write(text, tag, 0)
                i += 1

    def _write_table(self, lines: Sequence[Tuple[str, str]]) -> None:
        """a table of the report, its cells at tab stops: numbers right-aligned, text left-aligned"""
        rows = [(tag, CELL_GAP.split(text.strip())) for tag, text in lines if tag != 'RULE']
        columns = len(rows[0][1])
        if any(len(cells) != columns for _, cells in rows):
            for tag, text in lines:
                self._write(text, (tag, 'MONO'), 0)
            return
        body = [cells for tag, cells in rows[1:]]
        numeric = [
            all(NUMBER.match(cells[i]) or cells[i] in DASHES for cells in body)
            and any(NUMBER.match(cells[i]) for cells in body)
            for i in range(columns)
        ]
        fonts = {'TABLE_HEAD': self._fonts['bold'], 'TOTAL': self._fonts['bold']}
        widths = [max(fonts.get(tag, self._fonts['body']).measure(cells[i]) for tag, cells in rows) for i in range(columns)]
        tabs, x = [], px(TABLE_MARGIN)
        for i in range(columns):
            tabs += [x + widths[i], 'right'] if numeric[i] else [x, 'left']
            x += widths[i] + px(COLUMN_SPACE)
        # a last stop, so every striped row is as wide as the table
        tabs += [x - px(COLUMN_SPACE) + px(TABLE_MARGIN), 'left']
        self._tables += 1
        table_tag = f'TABLE_{self._tables}'
        self.text.tag_configure(table_tag, tabs=tabs)
        for tag, cells in rows:
            self._write('\t' + '\t'.join(cells) + '\t', (tag, table_tag), 0)

    def _write(self, data_str: str, tag, indent: int):
        self.text['state'] = 'normal'
        info_str = indent * INDENT * ' ' + data_str
        if tag in ('ERROR', 'WARNING'):
            self._add_banner(data_str, tag)
            tag = (tag, 'BANNER')
        # the newline stays untagged, so a striped row is only shaded as wide as its table
        self.text.insert('end', info_str, tag, '\n')
        self.text['state'] = 'disabled'


    def _add_banner(self, message: str, kind: str) -> None:
        """an error or a warning in a box as wide as the report, at the end of it"""
        banner = ttk.Label(self.text, text=message, style=f'{kind.title()}Banner.TLabel', justify='left')
        self._banners = [b for b in self._banners if b.winfo_exists()] + [banner] # clear() destroys them
        # the wheel scrolls the report over a banner, too
        for sequence in ('<MouseWheel>', '<TouchpadScroll>'):
            try:
                banner.bind(sequence, lambda e, sequence=sequence: self.text.event_generate(sequence, delta=e.delta))
            except tk.TclError: # Tk 8.6 has no touchpad events
                pass
        for button in (4, 5):
            banner.bind(f'<Button-{button}>', lambda e, button=button: self.text.event_generate(f'<Button-{button}>'))
        self._fit_banners()
        self.text.window_create('end', window=banner, stretch=False, pady=px(4))

    def _fit_banners(self, *args) -> None:
        width, space = self.text.winfo_width(), px(BANNER_PADDING)
        for banner in self._banners:
            if banner.winfo_exists() and width > 1:
                # the text wraps, and spaces on the right make the box as wide as the report
                text_width = max(100, width - 2 * space)
                natural = self._fonts['body'].measure(str(banner.cget('text')))
                banner.configure(wraplength=text_width, padding=(space, px(10), max(space, width - space - min(natural, text_width)), px(10)))


class ScrollFrame(ttk.Frame):
    """a frame whose content, the children of its attribute inner, scrolls up and down when it is higher than the
    frame. Call set_height and bind_scrolling when the content is complete."""
    BAR_SPACE = 20 # px right of the content, kept free also while the scrollbar is hidden
    STEP = 18 # px

    def __init__(self, parent):
        ttk.Frame.__init__(self, parent)
        self._touchpad_rest = 0
        self.canvas = tk.Canvas(self, width=1, highlightthickness=0, borderwidth=0, yscrollincrement=self.STEP)
        self.inner = ttk.Frame(self.canvas)
        self.scrollbar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self._show_position)
        self._window = self.canvas.create_window(0, 0, anchor='nw', window=self.inner)

        self.canvas.grid(row=0, column=0, sticky='news')
        self.scrollbar.grid(row=0, column=1, sticky='nse')
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, minsize=px(self.BAR_SPACE))
        self.rowconfigure(0, weight=1)

        self.inner.bind('<Configure>', self._content_changed)
        self.canvas.bind('<Configure>', lambda e: self.canvas.itemconfigure(self._window, width=e.width))
        self._apply_colors()
        self.bind('<<ThemeChanged>>', self._apply_colors)

    def set_height(self, height: int) -> None:
        """the height the frame asks for, px; it grows and shrinks with the space it gets"""
        self.canvas.configure(height=height)

    def ask_for_content(self) -> None:
        """asks for the size of the content, so it only scrolls in a window that is too low for it"""
        self.inner.update_idletasks()
        self.canvas.configure(width=self.inner.winfo_reqwidth(), height=self.inner.winfo_reqheight())

    def bind_scrolling(self) -> None:
        """the mouse wheel scrolls anywhere over the content, and a widget that gets the focus comes into view.
        While there is something to scroll, the wheel doesn't change the value of the combobox under it"""
        tag = f'Scroll{self}'
        self.bind_class(tag, '<MouseWheel>', lambda e: self._scroll(-e.delta / 120 * 3))
        self.bind_class(tag, '<Button-4>', lambda e: self._scroll(-3)) # the wheel on Linux before Tk 9
        self.bind_class(tag, '<Button-5>', lambda e: self._scroll(3))
        self.bind_class(tag, '<FocusIn>', lambda e: self.see(e.widget))
        if self.tk.call('package', 'vcompare', self.tk.call('info', 'patchlevel'), '9.0') >= 0:
            self.bind_class(tag, '<TouchpadScroll>', self._touchpad)
        def add(widget: tk.Misc) -> None:
            widget.bindtags((tag,) + tuple(widget.bindtags()))
            for child in widget.winfo_children():
                add(child)
        add(self.canvas)

    def see(self, widget: tk.Misc) -> None:
        """scrolls as little as needed to show the widget"""
        top = widget.winfo_rooty() - self.inner.winfo_rooty()
        bottom = top + widget.winfo_height()
        first, height = self.canvas.canvasy(0), self.canvas.winfo_height()
        if top < first:
            self._scroll((top - first) // self.STEP)
        elif bottom > first + height:
            self._scroll(-((first + height - bottom) // self.STEP))

    def _fits(self) -> bool:
        return self.inner.winfo_reqheight() <= self.canvas.winfo_height()

    def _scroll(self, steps: float) -> Optional[str]:
        if self._fits():
            return None
        if steps:
            self.canvas.yview_scroll(int(steps) or (1 if steps > 0 else -1), 'units')
        return 'break'

    def _touchpad(self, event) -> Optional[str]:
        # Tk 9 packs both directions, in px, into one number
        _, dy = self.tk.splitlist(self.tk.call('tk::PreciseScrollDeltas', event.delta))
        self._touchpad_rest -= int(dy)
        steps = int(self._touchpad_rest / self.STEP)
        self._touchpad_rest -= steps * self.STEP
        return self._scroll(steps)

    def _content_changed(self, event) -> None:
        self.canvas.configure(scrollregion=(0, 0, event.width, event.height))

    def _show_position(self, first: str, last: str) -> None:
        if float(first) <= 0 and float(last) >= 1:
            self.scrollbar.grid_remove()
        else:
            self.scrollbar.grid()
        self.scrollbar.set(first, last)

    def _apply_colors(self, *args) -> None:
        self.canvas.configure(background=palette()['card_bg'])


class Panes(ttk.PanedWindow):
    """two panes side by side; the sash stops where one of them would cut its content"""
    def __init__(self, parent):
        ttk.PanedWindow.__init__(self, parent, orient=tk.HORIZONTAL)
        self._least = (0, 0)
        self.bind('<B1-Motion>', self._drag)
        self.bind('<Configure>', lambda e: self._keep_least())

    def set_least_widths(self, left: int, right: int) -> None:
        self._least = (left, right)
        self._keep_least()

    def _drag(self, event) -> str:
        self.tk.call('ttk::panedwindow::Drag', self, event.x, event.y)
        self._keep_least()
        return 'break' # instead of Tk's own binding, which has no limits

    def _keep_least(self) -> None:
        if len(self.panes()) < 2 or self.winfo_width() <= 1: # not shown yet
            return
        left, right = self._least
        position = self.sashpos(0)
        sash = self.winfo_width() - position - self.nametowidget(self.panes()[1]).winfo_width()
        # in a window too narrow for both, the settings keep their width
        wanted = max(left, min(position, self.winfo_width() - right - max(sash, 0)))
        if wanted != position:
            self.sashpos(0, wanted)


def card_body(window: tk.Misc) -> Tuple[ttk.Frame, ttk.Frame]:
    """the content of a small window, in the style of the main one: a card on the gray of the window

    Returns:
        the frame to place in the window, and the card in it for the content
    """
    body = ttk.Frame(window, style='App.TFrame', padding=px(GAP))
    card = ttk.Frame(body, style='Card.TFrame', padding=px(*CARD_PADDING))
    card.grid(row=0, column=0, sticky='nsew')
    body.columnconfigure(0, weight=1)
    body.rowconfigure(0, weight=1)
    return body, card


class Popup():
    """a dialog of the main window; a subclass fills main, a card, then calls show()"""
    def __init__(self, root, title) -> None:
        # it needs that root should be registered
        window = tk.Toplevel(root)
        self._root = root
        self._window = self.window = window
        window.transient(root) # dialog window is related to main
        self._bar = add_window_bar(window, title, buttons=('close',), close=self.close)
        if self._bar is not None:
            self._bar.grid(row=0, column=0, sticky='ew')
        body, self.main = card_body(window)
        body.grid(row=1, column=0, sticky='nsew')
        window.grid_columnconfigure(0, weight=1)
        window.grid_rowconfigure(1, weight=1)
        window.protocol("WM_DELETE_WINDOW", self.close) # intercept close button
        window.bind('<Escape>', lambda e: self.close())

    def show(self) -> None:
        """opens it over the middle of the root window, and keeps the input until it is closed"""
        window = self._window
        show_over(window, self._root)
        window.wait_visibility() # can't grab until window appears, so we wait
        window.grab_set() # ensure all input goes to our window
        window.focus_set()

    def close(self):
        self._window.grab_release()
        self._window.destroy()

    def is_live(self):
        try:
            self._window.winfo_name()
            return True
        except:
            return False

    def bind(self, event, fun):
        self._window.bind(event, fun)

class IntCombo(ttk.Combobox):
    def __init__(self, parent, values):
        super().__init__(parent, width=10)
        self.int_var = tk.IntVar()
        self['textvariable'] = self.int_var
        self.state(["readonly"])
        self.set_values(values)

    def set_values(self, values: List[int]) -> None:
        self['values'] = list(values)

    def get_value(self) -> int:
        return self.int_var.get()
    
    def set_value(self, value: int) -> None:
        return self.int_var.set(value)

class BarCombo(ttk.Combobox):
    """a bar size, shown as the units name it (25, or #8); its value is the diameter in mm"""
    def __init__(self, parent, sizes: Sequence[float], units: UnitSystem = METRIC):
        super().__init__(parent, width=10)
        self.text_var = tk.StringVar()
        self['textvariable'] = self.text_var
        self.state(["readonly"])
        self.set_sizes(sizes, units)

    def set_sizes(self, sizes: Sequence[float], units: UnitSystem = METRIC) -> None:
        """offers the given sizes only; a chosen size that isn't one of them becomes the nearest one"""
        value = self.get_value() if self.text_var.get() else None
        self._sizes = {units.bar(size): size for size in sizes}
        self._units = units
        self['values'] = list(self._sizes)
        if value is not None:
            self.set_value(nearest_size(value, sizes))

    def get_value(self) -> float:
        return self._sizes[self.text_var.get()]

    def set_value(self, value: float) -> None:
        self.text_var.set(self._units.bar(value))


def nearest_size(diameter: float, sizes: Sequence[float]) -> float:
    """the nearest bar size, the larger one on a tie"""
    return min(sizes, key=lambda size: (abs(size - diameter), -size))


class IntEntry(ttk.Entry):
    def __init__(self, parent, upper_bound:float = float('inf')):
        super().__init__(parent, width=10)
        self.upper_bound = upper_bound
        self.str_var = tk.StringVar()
        self['textvariable'] = self.str_var
        self.last_valid = ''
        # Not ttk's own validation: it marks the field invalid whenever the
        # text is changed while validating, as validate_entry does.
        self.bind('<FocusOut>', lambda event: self.validate_entry(), add='+')
    
    def set_value(self, value: str) -> None:
        self.str_var.set(value)
        self.last_valid = value
    
    def get_value(self) -> int:
        return int(self.str_var.get())
    
    def set_state(self, state: str) -> None:
        if state == 'disabled':
            pass
        elif state == '!disabled':
            pass
        else:
            raise ValueError('state value is not valid')
    
    def _valid(self, value: str) -> bool:
        try:
            int_value = int(value)
            if 0 < int_value < self.upper_bound:
                return True
            else:
                return False
        except:
            return False
    
    def validate_entry(self) -> None:
        """Tidy a valid value; put the last valid one back otherwise."""
        value = self.str_var.get()
        if self._valid(value):
            self.set_value(str(int(value)))
        else:
            self.set_value(self.last_valid)
            

        
