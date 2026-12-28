# ui/member_management.py

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, font as tkfont
from database import db_helper as db
from utils import theme_manager as tm
from utils.ui_helpers import create_entry, create_button
import pandas as pd

_live_refreshers = []


def _is_window_alive(win):
    try:
        return bool(win.winfo_exists())
    except tk.TclError:
        return False


def _refresh_open_windows():
    alive = []
    for win, refresher in list(_live_refreshers):
        if not _is_window_alive(win):
            continue
        try:
            refresher()
            alive.append((win, refresher))
        except tk.TclError:
            continue
    _live_refreshers[:] = alive


def _panel_required_height(panel):
    height = 0
    for child in panel.winfo_children():
        raw_pady = child.pack_info().get("pady", 0)
        padding = (raw_pady,) if isinstance(raw_pady, int) else panel.tk.splitlist(raw_pady)
        pad_y = sum(int(value) for value in padding)
        if len(padding) == 1:
            pad_y *= 2
        height += child.winfo_reqheight() + pad_y
    return height + 8  # Leave room for the panel border and a small layout margin.


def open_member_window():
    window_mode = tm.theme_mode
    theme = tm.get_theme()
    window = tk.Toplevel()
    window.title("Manage Members 👥 - ClubConnect")
    window.geometry("1400x850")
    window.minsize(1040, 620)
    window.config(bg=theme["bg"])
    window.resizable(True, True)

    sidebar_width = 250

    # Grid setup: fixed compact header row, flexible content row, symmetric sidebars
    window.grid_rowconfigure(0, weight=0)
    window.grid_rowconfigure(1, weight=1)
    window.grid_columnconfigure(0, weight=0, minsize=sidebar_width)
    window.grid_columnconfigure(1, weight=1)
    window.grid_columnconfigure(2, weight=0, minsize=sidebar_width)

    def switch_theme():
        tm.theme_mode = "dark" if window_mode == "light" else "light"
        window.destroy()
        open_member_window()

    # Scoped Treeview styling per theme mode so other pages and sibling windows are unaffected
    style = ttk.Style(window)
    style_prefix = f"ClubConnect.{window_mode}.Treeview"
    heading_style = f"{style_prefix}.Heading"
    row_font = tkfont.Font(root=window, family="Helvetica", size=10)
    heading_font = tkfont.Font(root=window, family="Helvetica", size=10, weight="bold")
    row_height = max(28, row_font.metrics("linespace") + 8)

    style.configure(
        style_prefix,
        background=theme["card_bg"],
        fieldbackground=theme["card_bg"],
        foreground=theme["fg"],
        rowheight=row_height,
        font=("Helvetica", 10),
        borderwidth=0,
        relief="flat",
    )
    style.map(
        style_prefix,
        background=[("selected", theme["button_bg"])],
        foreground=[("selected", theme["button_fg"])],
    )

    native_heading_themes = {"vista", "xpnative", "winnative", "aqua"}
    if style.theme_use() in native_heading_themes:
        style.configure(
            heading_style,
            foreground="#1a1a1a",
            font=("Helvetica", 10, "bold"),
            padding=(6, 6),
        )
        style.map(
            heading_style,
            foreground=[("active", "#1a1a1a")],
        )
    else:
        style.configure(
            heading_style,
            background=theme["header_bg"],
            foreground=theme["header_fg"],
            font=("Helvetica", 10, "bold"),
            padding=(6, 6),
        )
        style.map(
            heading_style,
            background=[("active", theme["header_bg"])],
            foreground=[("active", theme["header_fg"])],
        )

    # ====== Header ======
    header = tk.Frame(window, bg=theme["header_bg"], height=56)
    header.grid(row=0, column=0, columnspan=3, sticky="ew")
    header.pack_propagate(False)

    title = tk.Label(header, text="Manage Members 👥", font=("Helvetica", 18, "bold"),
                     bg=theme["header_bg"], fg=theme["header_fg"])
    title.pack(side="left", padx=16)

    theme_btn_frame = tk.Frame(header, bg=theme["header_fg"], padx=1, pady=1)
    theme_btn_frame.pack(side="right", padx=16)
    theme_btn = create_button(
        theme_btn_frame,
        "Toggle Dark/Light Mode 🌗",
        switch_theme,
        font_size=10,
        width=None,
        padx=14,
        pady=8,
        theme=theme,
    )
    theme_btn.pack()

    # ====== Left Panel (Search Area) ======
    left_panel = tk.Frame(
        window,
        bg=theme["panel_left"],
        width=sidebar_width,
        bd=0,
        highlightbackground=theme["card_shadow"],
        highlightthickness=1,
    )
    left_panel.grid(row=1, column=0, sticky="nsew", padx=(16, 8), pady=14)
    left_panel.pack_propagate(False)

    tk.Label(
        left_panel,
        text="Filters & Export",
        font=("Helvetica", 11, "bold"),
        anchor="w",
        bg=theme["panel_left"],
        fg=theme["fg"],
    ).pack(fill="x", padx=16, pady=(16, 6))

    tk.Label(
        left_panel,
        text="🔎 Search Name:",
        font=("Helvetica", 11),
        anchor="w",
        bg=theme["panel_left"],
        fg=theme["fg"],
    ).pack(fill="x", padx=16, pady=(8, 4))
    search_entry = create_entry(left_panel, width=18, font_size=11, theme=theme)
    search_entry.pack(fill="x", padx=16, pady=(0, 6))

    tk.Label(
        left_panel,
        text="🏫 Class:",
        font=("Helvetica", 11),
        anchor="w",
        bg=theme["panel_left"],
        fg=theme["fg"],
    ).pack(fill="x", padx=16, pady=(8, 4))
    class_var = tk.StringVar()
    class_dropdown = ttk.Combobox(
        left_panel,
        textvariable=class_var,
        values=["", "IX", "X", "XI", "XII"],
        font=("Helvetica", 11),
        width=16,
    )
    class_dropdown.pack(fill="x", padx=16, pady=(0, 6))

    tk.Label(
        left_panel,
        text="🏢 Section:",
        font=("Helvetica", 11),
        anchor="w",
        bg=theme["panel_left"],
        fg=theme["fg"],
    ).pack(fill="x", padx=16, pady=(8, 4))
    section_var = tk.StringVar()
    section_dropdown = ttk.Combobox(
        left_panel,
        textvariable=section_var,
        values=["", "A", "B", "C", "D", "E"],
        font=("Helvetica", 11),
        width=16,
    )
    section_dropdown.pack(fill="x", padx=16, pady=(0, 8))

    search_btn = create_button(
        left_panel, "Search 🔎", lambda: search_members(), font_size=11, width=None, padx=12, pady=8,
        theme=theme,
    )
    search_btn.pack(fill="x", padx=16, pady=(12, 6))

    reset_btn = create_button(
        left_panel, "Reset Fields 🔄", lambda: reset_fields(), font_size=11, width=None, padx=12, pady=8,
        theme=theme,
    )
    reset_btn.pack(fill="x", padx=16, pady=6)

    tk.Frame(left_panel, bg=theme["card_shadow"], height=1).pack(fill="x", padx=16, pady=16)

    export_btn = create_button(
        left_panel, "Export Members 📄", lambda: export_members(), font_size=11, width=None, padx=12, pady=8,
        theme=theme,
    )
    export_btn.pack(fill="x", padx=16, pady=6)

    # ====== Center Panel (Table with Scrollbars inside Card) ======
    center_panel = tk.Frame(window, bg=theme["bg"])
    center_panel.grid(row=1, column=1, sticky="nsew", padx=8, pady=14)

    center_panel.grid_rowconfigure(0, weight=1)
    center_panel.grid_columnconfigure(0, weight=1)

    table_card = tk.Frame(
        center_panel,
        bg=theme["card_bg"],
        bd=0,
        highlightbackground=theme["card_shadow"],
        highlightthickness=1,
    )
    table_card.grid(row=0, column=0, sticky="nsew")
    table_card.grid_rowconfigure(0, weight=1)
    table_card.grid_columnconfigure(0, weight=1)

    columns = ("ID", "Name", "Email", "Phone", "Gender", "Admission No", "Class", "Section", "Club")
    column_specs = {
        "ID": (48, 42),
        "Name": (125, 100),
        "Email": (155, 115),
        "Phone": (100, 85),
        "Gender": (66, 55),
        "Admission No": (92, 80),
        "Class": (56, 48),
        "Section": (58, 48),
        "Club": (100, 80),
    }

    tree_scroll_y = ttk.Scrollbar(table_card, orient="vertical")
    tree_scroll_x = ttk.Scrollbar(table_card, orient="horizontal")

    tree = ttk.Treeview(
        table_card,
        columns=columns,
        show="headings",
        style=style_prefix,
        yscrollcommand=tree_scroll_y.set,
        xscrollcommand=tree_scroll_x.set,
    )

    tree_scroll_y.config(command=tree.yview)
    tree_scroll_x.config(command=tree.xview)

    tree.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=(8, 0))
    tree_scroll_y.grid(row=0, column=1, sticky="ns", padx=(0, 6), pady=(8, 0))
    tree_scroll_x.grid(row=1, column=0, sticky="ew", padx=(8, 0), pady=(0, 6))

    for col in columns:
        base_width, base_minwidth = column_specs[col]
        heading_min_width = heading_font.measure(col) + 24
        col_minwidth = max(base_minwidth, heading_min_width)
        col_width = max(base_width, col_minwidth)
        tree.heading(col, text=col)
        tree.column(col, width=col_width, minwidth=col_minwidth, anchor="center", stretch=True)

    def refresh_table(data=None):
        for row in tree.get_children():
            tree.delete(row)
        if data is None:
            data = db.get_all_members()
        for member in data:
            tree.insert("", "end", values=member)

    _live_refreshers[:] = [(w, r) for w, r in _live_refreshers if _is_window_alive(w)]
    _live_refreshers.append((window, refresh_table))

    refresh_table()

    # ====== Right Panel (Action Buttons) ======
    right_panel = tk.Frame(
        window,
        bg=theme["panel_right"],
        width=sidebar_width,
        bd=0,
        highlightbackground=theme["card_shadow"],
        highlightthickness=1,
    )
    right_panel.grid(row=1, column=2, sticky="nsew", padx=(8, 16), pady=14)
    right_panel.pack_propagate(False)

    tk.Label(
        right_panel,
        text="Actions",
        font=("Helvetica", 11, "bold"),
        anchor="w",
        bg=theme["panel_right"],
        fg=theme["fg"],
    ).pack(fill="x", padx=16, pady=(16, 10))

    add_btn = create_button(
        right_panel, "Add Member ➕", lambda: add_member(), font_size=11, width=None, padx=12, pady=8,
        theme=theme,
    )
    add_btn.pack(fill="x", padx=16, pady=6)

    tk.Frame(right_panel, bg=theme["card_shadow"], height=1).pack(fill="x", padx=16, pady=12)

    delete_btn = create_button(
        right_panel, "Delete Member 🗑️", lambda: delete_member(), font_size=11, width=None, padx=12, pady=8,
        theme=theme,
    )
    delete_btn.pack(fill="x", padx=16, pady=6)

    delete_all_btn = create_button(
        right_panel, "Delete All Members 🗑️", lambda: delete_all_members(), font_size=11, width=None, padx=12, pady=8,
        theme=theme,
    )
    delete_all_btn.pack(fill="x", padx=16, pady=6)

    back_btn = create_button(
        right_panel, "⬅️ Back to Dashboard", lambda: window.destroy(), font_size=11, width=None, padx=12, pady=8,
        theme=theme,
    )
    back_btn.pack(side="bottom", fill="x", padx=16, pady=(8, 16))
    tk.Frame(right_panel, bg=theme["card_shadow"], height=1).pack(side="bottom", fill="x", padx=16, pady=(0, 8))

    # Measure sidebar widgets after creation so high-DPI scaling keeps sidebars symmetric without clipping
    window.update_idletasks()
    sidebar_widgets = (*left_panel.winfo_children(), *right_panel.winfo_children())
    max_req_w = max((w.winfo_reqwidth() for w in sidebar_widgets), default=0)
    sidebar_width = max(250, max_req_w + 40)
    left_panel.configure(width=sidebar_width)
    right_panel.configure(width=sidebar_width)
    window.grid_columnconfigure(0, minsize=sidebar_width)
    window.grid_columnconfigure(2, minsize=sidebar_width)

    header_req_h = max((w.winfo_reqheight() for w in header.winfo_children()), default=0)
    header_height = max(56, header_req_h + 12)
    header.configure(height=header_height)
    sidebar_req_h = max(_panel_required_height(left_panel), _panel_required_height(right_panel))
    min_height = max(620, header_height + sidebar_req_h + 28)  # 14 px of grid padding on each edge.
    window.minsize(max(1040, sidebar_width * 2 + 380), min_height)

    # ====== Functions ======
    def search_members():
        all_members = db.get_all_members()
        filtered = []
        for m in all_members:
            if (search_entry.get().lower() in m[1].lower()) and \
               (class_var.get() == "" or class_var.get() == m[7]) and \
               (section_var.get() == "" or section_var.get() == m[8]):
                filtered.append(m)
        refresh_table(filtered)

    def reset_fields():
        search_entry.delete(0, 'end')
        class_var.set("")
        section_var.set("")

    def add_member():
        add_window = tk.Toplevel()
        add_window.title("Add Member ➕")
        add_window.config(bg=theme["bg"])

        button_frame = tk.Frame(add_window, bg=theme["bg"])
        button_frame.pack(side="bottom", fill="x", padx=24, pady=(8, 20))

        form_frame = tk.Frame(add_window, bg=theme["bg"])
        form_frame.pack(side="top", fill="both", expand=True, padx=24, pady=(20, 8))

        tk.Label(
            form_frame,
            text="Add New Member",
            font=("Helvetica", 15, "bold"),
            anchor="w",
            bg=theme["bg"],
            fg=theme["fg"],
        ).pack(fill="x", pady=(0, 12))

        fields_frame = tk.Frame(form_frame, bg=theme["bg"])
        fields_frame.pack(fill="x")
        fields_frame.grid_columnconfigure(0, weight=1, uniform="form_col")
        fields_frame.grid_columnconfigure(1, weight=1, uniform="form_col")

        fields = ["Name", "Email", "Phone", "DOB", "Gender", "Admission No", "Class", "Section", "Club"]
        entries = {}

        for idx, field in enumerate(fields):
            if idx < 8:
                row = (idx // 2) * 2
                col = idx % 2
                pad = (0, 8) if col == 0 else (8, 0)
                colspan = 1
            else:
                row = 8
                col = 0
                pad = (0, 0)
                colspan = 2

            tk.Label(
                fields_frame,
                text=field,
                font=("Helvetica", 11),
                anchor="w",
                bg=theme["bg"],
                fg=theme["fg"],
            ).grid(row=row, column=col, columnspan=colspan, sticky="w", padx=pad, pady=(8, 3))
            entries[field] = create_entry(fields_frame, width=18, font_size=11, theme=theme)
            entries[field].grid(row=row + 1, column=col, columnspan=colspan, sticky="ew", padx=pad, pady=(0, 4))

        def save_member():
            values = [entries[f].get() for f in fields]
            if "" in values:
                messagebox.showerror("Error", "Please fill all fields!")
            else:
                db.add_member(*values)
                _refresh_open_windows()
                add_window.destroy()
                messagebox.showinfo("🎉 Success", "Member added!")

        save_btn = create_button(
            button_frame, "Save Member", save_member, font_size=11, width=None, padx=18, pady=9, theme=theme
        )
        save_btn.pack(fill="x")

        add_window.update_idletasks()
        popup_width = max(640, add_window.winfo_reqwidth() + 24)
        popup_height = max(510, add_window.winfo_reqheight() + 24)
        add_window.geometry(f"{popup_width}x{popup_height}")
        add_window.minsize(popup_width, popup_height)

    def delete_member():
        selected = tree.focus()
        if not selected:
            messagebox.showerror("Error", "Please select a member to delete!")
            return
        values = tree.item(selected, 'values')
        member_id = values[0]
        confirm = messagebox.askyesno("Confirm", f"Delete member {values[1]}?")
        if confirm:
            db.delete_member(member_id)
            refresh_table()
            messagebox.showinfo("🎯 Success", "Member deleted!")

    def delete_all_members():
        confirm = messagebox.askyesno("Confirm", "Are you sure you want to delete ALL members?")
        if confirm:
            db.clear_all_members()
            refresh_table()
            messagebox.showinfo("🎯 Success", "All members deleted!")

    def export_members():
        path = filedialog.asksaveasfilename(defaultextension=".xlsx",
                                            filetypes=[("Excel Files", "*.xlsx")])
        if path:
            all_members = db.get_all_members()
            df = pd.DataFrame(all_members, columns=["ID", "Name", "Email", "Phone", "Gender",
                                                     "Admission No", "Class", "Section", "Club"])
            df.to_excel(path, index=False)
            messagebox.showinfo("✅ Exported", f"Members exported to {path}")

    window.mainloop()
