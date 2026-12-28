"""Main-window layout, sidebar controls, and editing panels."""

import os
import sys
import tkinter as tk
from tkinter import ttk

from tkinter_icons import MaterialIcon
from tkinterdnd2 import DND_FILES

from .dialogs import _apply_dark_title_bar


class UIMixin:
    def _set_window_icon(self):
        if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
            path = os.path.join(sys._MEIPASS, "motaka.ico")
        else:
            path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "motaka.ico"
            )
        try:
            self.root.iconbitmap(default=path)
        except Exception:
            pass

    def _set_dark_title_bar(self):
        _apply_dark_title_bar(self.root)

    def _configure_styles(self):
        style = ttk.Style()
        style.configure("Sidebar.TButton", padding=(3, 3))
        style.configure("Accent.TButton", padding=(3, 3))

    def _build_ui(self):
        status_frame = tk.Frame(self.root, bg="#050505")
        status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        self.status = tk.StringVar(value="Open an image to start")
        tk.Label(
            status_frame,
            textvariable=self.status,
            anchor=tk.W,
            bg="#050505",
            fg="#e0e0e0",
        ).pack(side=tk.LEFT, padx=6, pady=3)
        self.zoom_var = tk.StringVar(value="")
        tk.Label(
            status_frame,
            textvariable=self.zoom_var,
            anchor=tk.E,
            bg="#050505",
            fg="#e0e0e0",
        ).pack(side=tk.RIGHT, padx=6, pady=3)

        tk.Frame(self.root, bg="#2a2a2a", height=1).pack(side=tk.BOTTOM, fill=tk.X)

        sidebar = tk.Frame(self.root, bg="#050505", padx=4, pady=4)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)

        self._add_icon_button(sidebar, "folder-open", "Open", self.open_image, "O")
        self._add_icon_button(sidebar, "content-save", "Save", self.save_image, "S")
        self._add_icon_button(
            sidebar, "folder-zip", "Compress", self.start_compress, "⇩"
        )
        ttk.Separator(sidebar, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=4)
        self._add_icon_button(sidebar, "undo", "Undo", self.undo, "U")
        self._add_icon_button(sidebar, "redo", "Redo", self.redo, "↷")
        self._add_icon_button(sidebar, "restore", "Reset", self.reset, "R")
        ttk.Separator(sidebar, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=4)
        self.filter_btn = self._add_icon_button(
            sidebar, "filter", "Filters", self.toggle_filter_panel, "F"
        )
        self.adjust_btn = self._add_icon_button(
            sidebar, "tune", "Adjustments", self.toggle_adjust_panel, "A"
        )
        ttk.Separator(sidebar, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=4)
        self.tool_buttons["crop"] = self._add_icon_button(
            sidebar, "crop", "Crop", self.start_crop, "C"
        )
        self.rotate_btn = self._add_icon_button(
            sidebar, "rotate-right", "Rotate", self.toggle_rotate_panel, "↻"
        )
        self._add_icon_button(
            sidebar, "image-size-select-large", "Resize", self.resize_dialog, "Sz"
        )
        self.tool_buttons["text"] = self._add_icon_button(
            sidebar, "format-text", "Text", self.start_text, "T"
        )
        self.tool_buttons["shape"] = self._add_icon_button(
            sidebar, "shape", "Shape", self.start_shape, "◇"
        )
        ttk.Separator(sidebar, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=4)
        self.tool_buttons["hand"] = self._add_hand_button(sidebar)
        ttk.Separator(sidebar, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=4)
        self._add_icon_button(sidebar, "magnify-plus", "Zoom in", self.zoom_in, "+")
        self._add_icon_button(sidebar, "magnify-minus", "Zoom out", self.zoom_out, "−")
        self._add_icon_button(sidebar, "fit-to-page-outline", "Fit", self.zoom_fit, "□")

        tk.Frame(self.root, bg="#2a2a2a", width=1).pack(side=tk.LEFT, fill=tk.Y)

        main = ttk.Frame(self.root)
        main.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=6, pady=6)

        self.canvas = tk.Canvas(main, bg="#0d0d0d", highlightthickness=0)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.canvas.bind("<ButtonPress-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)
        self.canvas.bind("<Configure>", lambda e: self.refresh())
        self.canvas.bind("<ButtonPress-2>", self.on_pan_start)
        self.canvas.bind("<B2-Motion>", self.on_pan_drag)
        self.canvas.bind("<ButtonRelease-2>", self.on_pan_end)
        self.canvas.bind("<Control-MouseWheel>", self.on_mouse_wheel)
        self.canvas.bind(
            "<Control-Button-4>",
            lambda e: self._zoom_to(self.user_zoom + 0.10, e.x, e.y),
        )
        self.canvas.bind(
            "<Control-Button-5>",
            lambda e: self._zoom_to(self.user_zoom - 0.10, e.x, e.y),
        )
        self.canvas.bind("<Motion>", self.on_mouse_move)

        try:
            self.canvas.drop_target_register(DND_FILES)
            self.canvas.dnd_bind("<<Drop>>", self._on_drop)
        except Exception:
            pass

        self._build_adjust_panel(main)
        self._build_filter_panel(main)
        self._build_rotate_panel(main)
        self._build_crop_action_bar()

    def _icon(self, name, size=18, color="#d4d4d4"):
        key = (name, size, color)
        if key in self._icons:
            return self._icons[key]
        try:
            ic = MaterialIcon(name, size=size, color=color)
        except Exception:
            ic = None
        self._icons[key] = ic
        return ic

    def _icon_image(self, icon_name):
        ic = self._icon(icon_name)
        if ic is None:
            return None
        for attr in ("image", "photo", "tk_image"):
            img = getattr(ic, attr, None)
            if img is not None:
                return img
        return None

    def _add_icon_button(self, parent, icon_name, tooltip, command, fallback_text):
        img = self._icon_image(icon_name)
        if img is not None:
            btn = ttk.Button(
                parent,
                image=img,
                command=command,
                style="Sidebar.TButton",
                takefocus=False,
            )
            btn._photo = img
        else:
            btn = ttk.Button(
                parent,
                text=fallback_text,
                command=command,
                style="Sidebar.TButton",
                takefocus=False,
            )
        btn.pack(fill=tk.X, pady=1)
        self._attach_tooltip(btn, tooltip)
        return btn

    def _add_hand_button(self, parent):
        img = self._icon_image("pan-tool")
        if img is not None:
            btn = ttk.Button(
                parent,
                image=img,
                command=self.toggle_hand,
                style="Sidebar.TButton",
                takefocus=False,
            )
            btn._photo = img
        else:
            btn = ttk.Button(
                parent,
                text="✋",
                command=self.toggle_hand,
                style="Sidebar.TButton",
                takefocus=False,
            )
        btn.pack(fill=tk.X, pady=1)
        self._attach_tooltip(btn, "Hand (H)")
        return btn

    def _attach_tooltip(self, widget, text):
        state = {"tip": None}

        def enter(_):
            if state["tip"] is not None:
                return
            x = widget.winfo_rootx() + widget.winfo_width() + 6
            y = widget.winfo_rooty() + 4
            tip = tk.Toplevel(widget)
            tip.wm_overrideredirect(True)
            tip.wm_geometry(f"+{x}+{y}")
            tk.Label(
                tip, text=text, bg="#3a3a3a", fg="#e6e6e6", padx=8, pady=4, bd=0
            ).pack()
            state["tip"] = tip

        def leave(_):
            if state["tip"] is not None:
                state["tip"].destroy()
                state["tip"] = None

        widget.bind("<Enter>", enter)
        widget.bind("<Leave>", leave)
        widget.bind("<ButtonPress>", leave)

    def _build_adjust_panel(self, parent):
        frame = ttk.LabelFrame(parent, text="Adjustments", padding=8)
        self.adjust_frame = frame
        self.adjust_visible = False

        for name in ("Brightness", "Contrast", "Saturation", "Sharpness"):
            lbl = ttk.Label(frame, text=f"{name}: 1.00", anchor=tk.W)
            lbl.pack(fill=tk.X)
            var = tk.DoubleVar(value=1.0)
            ttk.Scale(
                frame,
                from_=0.0,
                to=2.0,
                variable=var,
                orient=tk.HORIZONTAL,
                length=180,
                command=lambda v, n=name: self._on_adjust_change(n, v),
            ).pack(fill=tk.X, pady=(0, 6))
            self.adjust_vars[name] = var
            self.adjust_labels[name] = lbl

        btns = ttk.Frame(frame)
        btns.pack(fill=tk.X, pady=(4, 0))
        ttk.Button(btns, text="Apply", command=self.apply_adjustments).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(btns, text="Cancel", command=self.cancel_adjustments).pack(
            side=tk.LEFT, padx=2
        )

    def _build_filter_panel(self, parent):
        frame = ttk.LabelFrame(parent, text="Filters", padding=8)
        self.filter_frame = frame
        self.filter_visible = False

        for name in ("Grayscale", "Sepia", "Invert", "Edge Detect", "Emboss"):
            var = tk.BooleanVar(value=False)
            ttk.Checkbutton(
                frame,
                text=name,
                variable=var,
                command=lambda n=name: self._on_filter_change(n),
            ).pack(anchor=tk.W, pady=1)
            self.filter_vars[name] = var

        sliders = (
            ("Blur", 0.0, 10.0, 0.0),
            ("Posterize", 1.0, 8.0, 8.0),
            ("Pixelate", 1.0, 40.0, 1.0),
        )
        for name, lo, hi, default in sliders:
            if name == "Blur":
                lbl_text = f"{name}: {default:.1f}"
            else:
                lbl_text = f"{name}: {int(default)}"
            lbl = ttk.Label(frame, text=lbl_text, anchor=tk.W)
            lbl.pack(fill=tk.X, pady=(6, 0))
            self.filter_labels[name] = lbl
            var = tk.DoubleVar(value=default)
            ttk.Scale(
                frame,
                from_=lo,
                to=hi,
                variable=var,
                orient=tk.HORIZONTAL,
                length=180,
                command=lambda v, n=name: self._on_filter_change(n),
            ).pack(fill=tk.X, pady=(0, 4))
            self.filter_slider_vars[name] = var

        btns = ttk.Frame(frame)
        btns.pack(fill=tk.X, pady=(4, 0))
        ttk.Button(btns, text="Apply", command=self.apply_filters).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(btns, text="Cancel", command=self.cancel_filters).pack(
            side=tk.LEFT, padx=2
        )

    def _close_all_side_panels(self, except_panel=None):
        if except_panel != "adjust" and self.adjust_visible:
            self.adjust_frame.pack_forget()
            self.adjust_visible = False
            if self.adjust_btn is not None:
                self.adjust_btn.configure(style="Sidebar.TButton")
        if except_panel != "filter" and self.filter_visible:
            self.filter_frame.pack_forget()
            self.filter_visible = False
            if self.filter_btn is not None:
                self.filter_btn.configure(style="Sidebar.TButton")
        if except_panel != "rotate" and self.rotate_visible:
            self.rotate_frame.pack_forget()
            self.rotate_visible = False
            if self.rotate_btn is not None:
                self.rotate_btn.configure(style="Sidebar.TButton")

    def toggle_adjust_panel(self):
        if self.crop_mode:
            self.cancel_crop()
        self._close_all_side_panels(except_panel="adjust")
        self.adjust_visible = not self.adjust_visible
        if self.adjust_visible:
            self.adjust_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(6, 0))
            if self.adjust_btn is not None:
                self.adjust_btn.configure(style="Accent.TButton")
        else:
            self.adjust_frame.pack_forget()
            if self.adjust_btn is not None:
                self.adjust_btn.configure(style="Sidebar.TButton")

    def toggle_filter_panel(self):
        if self.crop_mode:
            self.cancel_crop()
        self._close_all_side_panels(except_panel="filter")
        self.filter_visible = not self.filter_visible
        if self.filter_visible:
            self.filter_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(6, 0))
            if self.filter_btn is not None:
                self.filter_btn.configure(style="Accent.TButton")
        else:
            self.filter_frame.pack_forget()
            if self.filter_btn is not None:
                self.filter_btn.configure(style="Sidebar.TButton")

    def _build_rotate_panel(self, parent):
        frame = ttk.LabelFrame(parent, text="Rotate", padding=8)
        self.rotate_frame = frame
        self.rotate_visible = False

        row = ttk.Frame(frame)
        row.pack(fill=tk.X, pady=(0, 4))
        ttk.Label(row, text="Angle:").pack(side=tk.LEFT, padx=(0, 6))
        self.rotate_angle_var = tk.DoubleVar(value=0.0)
        self.rotate_angle_entry_var = tk.StringVar(value="0.0")
        entry = ttk.Entry(row, textvariable=self.rotate_angle_entry_var, width=8)
        entry.pack(side=tk.LEFT)
        ttk.Label(row, text="°").pack(side=tk.LEFT, padx=(4, 0))

        self.rotate_angle_entry_var.trace_add("write", self._on_rotate_entry_change)

        ttk.Scale(
            frame,
            from_=-180,
            to=180,
            variable=self.rotate_angle_var,
            orient=tk.HORIZONTAL,
            length=180,
            command=self._on_rotate_slider_move,
        ).pack(fill=tk.X, pady=(4, 6))

        self.rotate_expand_var = tk.BooleanVar(value=True)
        expand_cb = ttk.Checkbutton(
            frame,
            text= "Expand (don't crop corners)",
            variable=self.rotate_expand_var,
            command=self._on_rotate_change,
        )
        expand_cb.pack(anchor=tk.W, pady=(4, 6))
        self._attach_tooltip(expand_cb, "Expand canvas to fit rotated image")

        btns = ttk.Frame(frame)
        btns.pack(fill=tk.X, pady=(4, 0))
        ttk.Button(btns, text="Apply", command=self.apply_rotation).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(btns, text="Cancel", command=self.cancel_rotation).pack(
            side=tk.LEFT, padx=2
        )

    def toggle_rotate_panel(self):
        if self.crop_mode:
            self.cancel_crop()
        self._close_all_side_panels(except_panel="rotate")
        self.rotate_visible = not self.rotate_visible
        if self.rotate_visible:
            self.rotate_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(6, 0))
            if self.rotate_btn is not None:
                self.rotate_btn.configure(style="Accent.TButton")
        else:
            self.rotate_frame.pack_forget()
            if self.rotate_btn is not None:
                self.rotate_btn.configure(style="Sidebar.TButton")

    def _on_rotate_slider_move(self, value):
        if self._rotate_syncing:
            return
        try:
            v = float(value)
        except (ValueError, tk.TclError):
            return
        self._rotate_syncing = True
        try:
            self.rotate_angle_entry_var.set(f"{v:.1f}")
        finally:
            self._rotate_syncing = False
        self._on_rotate_change()

    def _on_rotate_entry_change(self, *args):
        if self._rotate_syncing:
            return
        text = self.rotate_angle_entry_var.get().strip()
        if not text or text in ("-", ".", "-."):
            return
        try:
            v = float(text)
        except ValueError:
            return
        clamped = max(-180.0, min(180.0, v))
        if clamped != v:
            self._rotate_syncing = True
            try:
                self.rotate_angle_entry_var.set(f"{clamped:.1f}")
            finally:
                self._rotate_syncing = False
        self._rotate_syncing = True
        try:
            self.rotate_angle_var.set(clamped)
        finally:
            self._rotate_syncing = False
        self._on_rotate_change()

    def _build_crop_action_bar(self):
        bar = tk.Frame(self.root, bg="#050505")
        self.crop_action_bar = bar
        check_img = self._icon_image("check")
        close_img = self._icon_image("close")
        if check_img is not None:
            btn = ttk.Button(
                bar,
                image=check_img,
                command=self.apply_crop,
                style="Sidebar.TButton",
                takefocus=False,
            )
            btn._photo = check_img
        else:
            btn = ttk.Button(
                bar,
                text="✓",
                command=self.apply_crop,
                style="Sidebar.TButton",
                takefocus=False,
            )
        btn.pack(side=tk.LEFT, padx=(0, 2))
        self._attach_tooltip(btn, "Apply crop")
        if close_img is not None:
            btn = ttk.Button(
                bar,
                image=close_img,
                command=self.cancel_crop,
                style="Sidebar.TButton",
                takefocus=False,
            )
            btn._photo = close_img
        else:
            btn = ttk.Button(
                bar,
                text="✗",
                command=self.cancel_crop,
                style="Sidebar.TButton",
                takefocus=False,
            )
        btn.pack(side=tk.LEFT)
        self._attach_tooltip(btn, "Cancel crop")

    def _show_crop_action_bar(self):
        if self.crop_action_bar is None:
            return
        self.root.update_idletasks()
        crop_btn = self.tool_buttons["crop"]
        bar_h = self.crop_action_bar.winfo_reqheight()
        x = (
            crop_btn.winfo_rootx()
            - self.root.winfo_rootx()
            + crop_btn.winfo_width()
            + 4
        )
        y = (
            crop_btn.winfo_rooty()
            - self.root.winfo_rooty()
            + (crop_btn.winfo_height() - bar_h) // 2
        )
        self.crop_action_bar.place(x=x, y=y)
        self.crop_action_bar.lift()

    def _hide_crop_action_bar(self):
        if self.crop_action_bar is not None:
            self.crop_action_bar.place_forget()

