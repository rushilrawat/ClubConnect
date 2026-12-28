"""Layout and UX regression tests for ClubConnect v2 award and member windows."""

import os
import sys
import tkinter as tk
from tkinter import ttk, font as tkfont
import types
import unittest
from unittest import mock

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
V2_DIR = os.path.join(REPO_ROOT, "v2")
if V2_DIR not in sys.path:
    sys.path.insert(0, V2_DIR)

# Allow importing UI modules even in minimal environments without pandas installed.
if "pandas" not in sys.modules:
    try:
        import pandas  # noqa: F401
    except ImportError:
        sys.modules["pandas"] = types.ModuleType("pandas")

from ui import award_management, member_management  # noqa: E402
from utils import theme_manager as tm  # noqa: E402
from utils.ui_helpers import create_button, create_entry  # noqa: E402


NATIVE_HEADING_THEMES = {"vista", "xpnative", "winnative", "aqua"}

SAMPLE_MEMBERS = [
    (1, "Alice Johnson", "alice@example.com", "555-0101", "2008-05-12", "Female", "ADM001", "X", "A", "Robotics"),
    (2, "Bob Patel", "bob@example.com", "555-0102", "2007-11-03", "Male", "ADM002", "XI", "B", "Science"),
]

SAMPLE_AWARDS = [
    (1, "Alice Johnson", "National Robotics", "STEM", "2025", "First"),
    (2, "Bob Patel", "Math Olympiad", "Academics", "2025", "Second"),
]


def _walk_widgets(widget):
    """Yield widget and all descendants recursively."""
    yield widget
    for child in widget.winfo_children():
        yield from _walk_widgets(child)


def _find_buttons(root):
    return [w for w in _walk_widgets(root) if isinstance(w, tk.Button)]


def _find_entries(root):
    return [
        w for w in _walk_widgets(root)
        if isinstance(w, tk.Entry) and not isinstance(w, ttk.Combobox)
    ]


def _find_comboboxes(root):
    return [w for w in _walk_widgets(root) if isinstance(w, ttk.Combobox)]


def _find_treeview(root):
    trees = [w for w in _walk_widgets(root) if isinstance(w, ttk.Treeview)]
    assert len(trees) == 1, f"Expected exactly 1 Treeview, found {len(trees)}"
    return trees[0]


def _relative_luminance(widget, color):
    r, g, b = widget.winfo_rgb(color)
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 65535.0


class TestUiLayout(unittest.TestCase):
    def setUp(self):
        self.original_theme = tm.theme_mode
        tm.theme_mode = "light"
        self.root = tk.Tk()
        self.root.withdraw()
        self.original_scaling = float(self.root.tk.call("tk", "scaling"))
        self.original_ttk_theme = ttk.Style(self.root).theme_use()

        self.db_mock_members = mock.patch.object(
            award_management.db, "get_all_members", return_value=SAMPLE_MEMBERS
        )
        self.db_mock_awards = mock.patch.object(
            award_management.db, "get_all_awards", return_value=SAMPLE_AWARDS
        )
        self.mainloop_mock = mock.patch.object(tk.Toplevel, "mainloop", return_value=None)

        self.db_mock_members.start()
        self.db_mock_awards.start()
        self.mainloop_mock.start()

    def tearDown(self):
        self.mainloop_mock.stop()
        self.db_mock_awards.stop()
        self.db_mock_members.stop()
        tm.theme_mode = self.original_theme
        try:
            ttk.Style(self.root).theme_use(self.original_ttk_theme)
        except tk.TclError:
            pass
        try:
            self.root.tk.call("tk", "scaling", self.original_scaling)
        except tk.TclError:
            pass
        try:
            for child in list(self.root.winfo_children()):
                try:
                    child.destroy()
                except tk.TclError:
                    pass
            self.root.destroy()
        except tk.TclError:
            pass

    def _open_window(self, opener):
        before = set(self.root.winfo_children())
        opener()
        after = [w for w in self.root.winfo_children() if w not in before and isinstance(w, tk.Toplevel)]
        self.assertEqual(len(after), 1, "Expected exactly one Toplevel window to be created.")
        win = after[0]
        win.update_idletasks()
        win.update()
        return win

    def _open_popup(self, parent_win, trigger_label):
        trigger_btn = next(b for b in _find_buttons(parent_win) if trigger_label in b.cget("text"))
        before = set(self.root.winfo_children())
        trigger_btn.invoke()
        popups = [w for w in self.root.winfo_children() if w not in before and isinstance(w, tk.Toplevel)]
        self.assertEqual(len(popups), 1, f"Expected independent Toplevel popup for '{trigger_label}'.")
        popup = popups[0]
        popup.update_idletasks()
        popup.update()
        return popup

    def _toggle_theme_window(self, win):
        theme_btn = next(b for b in _find_buttons(win) if "Toggle Dark/Light" in b.cget("text"))
        before = set(self.root.winfo_children())
        theme_btn.invoke()
        new_wins = [w for w in self.root.winfo_children() if w not in before and isinstance(w, tk.Toplevel)]
        self.assertEqual(len(new_wins), 1, "Expected exactly one rebuilt Toplevel window after theme toggle.")
        new_win = new_wins[0]
        new_win.update_idletasks()
        new_win.update()
        return new_win

    def _get_grid_panels(self, win):
        by_pos = {}
        for child in win.winfo_children():
            info = child.grid_info()
            if info:
                by_pos[(int(info["row"]), int(info["column"]))] = child
        return by_pos[(0, 0)], by_pos[(1, 0)], by_pos[(1, 1)], by_pos[(1, 2)]

    def _assert_main_layout(self, win, expected_theme_name):
        theme = tm.get_theme()
        self.assertEqual(tm.theme_mode, expected_theme_name)

        # Row weight invariants: fixed header, flexible body.
        self.assertEqual(win.grid_rowconfigure(0)["weight"], 0)
        self.assertEqual(win.grid_rowconfigure(1)["weight"], 1)

        # Column symmetry invariants.
        col0 = win.grid_columnconfigure(0)
        col1 = win.grid_columnconfigure(1)
        col2 = win.grid_columnconfigure(2)
        self.assertEqual(col0["weight"], 0)
        self.assertEqual(col1["weight"], 1)
        self.assertEqual(col2["weight"], 0)
        self.assertEqual(col0["minsize"], col2["minsize"])

        header, left_panel, center_panel, right_panel = self._get_grid_panels(win)

        # Header height is compact and far smaller than the content area.
        win_w = win.winfo_width()
        win_h = win.winfo_height()
        header_h = header.winfo_height()
        content_h = center_panel.winfo_height()
        self.assertGreater(win_w, 0)
        self.assertGreater(win_h, 0)
        self.assertLessEqual(header_h, 70, f"Header too tall: {header_h}px")
        self.assertGreater(content_h, header_h * 5, f"Content height {content_h}px should dwarf header {header_h}px")

        # Symmetric sidebar widths and outer margins.
        self.assertEqual(left_panel.winfo_width(), right_panel.winfo_width())
        left_margin = left_panel.winfo_x()
        right_margin = win_w - (right_panel.winfo_x() + right_panel.winfo_width())
        self.assertEqual(
            left_margin,
            right_margin,
            f"Left margin ({left_margin}px) and right margin ({right_margin}px) should match.",
        )
        self.assertGreaterEqual(left_margin, 12)

        # Center gap symmetry.
        left_gap = center_panel.winfo_x() - (left_panel.winfo_x() + left_panel.winfo_width())
        right_gap = right_panel.winfo_x() - (center_panel.winfo_x() + center_panel.winfo_width())
        self.assertEqual(left_gap, right_gap)

        # Theme colors applied to header, panels, and table card.
        self.assertEqual(win.cget("bg"), theme["bg"])
        self.assertEqual(header.cget("bg"), theme["header_bg"])
        self.assertEqual(left_panel.cget("bg"), theme["panel_left"])
        self.assertEqual(right_panel.cget("bg"), theme["panel_right"])
        table_cards = [c for c in center_panel.winfo_children() if isinstance(c, tk.Frame)]
        self.assertEqual(len(table_cards), 1)
        self.assertEqual(table_cards[0].cget("bg"), theme["card_bg"])

        # Button sizing and clipping checks across header and sidebars.
        for btn in _find_buttons(win):
            btn_w = btn.winfo_width()
            btn_h = btn.winfo_height()
            req_w = btn.winfo_reqwidth()
            req_h = btn.winfo_reqheight()
            parent = btn.master
            btn_font = tkfont.Font(root=win, font=btn.cget("font"))
            # Native Aqua buttons can be shorter than 30 pixels.
            self.assertGreaterEqual(btn_h, 24, f"Button '{btn.cget('text')}' too short: {btn_h}px")
            self.assertGreaterEqual(
                btn_h,
                btn_font.metrics("linespace"),
                f"Button '{btn.cget('text')}' shorter than font linespace: {btn_h}px",
            )
            self.assertGreaterEqual(btn_w, req_w, f"Button '{btn.cget('text')}' width clipped: {btn_w} < {req_w}")
            self.assertGreaterEqual(btn_h, req_h, f"Button '{btn.cget('text')}' height clipped: {btn_h} < {req_h}")
            self.assertLessEqual(
                btn.winfo_x() + btn_w,
                parent.winfo_width(),
                f"Button '{btn.cget('text')}' overflows parent horizontally",
            )
            self.assertLessEqual(
                btn.winfo_y() + btn_h,
                parent.winfo_height(),
                f"Button '{btn.cget('text')}' overflows parent vertically",
            )

        # Header title fits cleanly inside header.
        labels = [w for w in header.winfo_children() if isinstance(w, tk.Label)]
        self.assertEqual(len(labels), 1)
        self.assertLessEqual(labels[0].winfo_reqheight(), header_h)

        # Treeview exists with theme-scoped style and both scrollbars inside table_card.
        trees = [w for w in _walk_widgets(table_cards[0]) if isinstance(w, ttk.Treeview)]
        scrolls = [w for w in _walk_widgets(table_cards[0]) if isinstance(w, ttk.Scrollbar)]
        self.assertEqual(len(trees), 1)
        self.assertEqual(len(scrolls), 2)
        self.assertEqual(trees[0].cget("style"), f"ClubConnect.{expected_theme_name}.Treeview")

    def _assert_popup_layout(self, parent_win, trigger_label, save_label, expected_entries, expected_combos):
        popup = self._open_popup(parent_win, trigger_label)
        try:
            self.assertEqual(len(_find_entries(popup)), expected_entries)
            self.assertEqual(len(_find_comboboxes(popup)), expected_combos)

            save_btn = next(b for b in _find_buttons(popup) if save_label in b.cget("text"))
            popup_w = popup.winfo_width()
            popup_h = popup.winfo_height()
            self.assertGreaterEqual(popup_w, popup.winfo_reqwidth())
            self.assertGreaterEqual(popup_h, popup.winfo_reqheight())
            self.assertTrue(save_btn.winfo_ismapped(), f"'{save_label}' button is not mapped.")

            btn_left = save_btn.winfo_rootx() - popup.winfo_rootx()
            btn_top = save_btn.winfo_rooty() - popup.winfo_rooty()
            btn_right = btn_left + save_btn.winfo_width()
            btn_bottom = btn_top + save_btn.winfo_height()

            self.assertGreaterEqual(btn_left, 0)
            self.assertGreaterEqual(btn_top, 0)
            self.assertLessEqual(btn_right, popup_w, f"'{save_label}' clipped horizontally: {btn_right} > {popup_w}")
            self.assertLessEqual(btn_bottom, popup_h, f"'{save_label}' clipped vertically: {btn_bottom} > {popup_h}")
            self.assertGreaterEqual(save_btn.winfo_width(), save_btn.winfo_reqwidth())
            self.assertGreaterEqual(save_btn.winfo_height(), save_btn.winfo_reqheight())

            # Ensure the Save button does not overlap any form input widget.
            for field_widget in (*_find_entries(popup), *_find_comboboxes(popup)):
                field_bottom = (field_widget.winfo_rooty() - popup.winfo_rooty()) + field_widget.winfo_height()
                self.assertLessEqual(
                    field_bottom,
                    btn_top,
                    f"Form widget bottom ({field_bottom}) overlaps '{save_label}' top ({btn_top}).",
                )
        finally:
            popup.destroy()

    def _assert_widget_colors(self, widget, theme, options):
        for option, theme_key in options.items():
            self.assertEqual(widget.cget(option), theme[theme_key], f"{widget}: {option}")

    def _assert_entry_colors(self, entry, theme):
        self._assert_widget_colors(entry, theme, {
            "bg": "entry_bg",
            "fg": "entry_fg",
            "insertbackground": "entry_fg",
            "highlightbackground": "button_bg",
            "highlightcolor": "button_hover_bg",
        })

    def _assert_button_colors(self, button, theme):
        self._assert_widget_colors(button, theme, {
            "bg": "button_bg",
            "fg": "button_fg",
            "activebackground": "button_hover_bg",
            "activeforeground": "button_hover_fg",
        })

    def _assert_button_hover_colors(self, button, theme):
        self.assertTrue(button.winfo_ismapped(), f"{button}: hover requires a mapped button")
        button.event_generate("<Enter>")
        button.update()
        self._assert_widget_colors(button, theme, {"bg": "button_hover_bg", "fg": "button_hover_fg"})
        button.event_generate("<Leave>")
        button.update()
        self._assert_widget_colors(button, theme, {"bg": "button_bg", "fg": "button_fg"})

    def _assert_popup_colors(self, window, trigger_label, save_label, theme):
        popup = self._open_popup(window, trigger_label)
        try:
            self._assert_widget_colors(popup, theme, {"bg": "bg"})
            for widget in _walk_widgets(popup):
                if isinstance(widget, tk.Frame):
                    self._assert_widget_colors(widget, theme, {"bg": "bg"})
                elif isinstance(widget, tk.Label):
                    self._assert_widget_colors(widget, theme, {"bg": "bg", "fg": "fg"})
            for entry in _find_entries(popup):
                self._assert_entry_colors(entry, theme)
            save_button = next(b for b in _find_buttons(popup) if b.cget("text") == save_label)
            self._assert_button_colors(save_button, theme)
            self._assert_button_hover_colors(save_button, theme)
        finally:
            popup.destroy()

    def test_create_button_optional_kwargs(self):
        btn_default = create_button(self.root, "Default", lambda: None)
        self.assertEqual(int(btn_default.cget("width")), 20)
        self.assertEqual(int(btn_default.cget("padx")), 10)
        self.assertEqual(int(btn_default.cget("pady")), 5)

        btn_custom = create_button(self.root, "Custom", lambda: None, width=None, height=2, padx=16, pady=9)
        self.assertEqual(int(btn_custom.cget("width")), 0)
        self.assertEqual(int(btn_custom.cget("height")), 2)
        self.assertEqual(int(btn_custom.cget("padx")), 16)
        self.assertEqual(int(btn_custom.cget("pady")), 9)

    def test_widget_helpers_use_explicit_theme_or_follow_global_theme(self):
        window = tk.Toplevel(self.root)
        self.assertEqual(tm.theme_mode, "light")
        default_entry = create_entry(window)
        default_button = create_button(window, "Default", lambda: None)
        dark_entry = create_entry(window, theme=tm.DARK_THEME)
        dark_button = create_button(window, "Dark", lambda: None, theme=tm.DARK_THEME)
        for widget in (default_entry, default_button, dark_entry, dark_button):
            widget.pack()
        window.update()

        self._assert_entry_colors(default_entry, tm.LIGHT_THEME)
        self._assert_button_colors(default_button, tm.LIGHT_THEME)
        self._assert_button_hover_colors(default_button, tm.LIGHT_THEME)
        self._assert_entry_colors(dark_entry, tm.DARK_THEME)
        self._assert_button_colors(dark_button, tm.DARK_THEME)
        self._assert_button_hover_colors(dark_button, tm.DARK_THEME)

        tm.theme_mode = "dark"
        self._assert_entry_colors(create_entry(window), tm.DARK_THEME)
        self._assert_button_colors(create_button(window, "Current", lambda: None), tm.DARK_THEME)
        self._assert_button_hover_colors(default_button, tm.DARK_THEME)

    def test_award_window_layout_and_theme_toggle(self):
        win = self._open_window(award_management.open_award_window)
        self._assert_main_layout(win, "light")
        self._assert_popup_layout(win, "Add Award", "Save Award", expected_entries=4, expected_combos=1)

        dark_win = self._toggle_theme_window(win)
        self._assert_main_layout(dark_win, "dark")
        dark_win.destroy()

    def test_member_window_layout_and_theme_toggle(self):
        win = self._open_window(member_management.open_member_window)
        self._assert_main_layout(win, "light")
        self._assert_popup_layout(win, "Add Member", "Save Member", expected_entries=9, expected_combos=0)

        dark_win = self._toggle_theme_window(win)
        self._assert_main_layout(dark_win, "dark")
        dark_win.destroy()

    def _assert_native_heading_colors(self, win, style, native_theme):
        tree = _find_treeview(win)
        heading_style = f"{tree.cget('style')}.Heading"
        self.assertIn(("active", "#1a1a1a"), style.map(heading_style, "foreground"))
        for state in ((), ("active",)):
            with self.subTest(theme=native_theme, window=win.title(), state=state):
                fg = style.lookup(heading_style, "foreground", state)
                self.assertTrue(fg, "Expected non-empty heading foreground.")
                self.assertNotIn(fg.lower(), {"#ffffff", "#fff", "white"})
                self.assertLess(_relative_luminance(win, fg), 0.35)

    def test_dark_mode_heading_foreground_readable_on_native_and_non_native_themes(self):
        style = ttk.Style(self.root)
        available = set(style.theme_names())

        # Native themes ignore custom heading background, so heading text must stay dark in dark mode.
        native_candidates = sorted(available & NATIVE_HEADING_THEMES)
        tm.theme_mode = "dark"
        if native_candidates:
            for native_theme in native_candidates:
                style.theme_use(native_theme)
                for opener in (award_management.open_award_window, member_management.open_member_window):
                    win = self._open_window(opener)
                    try:
                        self.assertEqual(style.theme_use(), native_theme, "Window must not switch global ttk theme.")
                        self._assert_native_heading_colors(win, style, native_theme)
                    finally:
                        win.destroy()
        else:
            # Fallback for headless Linux environments without native Windows/macOS ttk themes.
            with mock.patch.object(ttk.Style, "theme_use", return_value="vista"):
                for opener in (award_management.open_award_window, member_management.open_member_window):
                    win = self._open_window(opener)
                    try:
                        self._assert_native_heading_colors(win, style, "vista")
                    finally:
                        win.destroy()

        # Non-native themes (e.g. clam) support heading background, so header_bg/header_fg apply.
        non_native = next((t for t in ("clam", "alt", "default", "classic") if t in available), None)
        if non_native is not None:
            style.theme_use(non_native)
            for mode in ("light", "dark"):
                tm.theme_mode = mode
                theme = tm.get_theme()
                for opener in (award_management.open_award_window, member_management.open_member_window):
                    win = self._open_window(opener)
                    try:
                        tree = _find_treeview(win)
                        heading_style = f"{tree.cget('style')}.Heading"
                        for state in ((), ("active",)):
                            with self.subTest(theme=non_native, mode=mode, window=win.title(), state=state):
                                self.assertEqual(style.lookup(heading_style, "background", state), theme["header_bg"])
                                self.assertEqual(style.lookup(heading_style, "foreground", state), theme["header_fg"])
                    finally:
                        win.destroy()

    def test_theme_toggle_preserves_open_popup_drafts(self):
        cases = [
            (award_management, award_management.open_award_window, "Add Award", "Save Award", True),
            (member_management, member_management.open_member_window, "Add Member", "Save Member", False),
        ]
        for mod, opener, trigger_label, save_label, has_combo in cases:
            tm.theme_mode = "light"
            stored_rows = []

            def add_row(*args):
                stored_rows.append((len(stored_rows) + 1, *args))

            db_attr = "add_award" if has_combo else "add_member"
            get_attr = "get_all_awards" if has_combo else "get_all_members"

            with (
                mock.patch.object(mod.db, db_attr, side_effect=add_row) as add_mock,
                mock.patch.object(mod.db, get_attr, side_effect=lambda: list(stored_rows)),
                mock.patch.object(mod.messagebox, "showinfo") as info_mock,
            ):
                win = self._open_window(opener)
                popup = self._open_popup(win, trigger_label)
                rebuilt_win = None
                try:
                    entries = _find_entries(popup)
                    draft_values = [f"draft-{idx}" for idx in range(len(entries))]
                    for entry, val in zip(entries, draft_values):
                        entry.insert(0, val)

                    combos = _find_comboboxes(popup)
                    if has_combo:
                        self.assertEqual(len(combos), 1)
                        combos[0].set("1 - Alice Johnson")

                    rebuilt_win = self._toggle_theme_window(win)

                    self.assertFalse(bool(win.winfo_exists()), "Old parent window should be destroyed on theme switch.")
                    self.assertTrue(bool(popup.winfo_exists()), "Draft popup must survive parent theme switch.")
                    self.assertEqual([e.get() for e in entries], draft_values)
                    if has_combo:
                        self.assertEqual(combos[0].get(), "1 - Alice Johnson")

                    save_btn = next(b for b in _find_buttons(popup) if save_label in b.cget("text"))
                    save_btn.invoke()
                    rebuilt_win.update_idletasks()

                    self.assertEqual(add_mock.call_count, 1)
                    self.assertEqual(info_mock.call_count, 1)
                    self.assertFalse(bool(popup.winfo_exists()), "Popup should close cleanly after saving.")
                    rebuilt_tree = _find_treeview(rebuilt_win)
                    self.assertEqual(len(rebuilt_tree.get_children()), 1)
                finally:
                    if popup.winfo_exists():
                        popup.destroy()
                    if rebuilt_win is not None and rebuilt_win.winfo_exists():
                        rebuilt_win.destroy()
                    if win.winfo_exists():
                        win.destroy()

    def test_high_dpi_scaling_sidebar_and_popup_layout(self):
        try:
            for scale_multiplier in (1.0, 1.25, 1.5):
                self.root.tk.call("tk", "scaling", self.original_scaling * scale_multiplier)
                cases = [
                    (award_management.open_award_window, "Add Award", "Save Award", 4, 1),
                    (member_management.open_member_window, "Add Member", "Save Member", 9, 0),
                ]
                for opener, trigger_label, save_label, expected_entries, expected_combos in cases:
                    tm.theme_mode = "light"
                    win = self._open_window(opener)
                    try:
                        self._assert_main_layout(win, "light")
                        self._assert_popup_layout(
                            win, trigger_label, save_label, expected_entries, expected_combos
                        )
                        _, left_panel, _, right_panel = self._get_grid_panels(win)
                        for size in ("default", "minimum"):
                            if size == "minimum":
                                min_w, min_h = win.minsize()
                                win.geometry(f"{min_w}x{min_h}")
                                win.update()
                                self.assertEqual((win.winfo_width(), win.winfo_height()), (min_w, min_h))
                            self.assertEqual(left_panel.winfo_width(), right_panel.winfo_width())
                            for panel in (left_panel, right_panel):
                                for widget in panel.winfo_children():
                                    with self.subTest(
                                        scale=scale_multiplier, window=win.title(), size=size, widget=str(widget)
                                    ):
                                        self.assertTrue(widget.winfo_ismapped())
                                        width, height = widget.winfo_width(), widget.winfo_height()
                                        self.assertGreaterEqual(width, widget.winfo_reqwidth())
                                        self.assertGreaterEqual(height, widget.winfo_reqheight())
                                        self.assertLessEqual(widget.winfo_x() + width, panel.winfo_width())
                                        self.assertLessEqual(widget.winfo_y() + height, panel.winfo_height())
                    finally:
                        win.destroy()
        finally:
            self.root.tk.call("tk", "scaling", self.original_scaling)

    def test_dual_windows_isolated_treeview_styles_on_theme_switch(self):
        style = ttk.Style(self.root)
        light_style = "ClubConnect.light.Treeview"
        dark_style = "ClubConnect.dark.Treeview"
        cases = (
            (award_management.open_award_window, member_management.open_member_window, "Add Member", "Save Member"),
            (member_management.open_member_window, award_management.open_award_window, "Add Award", "Save Award"),
        )
        for switched_opener, sibling_opener, trigger_label, save_label in cases:
            with self.subTest(popup=trigger_label):
                tm.theme_mode = "light"
                switched_win = sibling_win = dark_win = None
                try:
                    switched_win = self._open_window(switched_opener)
                    sibling_win = self._open_window(sibling_opener)
                    sibling_tree = _find_treeview(sibling_win)
                    self.assertEqual(_find_treeview(switched_win).cget("style"), light_style)
                    self.assertEqual(sibling_tree.cget("style"), light_style)

                    light_colors = {
                        option: style.lookup(light_style, option)
                        for option in ("background", "fieldbackground", "foreground")
                    }
                    dark_win = self._toggle_theme_window(switched_win)
                    self.assertEqual(tm.theme_mode, "dark")
                    self.assertEqual(_find_treeview(dark_win).cget("style"), dark_style)
                    self.assertEqual(style.lookup(dark_style, "background"), tm.DARK_THEME["card_bg"])
                    self.assertEqual(style.lookup(dark_style, "foreground"), tm.DARK_THEME["fg"])

                    self.assertTrue(sibling_win.winfo_exists())
                    self.assertEqual(sibling_tree.cget("style"), light_style)
                    for option, color in light_colors.items():
                        self.assertEqual(style.lookup(light_style, option), color)
                    self._assert_popup_colors(sibling_win, trigger_label, save_label, tm.LIGHT_THEME)
                    for entry in _find_entries(sibling_win):
                        self._assert_entry_colors(entry, tm.LIGHT_THEME)
                    for button in _find_buttons(sibling_win):
                        self._assert_button_colors(button, tm.LIGHT_THEME)
                        self._assert_button_hover_colors(button, tm.LIGHT_THEME)

                    sibling_win = self._toggle_theme_window(sibling_win)
                    self.assertEqual(sibling_win.cget("bg"), tm.DARK_THEME["bg"])
                    self.assertEqual(_find_treeview(sibling_win).cget("style"), dark_style)

                    dark_win = self._toggle_theme_window(dark_win)
                    self.assertEqual(dark_win.cget("bg"), tm.LIGHT_THEME["bg"])
                    self.assertEqual(_find_treeview(dark_win).cget("style"), light_style)
                    self.assertEqual(sibling_win.cget("bg"), tm.DARK_THEME["bg"])
                    self.assertEqual(_find_treeview(sibling_win).cget("style"), dark_style)

                    sibling_win = self._toggle_theme_window(sibling_win)
                    self.assertEqual(sibling_win.cget("bg"), tm.LIGHT_THEME["bg"])
                    self.assertEqual(_find_treeview(sibling_win).cget("style"), light_style)
                finally:
                    for window in (dark_win, sibling_win, switched_win):
                        if window is not None and window.winfo_exists():
                            window.destroy()

    def test_treeview_column_widths_fit_all_headings(self):
        try:
            for scale_multiplier in (1.0, 1.5):
                self.root.tk.call("tk", "scaling", self.original_scaling * scale_multiplier)
                for opener in (award_management.open_award_window, member_management.open_member_window):
                    win = self._open_window(opener)
                    try:
                        # Also verify after narrowing window to minimum width.
                        min_w, min_h = win.minsize()
                        win.geometry(f"{min_w}x{min_h}")
                        win.update_idletasks()
                        win.update()

                        tree = _find_treeview(win)
                        heading_font = tkfont.Font(root=win, family="Helvetica", size=10, weight="bold")
                        for col in tree["columns"]:
                            required = heading_font.measure(col) + 24
                            actual_width = int(tree.column(col, "width"))
                            actual_minwidth = int(tree.column(col, "minwidth"))
                            self.assertGreaterEqual(
                                actual_minwidth,
                                required,
                                f"Column '{col}' minwidth {actual_minwidth} < {required} at {scale_multiplier}x",
                            )
                            self.assertGreaterEqual(
                                actual_width,
                                required,
                                f"Column '{col}' width {actual_width} < {required} at {scale_multiplier}x",
                            )
                    finally:
                        win.destroy()
        finally:
            self.root.tk.call("tk", "scaling", self.original_scaling)


if __name__ == "__main__":
    unittest.main()
