import math
import ctypes
import sys
import os
from io import BytesIO
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser

import sv_ttk
from tkinter_icons import MaterialIcon
from tkinterdnd2 import TkinterDnD, DND_FILES

from PIL import Image, ImageDraw, ImageFont, ImageFilter
from PIL import ImageEnhance, ImageOps, ImageTk

try:
    import pyi_splash
except ImportError:
    pyi_splash = None

try:
    import pywinstyles
except ImportError:
    pywinstyles = None


def _enhance(img, kind, factor):
    if img.mode == "RGBA":
        r, g, b, a = img.split()
        rgb = Image.merge("RGB", (r, g, b))
        rgb = _enhance_rgb(rgb, kind, factor)
        r2, g2, b2 = rgb.split()
        return Image.merge("RGBA", (r2, g2, b2, a))
    return _enhance_rgb(img, kind, factor)


def _enhance_rgb(img, kind, factor):
    if kind == "Brightness":
        return ImageEnhance.Brightness(img).enhance(factor)
    if kind == "Contrast":
        return ImageEnhance.Contrast(img).enhance(factor)
    if kind == "Saturation":
        return ImageEnhance.Color(img).enhance(factor)
    if kind == "Sharpness":
        return ImageEnhance.Sharpness(img).enhance(factor)
    return img


def _apply_dark_title_bar(win):
    if pywinstyles is None:
        return
    try:
        version = sys.getwindowsversion()
        if version.major == 10 and version.build >= 22000:
            pywinstyles.change_header_color(win, "#0d0d0d")
            pywinstyles.change_title_color(win, "#e0e0e0")
            pywinstyles.change_border_color(win, "#2a2a2a")
        elif version.major == 10:
            pywinstyles.apply_style(win, "dark")
            win.wm_attributes("-alpha", 0.99)
            win.wm_attributes("-alpha", 1)
    except Exception:
        pass


def _finalize_dialog(dialog, parent):
    dialog.update_idletasks()
    px, py = parent.winfo_rootx(), parent.winfo_rooty()
    pw, ph = parent.winfo_width(), parent.winfo_height()
    w, h = dialog.winfo_width(), dialog.winfo_height()
    dialog.geometry(f"+{px + (pw - w) // 2}+{py + (ph - h) // 2}")
    dialog.deiconify()
    _apply_dark_title_bar(dialog)
    dialog.grab_set()
    dialog.wait_window()


class TextDialog(tk.Toplevel):
    def __init__(
        self,
        parent,
        text="",
        size=30,
        color="red",
        bold=False,
        italic=False,
        outline=False,
    ):
        super().__init__(parent)
        self.withdraw()
        self.title("Add Text")
        self.transient(parent)
        self.result = None

        ttk.Label(self, text="Text:").grid(row=0, column=0, sticky=tk.W, padx=8, pady=6)
        self.text_var = tk.StringVar(value=text)
        entry = ttk.Entry(self, textvariable=self.text_var, width=32)
        entry.grid(row=0, column=1, sticky=tk.W, padx=8, pady=6)
        self.after_idle(entry.focus_set)

        ttk.Label(self, text="Font size:").grid(
            row=1, column=0, sticky=tk.W, padx=8, pady=6
        )
        self.size_var = tk.IntVar(value=size)
        ttk.Spinbox(self, from_=1, to=500, textvariable=self.size_var, width=10).grid(
            row=1, column=1, sticky=tk.W, padx=8, pady=6
        )

        ttk.Label(self, text="Color:").grid(
            row=2, column=0, sticky=tk.W, padx=8, pady=6
        )
        self.color_var = tk.StringVar(value=color)
        self.color_btn = tk.Button(
            self,
            text="Choose…",
            width=12,
            bg=color,
            fg="white",
            command=self._pick_color,
        )
        self.color_btn.grid(row=2, column=1, sticky=tk.W, padx=8, pady=6)

        style_row = ttk.Frame(self)
        style_row.grid(row=3, column=0, columnspan=2, sticky=tk.W, padx=8, pady=6)
        self.bold_var = tk.BooleanVar(value=bold)
        self.italic_var = tk.BooleanVar(value=italic)
        self.outline_var = tk.BooleanVar(value=outline)
        ttk.Checkbutton(style_row, text="Bold", variable=self.bold_var).pack(
            side=tk.LEFT, padx=(0, 10)
        )
        ttk.Checkbutton(style_row, text="Italic", variable=self.italic_var).pack(
            side=tk.LEFT, padx=(0, 10)
        )
        ttk.Checkbutton(style_row, text="Outline", variable=self.outline_var).pack(
            side=tk.LEFT
        )

        btn = ttk.Frame(self)
        btn.grid(row=4, column=0, columnspan=2, pady=10)
        ttk.Button(btn, text="OK", command=self._ok).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn, text="Cancel", command=self._cancel).pack(side=tk.LEFT, padx=4)

        self.bind("<Return>", lambda e: self._ok())
        self.bind("<Escape>", lambda e: self._cancel())

        _finalize_dialog(self, parent)

    def _pick_color(self):
        c = colorchooser.askcolor(
            color=self.color_var.get(), parent=self, title="Text color"
        )[1]
        if c:
            self.color_var.set(c)
            self.color_btn.config(bg=c)

    def _ok(self):
        text = self.text_var.get().strip()
        if not text:
            messagebox.showwarning("Add Text", "Please enter some text.", parent=self)
            return
        try:
            size = int(self.size_var.get())
            if size < 1:
                raise ValueError
        except (ValueError, tk.TclError):
            messagebox.showwarning(
                "Add Text", "Size must be a positive integer.", parent=self
            )
            return
        self.result = (
            text,
            size,
            self.color_var.get(),
            self.bold_var.get(),
            self.italic_var.get(),
            self.outline_var.get(),
        )
        self.destroy()

    def _cancel(self):
        self.destroy()


class ShapeDialog(tk.Toplevel):
    def __init__(self, parent, shape="Rectangle", color="yellow", width=3, fill=False):
        super().__init__(parent)
        self.withdraw()
        self.title("Draw Shape")
        self.transient(parent)
        self.result = None

        ttk.Label(self, text="Shape:").grid(
            row=0, column=0, sticky=tk.W, padx=8, pady=6
        )
        self.shape_var = tk.StringVar(value=shape)
        cb = ttk.Combobox(self, textvariable=self.shape_var, state="readonly", width=12)
        cb["values"] = ("Rectangle", "Ellipse", "Line", "Arrow")
        cb.grid(row=0, column=1, padx=8, pady=6)

        ttk.Label(self, text="Color:").grid(
            row=1, column=0, sticky=tk.W, padx=8, pady=6
        )
        self.color_var = tk.StringVar(value=color)
        self.color_btn = tk.Button(
            self,
            text="Choose…",
            width=12,
            bg=color,
            fg="white",
            command=self._pick_color,
        )
        self.color_btn.grid(row=1, column=1, padx=8, pady=6)

        ttk.Label(self, text="Width:").grid(
            row=2, column=0, sticky=tk.W, padx=8, pady=6
        )
        self.width_var = tk.IntVar(value=width)
        ttk.Spinbox(self, from_=1, to=30, textvariable=self.width_var, width=10).grid(
            row=2, column=1, padx=8, pady=6
        )

        self.fill_var = tk.BooleanVar(value=fill)
        ttk.Checkbutton(
            self, text="Fill (Rectangle/Ellipse only)", variable=self.fill_var
        ).grid(row=3, column=0, columnspan=2, sticky=tk.W, padx=8, pady=6)

        btn = ttk.Frame(self)
        btn.grid(row=4, column=0, columnspan=2, pady=10)
        ttk.Button(btn, text="OK", command=self._ok).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn, text="Cancel", command=self._cancel).pack(side=tk.LEFT, padx=4)

        self.bind("<Return>", lambda e: self._ok())
        self.bind("<Escape>", lambda e: self._cancel())

        _finalize_dialog(self, parent)

    def _pick_color(self):
        c = colorchooser.askcolor(
            color=self.color_var.get(), parent=self, title="Shape color"
        )[1]
        if c:
            self.color_var.set(c)
            self.color_btn.config(bg=c)

    def _ok(self):
        try:
            w = int(self.width_var.get())
            if w < 1:
                raise ValueError
        except (ValueError, tk.TclError):
            messagebox.showwarning(
                "Draw Shape", "Width must be a positive integer.", parent=self
            )
            return
        self.result = (
            self.shape_var.get(),
            self.color_var.get(),
            w,
            self.fill_var.get(),
        )
        self.destroy()

    def _cancel(self):
        self.destroy()


class ConfirmDialog(tk.Toplevel):
    def __init__(self, parent, title="Unsaved Changes", message=""):
        super().__init__(parent)
        self.withdraw()
        self.title(title)
        self.transient(parent)
        self.result = None

        ttk.Label(self, text=message, justify=tk.LEFT).pack(padx=20, pady=(16, 12))

        btn = ttk.Frame(self)
        btn.pack(pady=(0, 14))
        ttk.Button(btn, text="Save", command=lambda: self._choose(True)).pack(
            side=tk.LEFT, padx=4
        )
        ttk.Button(btn, text="Don't Save", command=lambda: self._choose(False)).pack(
            side=tk.LEFT, padx=4
        )
        ttk.Button(btn, text="Cancel", command=lambda: self._choose(None)).pack(
            side=tk.LEFT, padx=4
        )

        self.bind("<Return>", lambda e: self._choose(True))
        self.bind("<Escape>", lambda e: self._choose(None))

        _finalize_dialog(self, parent)

    def _choose(self, value):
        self.result = value
        self.destroy()


class NumberDialog(tk.Toplevel):
    def __init__(
        self,
        parent,
        title,
        prompt,
        initialvalue=0,
        minvalue=None,
        maxvalue=None,
        is_float=False,
    ):
        super().__init__(parent)
        self.withdraw()
        self.title(title)
        self.transient(parent)
        self.result = None
        self.is_float = is_float
        self.minvalue = minvalue
        self.maxvalue = maxvalue

        ttk.Label(self, text=prompt).pack(padx=20, pady=(16, 8))

        self.value_var = tk.StringVar(value=str(initialvalue))
        entry = ttk.Entry(self, textvariable=self.value_var, width=15)
        entry.pack(padx=20, pady=6)
        self.after_idle(entry.focus_set)
        self.after_idle(lambda: entry.select_range(0, tk.END))

        self.error_var = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.error_var, foreground="red").pack(padx=20)

        btn = ttk.Frame(self)
        btn.pack(pady=(6, 14))
        ttk.Button(btn, text="OK", command=self._ok).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn, text="Cancel", command=self._cancel).pack(side=tk.LEFT, padx=4)

        self.bind("<Return>", lambda e: self._ok())
        self.bind("<Escape>", lambda e: self._cancel())

        _finalize_dialog(self, parent)

    def _ok(self):
        raw = self.value_var.get().strip()
        try:
            val = float(raw) if self.is_float else int(raw)
        except (ValueError, tk.TclError):
            self.error_var.set("Please enter a valid number.")
            return
        if self.minvalue is not None and val < self.minvalue:
            self.error_var.set(f"Value must be at least {self.minvalue}.")
            return
        if self.maxvalue is not None and val > self.maxvalue:
            self.error_var.set(f"Value must be at most {self.maxvalue}.")
            return
        self.result = val
        self.destroy()

    def _cancel(self):
        self.destroy()


class WarningDialog(tk.Toplevel):
    def __init__(self, parent, title="Warning", message="", confirm_text="Continue"):
        super().__init__(parent)
        self.withdraw()
        self.title(title)
        self.transient(parent)
        self.result = None

        ttk.Label(self, text=message, justify=tk.LEFT).pack(padx=20, pady=(16, 12))

        btn = ttk.Frame(self)
        btn.pack(pady=(0, 14))
        ttk.Button(btn, text=confirm_text, command=lambda: self._choose(True)).pack(
            side=tk.LEFT, padx=4
        )
        ttk.Button(btn, text="Cancel", command=lambda: self._choose(None)).pack(
            side=tk.LEFT, padx=4
        )

        self.bind("<Escape>", lambda e: self._choose(None))

        _finalize_dialog(self, parent)

    def _choose(self, value):
        self.result = value
        self.destroy()


class CompressDialog(tk.Toplevel):
    def __init__(self, parent, app, img):
        super().__init__(parent)
        self.withdraw()
        self.title("Compress Image")
        self.transient(parent)
        self.app = app
        self.img = img
        self._update_job = None
        self._max_size = None
        self._preview_photo = None

        ttk.Label(self, text="Format:").grid(
            row=0, column=0, sticky=tk.W, padx=12, pady=(12, 4)
        )
        self.format_var = tk.StringVar(value="JPEG")
        cb = ttk.Combobox(
            self,
            textvariable=self.format_var,
            state="readonly",
            values=("JPEG", "WebP"),
            width=10,
        )
        cb.grid(row=0, column=1, sticky=tk.W, padx=12, pady=(12, 4))
        cb.bind("<<ComboboxSelected>>", lambda e: self._on_format_change())

        ttk.Label(self, text="Quality:").grid(
            row=1, column=0, sticky=tk.W, padx=12, pady=4
        )
        qframe = ttk.Frame(self)
        qframe.grid(row=1, column=1, sticky=tk.EW, padx=12, pady=4)
        self.quality_var = tk.IntVar(value=85)
        ttk.Scale(
            qframe,
            from_=1,
            to=100,
            variable=self.quality_var,
            orient=tk.HORIZONTAL,
            length=200,
            command=self._on_quality_change,
        ).pack(side=tk.LEFT)
        self.quality_label = ttk.Label(qframe, text="85", width=4)
        self.quality_label.pack(side=tk.LEFT, padx=(6, 0))

        self.size_var = tk.StringVar(value="")
        ttk.Label(
            self, textvariable=self.size_var, justify=tk.LEFT, wraplength=380
        ).grid(row=2, column=0, columnspan=2, sticky=tk.W, padx=12, pady=(8, 4))

        self.preview_canvas = tk.Canvas(
            self, width=320, height=240, bg="#1a1a1a", highlightthickness=0
        )
        self.preview_canvas.grid(row=3, column=0, columnspan=2, padx=12, pady=6)

        ttk.Label(self, text="Preview (100% center crop)", foreground="#888").grid(
            row=4, column=0, columnspan=2, pady=(0, 6)
        )

        btn = ttk.Frame(self)
        btn.grid(row=5, column=0, columnspan=2, pady=(4, 12))
        ttk.Button(btn, text="Save As...", command=self._save).pack(
            side=tk.LEFT, padx=4
        )
        ttk.Button(btn, text="Cancel", command=self._cancel).pack(side=tk.LEFT, padx=4)

        self.bind("<Escape>", lambda e: self._cancel())

        self._update_all()

        _finalize_dialog(self, parent)

    def _on_format_change(self):
        self._max_size = None
        self._schedule_update()

    def _on_quality_change(self, v):
        q = int(float(v))
        self.quality_label.config(text=str(q))
        self._schedule_update()

    def _schedule_update(self):
        if self._update_job:
            self.after_cancel(self._update_job)
        self._update_job = self.after(100, self._do_update)

    def _do_update(self):
        self._update_job = None
        self._update_all()

    def _update_all(self):
        fmt = self.format_var.get()
        q = int(self.quality_var.get())
        try:
            data = self.app._encode_bytes(self.img, fmt, q)
        except Exception as e:
            self.size_var.set(f"Error: {e}")
            return
        new_size = len(data)
        if self._max_size is None:
            try:
                self._max_size = len(self.app._encode_bytes(self.img, fmt, 100))
            except Exception:
                self._max_size = 0
        lines = [f"Estimated size: {self._fmt_size(new_size)}"]
        if self._max_size > 0 and new_size < self._max_size:
            saved = (1 - new_size / self._max_size) * 100
            lines.append(
                f"At quality 100: {self._fmt_size(self._max_size)}  ({saved:.0f}% saved)"
            )
        if fmt == "JPEG" and self.app._has_transparency(self.img):
            lines.append("⚠ JPEG fills transparent areas with white")
        self.size_var.set("\n".join(lines))
        self._update_preview(data)

    def _fmt_size(self, n):
        if n < 1024:
            return f"{n} B"
        if n < 1024 * 1024:
            return f"{n / 1024:.1f} KB"
        return f"{n / 1024 / 1024:.2f} MB"

    def _update_preview(self, data):
        try:
            preview = Image.open(BytesIO(data)).convert("RGBA")
        except Exception:
            return
        cw, ch = 320, 240
        pw, ph = preview.size
        if pw > cw or ph > ch:
            left = max(0, (pw - cw) // 2)
            top = max(0, (ph - ch) // 2)
            right = min(pw, left + cw)
            bottom = min(ph, top + ch)
            preview = preview.crop((left, top, right, bottom))
        bg = Image.new("RGB", (cw, ch), (26, 26, 26))
        x = (cw - preview.width) // 2
        y = (ch - preview.height) // 2
        if preview.mode == "RGBA":
            bg.paste(preview, (x, y), preview)
        else:
            bg.paste(preview, (x, y))
        self._preview_photo = ImageTk.PhotoImage(bg)
        self.preview_canvas.delete("all")
        self.preview_canvas.create_image(0, 0, anchor=tk.NW, image=self._preview_photo)

    def _save(self):
        fmt = self.format_var.get()
        q = int(self.quality_var.get())
        ext_map = {"JPEG": ".jpg", "WebP": ".webp"}
        ext = ext_map.get(fmt, ".jpg")
        filetypes_map = {
            "JPEG": [("JPEG", "*.jpg *.jpeg"), ("All files", "*.*")],
            "WebP": [("WebP", "*.webp"), ("All files", "*.*")],
        }
        path = filedialog.asksaveasfilename(
            parent=self,
            defaultextension=ext,
            filetypes=filetypes_map.get(fmt, [("All files", "*.*")]),
        )
        if not path:
            return
        img = self.app.current_image
        if fmt == "JPEG" and self.app._has_transparency(img):
            dlg = WarningDialog(
                self,
                "Transparency Warning",
                "JPEG does not support transparency.\n"
                "Transparent areas will be filled with white.\n\n"
                "For transparency, use WebP instead.",
                confirm_text="Save anyway",
            )
            if dlg.result is None:
                return
        try:
            if fmt == "JPEG":
                self.app._flatten_rgb(img).save(path, quality=q)
            elif fmt == "WebP":
                img.save(path, quality=q)
        except Exception as e:
            messagebox.showerror("Save Failed", str(e), parent=self)
            return
        self.app._dirty = False
        self.app.status.set(f"Saved (compressed): {path}")
        self.destroy()

    def _cancel(self):
        self.destroy()


class Motaka:
    def __init__(self, root):
        self.root = root
        root.title("Motaka")
        root.state("zoomed")
        self._set_window_icon()
        sv_ttk.set_theme("dark")
        self._set_dark_title_bar()

        self.current_image = None
        self.original = None
        self.undo_stack = []
        self.redo_stack = []
        self.photo = None
        self.image_item_id = None

        self.scale = 1.0
        self.offset_x = self.offset_y = 0
        self.user_zoom = 1.0
        self.pan_x = self.pan_y = 0
        self.pan_anchor = None

        self.crop_mode = False
        self.crop_start = None
        self.crop_rect = None
        self.crop_rect_img = None
        self._crop_dragging = None
        self._crop_drag_orig = None
        self.crop_action_bar = None
        self.text_mode = False
        self.pending_text = ""
        self.pending_font_size = 30
        self.pending_color = "red"
        self.pending_bold = False
        self.pending_italic = False
        self.pending_outline = False
        self.shape_mode = False
        self.shape_type = "Rectangle"
        self.shape_color = "yellow"
        self.shape_width = 3
        self.shape_fill = False
        self.shape_start = None
        self.shape_preview = None

        self.hand_mode = False

        self.adjust_base = None
        self.adjusting = False
        self.adjust_vars = {}
        self.adjust_labels = {}
        self._adjust_job = None

        self.filter_base = None
        self.filtering = False
        self.filter_vars = {}
        self.filter_slider_vars = {}
        self.filter_labels = {}
        self._filter_job = None
        self._filter_pre_dirty = False
        self.filter_frame = None
        self.filter_visible = False

        self.rotate_base = None
        self.rotating = False
        self._rotate_job = None
        self._rotate_pre_dirty = False
        self.rotate_frame = None
        self.rotate_visible = False
        self.rotate_btn = None
        self._rotate_syncing = False
        self.rotate_angle_var = None
        self.rotate_angle_entry_var = None
        self.rotate_expand_var = None

        self._icons = {}
        self.tool_buttons = {}
        self.filter_btn = None
        self.hand_btn = None
        self.adjust_btn = None
        self.adjust_frame = None
        self.adjust_visible = False
        self._checker_cache = {}
        self._dirty = False
        self._adjust_pre_dirty = False

        self._configure_styles()
        self._build_ui()
        self._bind_shortcuts()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _set_window_icon(self):
        if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
            path = os.path.join(sys._MEIPASS, "motaka.ico")
        else:
            path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "motaka.ico"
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

    def _on_rotate_change(self):
        if self.current_image is None:
            return
        self._commit_pending_adjustments()
        self._commit_pending_filters()
        if not self.rotating:
            self.rotate_base = self.current_image.copy()
            self.rotating = True
            self._rotate_pre_dirty = self._dirty
            self._dirty = True
        if self._rotate_job:
            self.root.after_cancel(self._rotate_job)
        self._rotate_job = self.root.after(30, self._update_rotate_preview)

    def _update_rotate_preview(self):
        self._rotate_job = None
        if not self.rotating or self.rotate_base is None:
            return
        try:
            angle = self.rotate_angle_var.get()
        except (tk.TclError, ValueError):
            return
        expand = self.rotate_expand_var.get()
        rotated = self.rotate_base.rotate(-angle, expand=expand, resample=Image.BICUBIC)
        self.current_image = rotated
        self.refresh()

    def _reset_rotate_state(self):
        if self._rotate_job:
            self.root.after_cancel(self._rotate_job)
            self._rotate_job = None
        self.rotating = False
        self.rotate_base = None
        self._rotate_syncing = True
        try:
            self.rotate_angle_var.set(0.0)
            self.rotate_angle_entry_var.set("0.0")
            self.rotate_expand_var.set(True)
        finally:
            self._rotate_syncing = False

    def apply_rotation(self):
        if not self.rotating:
            return
        if self._rotate_job:
            self.root.after_cancel(self._rotate_job)
            self._rotate_job = None
        self._update_rotate_preview()
        try:
            angle = self.rotate_angle_var.get()
        except (tk.TclError, ValueError):
            angle = 0
        if abs(angle) < 0.01:
            self.current_image = self.rotate_base
            self._dirty = self._rotate_pre_dirty
            self._reset_rotate_state()
            self.refresh()
            self.status.set("No rotation applied")
            return
        self.undo_stack.append(self.rotate_base)
        if len(self.undo_stack) > 25:
            self.undo_stack.pop(0)
        self.redo_stack.clear()
        self._reset_rotate_state()
        self.pan_x = self.pan_y = 0
        self.refresh()
        self.status.set(f"Rotated {angle:.1f}°")

    def cancel_rotation(self):
        if not self.rotating:
            return
        self.current_image = self.rotate_base
        self._dirty = self._rotate_pre_dirty
        self._reset_rotate_state()
        self.refresh()
        self.status.set("Rotation cancelled")

    def _commit_pending_rotation(self):
        if self.rotating and self.rotate_base is not None:
            self.apply_rotation()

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

    def cancel_crop(self):
        if not self.crop_mode:
            return
        self.crop_mode = False
        self.crop_rect_img = None
        self._crop_dragging = None
        self._crop_drag_orig = None
        self.canvas.config(cursor="")
        self._set_active_tool(None)
        self._hide_crop_action_bar()
        self.refresh()
        self.status.set("")

    def apply_crop(self):
        if not self.crop_mode or not self.crop_rect_img:
            return
        ix0, iy0, ix1, iy1 = self.crop_rect_img
        W, H = self.current_image.size
        ix0, iy0 = max(0, ix0), max(0, iy0)
        ix1, iy1 = min(W, ix1), min(H, iy1)
        if ix1 - ix0 < 5 or iy1 - iy0 < 5:
            self.status.set("Crop cancelled (selection too small)")
            return
        self._commit_pending_edits()
        self.push_undo()
        self.current_image = self.current_image.crop((ix0, iy0, ix1, iy1))
        self.crop_mode = False
        self.crop_rect_img = None
        self._crop_dragging = None
        self._crop_drag_orig = None
        self.canvas.config(cursor="")
        self._set_active_tool(None)
        self._hide_crop_action_bar()
        self.pan_x = self.pan_y = 0
        self.refresh()
        self.status.set(f"Cropped to {ix1 - ix0}x{iy1 - iy0}")

    def _hit_crop_handle(self, cx, cy):
        if not self.crop_rect_img:
            return None
        ix0, iy0, ix1, iy1 = self.crop_rect_img
        x0, y0 = self._img_to_canvas(ix0, iy0)
        x1, y1 = self._img_to_canvas(ix1, iy1)
        t = 10
        if x0 - t <= cx <= x0 + t and y0 - t <= cy <= y0 + t:
            return "tl"
        if x1 - t <= cx <= x1 + t and y0 - t <= cy <= y0 + t:
            return "tr"
        if x0 - t <= cx <= x0 + t and y1 - t <= cy <= y1 + t:
            return "bl"
        if x1 - t <= cx <= x1 + t and y1 - t <= cy <= y1 + t:
            return "br"
        if y0 - t <= cy <= y0 + t and x0 - t <= cx <= x1 + t:
            return "top"
        if y1 - t <= cy <= y1 + t and x0 - t <= cx <= x1 + t:
            return "bottom"
        if x0 - t <= cx <= x0 + t and y0 - t <= cy <= y1 + t:
            return "left"
        if x1 - t <= cx <= x1 + t and y0 - t <= cy <= y1 + t:
            return "right"
        return None

    def _img_to_canvas(self, ix, iy):
        return int(self.offset_x + ix * self.scale), int(
            self.offset_y + iy * self.scale
        )

    def _draw_crop_overlay(self):
        self.canvas.delete("crop_overlay")
        if not self.crop_mode or not self.crop_rect_img:
            return
        ix0, iy0, ix1, iy1 = self.crop_rect_img
        cx0, cy0 = self._img_to_canvas(ix0, iy0)
        cx1, cy1 = self._img_to_canvas(ix1, iy1)
        cw = max(self.canvas.winfo_width(), 1)
        ch = max(self.canvas.winfo_height(), 1)

        dim = dict(fill="black", stipple="gray50", outline="", tags="crop_overlay")
        self.canvas.create_rectangle(0, 0, cw, cy0, **dim)
        self.canvas.create_rectangle(0, cy1, cw, ch, **dim)
        self.canvas.create_rectangle(0, cy0, cx0, cy1, **dim)
        self.canvas.create_rectangle(cx1, cy0, cw, cy1, **dim)

        min_dim = min(cx1 - cx0, cy1 - cy0)
        if min_dim >= 20:
            off = 2
            arm = 18
            g = 2
            halo = g + 2

            arms = [
                (cx0 - off, cy0 - off, cx0 - off + arm, cy0 - off),
                (cx0 - off, cy0 - off, cx0 - off, cy0 - off + arm),
                (cx1 + off, cy0 - off, cx1 + off - arm, cy0 - off),
                (cx1 + off, cy0 - off, cx1 + off, cy0 - off + arm),
                (cx0 - off, cy1 + off, cx0 - off + arm, cy1 + off),
                (cx0 - off, cy1 + off, cx0 - off, cy1 + off - arm),
                (cx1 + off, cy1 + off, cx1 + off - arm, cy1 + off),
                (cx1 + off, cy1 + off, cx1 + off, cy1 + off - arm),
            ]

            for x1, y1, x2, y2 in arms:
                self.canvas.create_line(
                    x1,
                    y1,
                    x2,
                    y2,
                    fill="white",
                    width=halo,
                    capstyle=tk.PROJECTING,
                    tags="crop_overlay",
                )
            for x1, y1, x2, y2 in arms:
                self.canvas.create_line(
                    x1,
                    y1,
                    x2,
                    y2,
                    fill="black",
                    width=g,
                    capstyle=tk.PROJECTING,
                    tags="crop_overlay",
                )

    def _bind_shortcuts(self):
        self.root.bind("<Control-o>", lambda e: self.open_image())
        self.root.bind("<Control-s>", lambda e: self.save_image())
        self.root.bind("<Control-z>", lambda e: self.undo())
        self.root.bind("<Control-y>", lambda e: self.redo())
        self.root.bind("<Control-Shift-Z>", lambda e: self.redo())
        self.root.bind("<KeyPress-h>", self._on_h_key)
        self.root.bind("<KeyPress-H>", self._on_h_key)

    def _on_close(self):
        if self._dirty and self.current_image is not None:
            dlg = ConfirmDialog(
                self.root,
                "Unsaved Changes",
                "The current image has unsaved changes.\n\nDo you want to save before closing?",
            )
            if dlg.result is None:
                return
            if dlg.result:
                if not self.save_image():
                    return
        self.root.destroy()

    def _on_h_key(self, event):
        if isinstance(event.widget, (tk.Entry, ttk.Entry, tk.Text, ttk.Combobox)):
            return
        self.toggle_hand()

    def _set_active_tool(self, mode):
        for name, btn in self.tool_buttons.items():
            try:
                if name == mode:
                    btn.configure(style="Accent.TButton")
                else:
                    btn.configure(style="Sidebar.TButton")
            except tk.TclError:
                pass

    def _cancel_modes(self):
        if self.crop_mode:
            self._hide_crop_action_bar()
            self.crop_rect_img = None
            self._crop_dragging = None
            self._crop_drag_orig = None
        self.crop_mode = False
        self.crop_start = None
        self.crop_rect = None
        self.text_mode = False
        self.shape_mode = False
        self.shape_start = None
        self.shape_preview = None
        if self.hand_mode:
            self.canvas.config(cursor="hand2")
            self._set_active_tool("hand")
        else:
            self.canvas.config(cursor="")
            self._set_active_tool(None)

    def _exit_hand_mode(self):
        if self.hand_mode:
            self.hand_mode = False
            if self.canvas.cget("cursor") == "hand2":
                self.canvas.config(cursor="")
            self._set_active_tool(None)

    def toggle_hand(self):
        if self.hand_mode:
            self.hand_mode = False
            self.canvas.config(cursor="")
            self._set_active_tool(None)
            self.status.set("")
        else:
            if self.current_image is None:
                return
            self._cancel_modes()
            self.hand_mode = True
            self.canvas.config(cursor="hand2")
            self._set_active_tool("hand")
            self.status.set("Hand tool: drag to pan the image")

    def open_image(self):
        path = filedialog.askopenfilename(
            filetypes=[
                ("Images", "*.png *.jpg *.jpeg *.bmp *.gif *.webp"),
                ("All files", "*.*"),
            ]
        )
        if not path:
            return
        try:
            new_img = Image.open(path).convert("RGBA")
        except Exception as e:
            messagebox.showerror(
                "Open Failed", f"Could not open {path}:\n{e}", parent=self.root
            )
            return
        if not self._confirm_before_replacing():
            return
        self._cancel_modes()
        self._exit_hand_mode()
        self._reset_adjust_state()
        self._reset_filter_state()
        self._reset_rotate_state()
        self.current_image = new_img
        self.original = new_img.copy()
        self.undo_stack.clear()
        self.redo_stack.clear()
        self._dirty = False
        self.user_zoom = 1.0
        self.pan_x = self.pan_y = 0
        self.refresh()
        self.status.set(f"Opened: {path}  ({new_img.width}x{new_img.height})")

    def _on_drop(self, event):
        raw = event.data
        try:
            paths = self.root.tk.splitlist(raw)
        except Exception:
            paths = [raw]
        new_img = None
        new_path = None
        for p in paths:
            p = p.strip("{}")
            if not p:
                continue
            try:
                new_img = Image.open(p).convert("RGBA")
                new_path = p
                break
            except Exception:
                continue
        if new_img is None:
            return
        if not self._confirm_before_replacing():
            return
        self._cancel_modes()
        self._exit_hand_mode()
        self._reset_adjust_state()
        self._reset_filter_state()
        self._reset_rotate_state()
        self.current_image = new_img
        self.original = new_img.copy()
        self.undo_stack.clear()
        self.redo_stack.clear()
        self._dirty = False
        self.user_zoom = 1.0
        self.pan_x = self.pan_y = 0
        self.refresh()
        self.status.set(f"Opened: {new_path}  ({new_img.width}x{new_img.height})")

    def _has_transparency(self, img):
        if img.mode != "RGBA":
            return False
        amin, _ = img.getchannel("A").getextrema()
        return amin < 255

    def _flatten_rgb(self, img, bg=(255, 255, 255)):
        if img.mode == "RGBA":
            base = Image.new("RGB", img.size, bg)
            base.paste(img, mask=img.split()[3])
            return base
        return img.convert("RGB")

    def _encode_bytes(self, img, fmt, quality=95):
        buf = BytesIO()
        if fmt == "JPEG":
            self._flatten_rgb(img).save(buf, format="JPEG", quality=quality)
        elif fmt == "WebP":
            img.save(buf, format="WebP", quality=quality)
        elif fmt == "PNG":
            img.save(buf, format="PNG", optimize=True, compress_level=9)
        elif fmt == "BMP":
            self._flatten_rgb(img).save(buf, format="BMP")
        elif fmt == "GIF":
            self._flatten_rgb(img).convert("P", palette=Image.ADAPTIVE).save(
                buf, format="GIF"
            )
        elif fmt == "TIFF":
            img.save(buf, format="TIFF", compression="tiff_lzw")
        return buf.getvalue()

    def start_compress(self):
        if self.current_image is None:
            return
        CompressDialog(self.root, self, self.current_image)

    def _confirm_before_replacing(self):
        if not (self._dirty and self.current_image is not None):
            return True
        dlg = ConfirmDialog(
            self.root,
            "Unsaved Changes",
            "The current image has unsaved changes.\n\n"
            "Do you want to save before opening a new image?",
        )
        if dlg.result is None:
            return False
        if dlg.result:
            return self.save_image()
        return True

    def save_image(self):
        if not self.current_image:
            return False
        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[
                ("PNG", "*.png"),
                ("JPEG", "*.jpg *.jpeg"),
                ("WebP", "*.webp"),
                ("BMP", "*.bmp"),
                ("GIF", "*.gif"),
                ("TIFF", "*.tif *.tiff"),
                ("All files", "*.*"),
            ],
        )
        if not path:
            return False
        img = self.current_image
        low = path.lower()

        if self._has_transparency(img):
            warning = None
            if low.endswith((".jpg", ".jpeg")):
                warning = (
                    "JPEG does not support transparency.\n"
                    "Transparent areas will be filled with white.\n\n"
                    "For transparency, use PNG or WebP instead."
                )
            elif low.endswith(".bmp"):
                warning = (
                    "BMP does not support transparency.\n"
                    "Transparent areas will be filled with white.\n\n"
                    "For transparency, use PNG or WebP instead."
                )
            elif low.endswith(".gif"):
                warning = (
                    "GIF supports only 1-bit transparency.\n"
                    "Soft edges around transparent areas will be lost.\n\n"
                    "For full transparency, use PNG or WebP instead."
                )
            if warning:
                dlg = WarningDialog(
                    self.root,
                    "Transparency Warning",
                    warning,
                    confirm_text="Save anyway",
                )
                if dlg.result is None:
                    return False

        try:
            if low.endswith((".jpg", ".jpeg")):
                self._flatten_rgb(img).save(path, quality=95)
            elif low.endswith(".webp"):
                img.save(path, quality=90)
            elif low.endswith(".bmp"):
                self._flatten_rgb(img).save(path)
            elif low.endswith(".gif"):
                self._flatten_rgb(img).convert("P", palette=Image.ADAPTIVE).save(path)
            elif low.endswith((".tif", ".tiff")):
                img.save(path, compression="tiff_lzw")
            else:
                img.save(path)
        except Exception as e:
            messagebox.showerror("Save Failed", str(e), parent=self.root)
            return False
        self._dirty = False
        self.status.set(f"Saved: {path}")
        return True

    def push_undo(self):
        self.undo_stack.append(self.current_image.copy())
        if len(self.undo_stack) > 25:
            self.undo_stack.pop(0)
        self.redo_stack.clear()
        self._dirty = True

    def undo(self):
        if self.adjusting:
            self.cancel_adjustments()
        if self.filtering:
            self.cancel_filters()
        if self.rotating:
            self.cancel_rotation()
        if not self.undo_stack:
            self.status.set("Nothing to undo")
            return
        self.redo_stack.append(self.current_image.copy())
        if len(self.redo_stack) > 25:
            self.redo_stack.pop(0)
        self.current_image = self.undo_stack.pop()
        self._dirty = True
        self.refresh()
        self.status.set("Undo")

    def redo(self):
        if self.adjusting:
            self.cancel_adjustments()
        if self.filtering:
            self.cancel_filters()
        if self.rotating:
            self.cancel_rotation()
        if not self.redo_stack:
            self.status.set("Nothing to redo")
            return
        self.undo_stack.append(self.current_image.copy())
        if len(self.undo_stack) > 25:
            self.undo_stack.pop(0)
        self.current_image = self.redo_stack.pop()
        self._dirty = True
        self.refresh()
        self.status.set("Redo")

    def reset(self):
        if self.original is None:
            return
        if self.adjusting:
            self.current_image = self.adjust_base
            self._reset_adjust_state()
        if self.filtering:
            self.current_image = self.filter_base
            self._reset_filter_state()
        if self.rotating:
            self.current_image = self.rotate_base
            self._reset_rotate_state()
        self.push_undo()
        self.current_image = self.original.copy()
        self.pan_x = self.pan_y = 0
        self.refresh()
        self.status.set("Reset to original")

    def _checkerboard(self, w, h, tile=16):
        key = (w, h)
        cached = self._checker_cache.get(key)
        if cached is not None:
            return cached
        s = tile * 2
        light = (200, 200, 200)
        dark = (150, 150, 150)
        tile_img = Image.new("RGB", (s, s), light)
        d = ImageDraw.Draw(tile_img)
        d.rectangle((tile, 0, s - 1, tile - 1), fill=dark)
        d.rectangle((0, tile, tile - 1, s - 1), fill=dark)
        board = Image.new("RGB", (w, h), light)
        for y in range(0, h, s):
            for x in range(0, w, s):
                board.paste(tile_img, (x, y))
        if len(self._checker_cache) >= 8:
            self._checker_cache.clear()
        self._checker_cache[key] = board
        return board

    def _draw_placeholder(self):
        cw = max(self.canvas.winfo_width(), 1)
        ch = max(self.canvas.winfo_height(), 1)
        self.canvas.delete("all")
        self.canvas.create_text(
            cw // 2,
            ch // 2 - 14,
            text="Drop an image here",
            fill="#777777",
            font=("Segoe UI", 20),
        )
        self.canvas.create_text(
            cw // 2,
            ch // 2 + 16,
            text="or click the folder icon to open",
            fill="#555555",
            font=("Segoe UI", 11),
        )

    def refresh(self):
        if self.current_image is None:
            self._draw_placeholder()
            return
        cw = max(self.canvas.winfo_width(), 1)
        ch = max(self.canvas.winfo_height(), 1)
        iw, ih = self.current_image.size
        margin = 12
        avail_w = max(1, cw - 2 * margin)
        avail_h = max(1, ch - 2 * margin)
        fit = min(avail_w / iw, avail_h / ih, 1.0)
        self.scale = fit * self.user_zoom
        dw, dh = max(1, int(iw * self.scale)), max(1, int(ih * self.scale))

        disp = self.current_image.resize((dw, dh), Image.LANCZOS)
        if self.current_image.mode == "RGBA":
            amin, _amax = self.current_image.getchannel("A").getextrema()
            if amin < 255:
                board = self._checkerboard(dw, dh)
                out = board.copy()
                out.paste(disp, (0, 0), disp)
                disp = out
        self.photo = ImageTk.PhotoImage(disp)

        self.canvas.delete("all")
        self.offset_x = (cw - dw) // 2 + self.pan_x
        self.offset_y = (ch - dh) // 2 + self.pan_y
        self.image_item_id = self.canvas.create_image(
            self.offset_x, self.offset_y, anchor=tk.NW, image=self.photo
        )
        self.zoom_var.set(f"Zoom: {int(self.user_zoom * 100)}%")
        self._draw_crop_overlay()

    def _apply_pan(self):
        if self.image_item_id is None or self.current_image is None:
            return
        cw = max(self.canvas.winfo_width(), 1)
        ch = max(self.canvas.winfo_height(), 1)
        iw, ih = self.current_image.size
        dw, dh = max(1, int(iw * self.scale)), max(1, int(ih * self.scale))
        self.offset_x = (cw - dw) // 2 + self.pan_x
        self.offset_y = (ch - dh) // 2 + self.pan_y
        self.canvas.coords(self.image_item_id, self.offset_x, self.offset_y)
        self._draw_crop_overlay()

    def canvas_to_image(self, cx, cy):
        if self.scale <= 0:
            return 0, 0
        return int((cx - self.offset_x) / self.scale), int(
            (cy - self.offset_y) / self.scale
        )

    def zoom_fit(self):
        self.user_zoom = 1.0
        self.pan_x = self.pan_y = 0
        self.refresh()

    def zoom_in(self):
        if self.current_image is None:
            return
        self._zoom_to(self.user_zoom + 0.25)

    def zoom_out(self):
        if self.current_image is None:
            return
        self._zoom_to(self.user_zoom - 0.25)

    def on_mouse_wheel(self, evt):
        if self.current_image is None:
            return
        delta = 0.10 if evt.delta > 0 else -0.10
        self._zoom_to(self.user_zoom + delta, evt.x, evt.y)

    def _zoom_to(self, new_zoom, cx=None, cy=None):
        if self.current_image is None or self.scale <= 0:
            return
        new_zoom = max(0.5, min(3.0, new_zoom))
        if new_zoom == self.user_zoom:
            return
        if cx is None:
            cx = self.canvas.winfo_width() // 2
            cy = self.canvas.winfo_height() // 2
        ix = (cx - self.offset_x) / self.scale
        iy = (cy - self.offset_y) / self.scale
        self.user_zoom = new_zoom
        iw, ih = self.current_image.size
        cw = max(self.canvas.winfo_width(), 1)
        ch = max(self.canvas.winfo_height(), 1)
        margin = 12
        avail_w = max(1, cw - 2 * margin)
        avail_h = max(1, ch - 2 * margin)
        fit = min(avail_w / iw, avail_h / ih, 1.0)
        new_scale = fit * new_zoom
        dw, dh = int(iw * new_scale), int(ih * new_scale)
        self.pan_x = int(cx - (cw - dw) // 2 - ix * new_scale)
        self.pan_y = int(cy - (ch - dh) // 2 - iy * new_scale)
        self.refresh()

    def on_pan_start(self, evt):
        self.pan_anchor = (evt.x, evt.y)

    def on_pan_drag(self, evt):
        if self.pan_anchor is None:
            return
        dx = evt.x - self.pan_anchor[0]
        dy = evt.y - self.pan_anchor[1]
        self.pan_x += dx
        self.pan_y += dy
        self.pan_anchor = (evt.x, evt.y)
        self._apply_pan()

    def on_pan_end(self, evt):
        self.pan_anchor = None

    def on_mouse_move(self, evt):
        if self.current_image is None or self.scale <= 0:
            return
        if self.crop_mode and not self._crop_dragging:
            handle = self._hit_crop_handle(evt.x, evt.y)
            if handle in ("tl", "br"):
                self.canvas.config(cursor="size_nw_se")
            elif handle in ("tr", "bl"):
                self.canvas.config(cursor="size_ne_sw")
            elif handle in ("top", "bottom"):
                self.canvas.config(cursor="sb_v_double_arrow")
            elif handle in ("left", "right"):
                self.canvas.config(cursor="sb_h_double_arrow")
            else:
                self.canvas.config(cursor="")
        ix, iy = self.canvas_to_image(evt.x, evt.y)
        if 0 <= ix < self.current_image.width and 0 <= iy < self.current_image.height:
            self.zoom_var.set(f"({ix}, {iy})  Zoom: {int(self.user_zoom * 100)}%")
        else:
            self.zoom_var.set(f"Zoom: {int(self.user_zoom * 100)}%")

    def _on_adjust_change(self, name, value):
        if self.current_image is None:
            return
        self._commit_pending_filters()
        self._commit_pending_rotation()
        value = float(value)
        if not self.adjusting:
            self.adjust_base = self.current_image.copy()
            self.adjusting = True
            self._adjust_pre_dirty = self._dirty
            self._dirty = True
        self.adjust_labels[name].config(text=f"{name}: {value:.2f}")
        if self._adjust_job:
            self.root.after_cancel(self._adjust_job)
        self._adjust_job = self.root.after(30, self._update_adjust_preview)

    def _update_adjust_preview(self):
        self._adjust_job = None
        if not self.adjusting or self.adjust_base is None:
            return
        img = self.adjust_base
        for name, var in self.adjust_vars.items():
            v = var.get()
            if abs(v - 1.0) < 0.001:
                continue
            img = _enhance(img, name, v)
        self.current_image = img
        self.refresh()

    def _reset_adjust_state(self):
        if self._adjust_job:
            self.root.after_cancel(self._adjust_job)
            self._adjust_job = None
        self.adjusting = False
        self.adjust_base = None
        for name, var in self.adjust_vars.items():
            var.set(1.0)
            self.adjust_labels[name].config(text=f"{name}: 1.00")

    def apply_adjustments(self):
        if not self.adjusting:
            return
        if self._adjust_job:
            self.root.after_cancel(self._adjust_job)
            self._adjust_job = None
        self._update_adjust_preview()
        self.undo_stack.append(self.adjust_base)
        if len(self.undo_stack) > 25:
            self.undo_stack.pop(0)
        self.redo_stack.clear()
        self._reset_adjust_state()
        self.status.set("Adjustments applied")

    def cancel_adjustments(self):
        if not self.adjusting:
            return
        self.current_image = self.adjust_base
        self._dirty = self._adjust_pre_dirty
        self._reset_adjust_state()
        self.refresh()
        self.status.set("Adjustments cancelled")

    def _commit_pending_adjustments(self):
        if self.adjusting and self.adjust_base is not None:
            self.apply_adjustments()

    def _on_filter_change(self, name):
        if self.current_image is None:
            return
        self._commit_pending_adjustments()
        self._commit_pending_rotation()
        if not self.filtering:
            self.filter_base = self.current_image.copy()
            self.filtering = True
            self._filter_pre_dirty = self._dirty
            self._dirty = True
        if name in self.filter_labels:
            v = self.filter_slider_vars[name].get()
            if name == "Blur":
                self.filter_labels[name].config(text=f"{name}: {v:.1f}")
            else:
                self.filter_labels[name].config(text=f"{name}: {int(v)}")
        if self._filter_job:
            self.root.after_cancel(self._filter_job)
        self._filter_job = self.root.after(30, self._update_filter_preview)

    def _update_filter_preview(self):
        self._filter_job = None
        if not self.filtering or self.filter_base is None:
            return
        img = self.filter_base

        if self.filter_vars["Grayscale"].get():
            alpha = img.split()[3] if img.mode == "RGBA" else None
            out = img.convert("L").convert("RGBA")
            if alpha:
                out.putalpha(alpha)
            img = out

        if self.filter_vars["Sepia"].get():
            alpha = img.split()[3] if img.mode == "RGBA" else None
            gray = img.convert("L")
            out = ImageOps.colorize(
                gray, black="#382814", white="#f0e6d2", mid="#b8916b"
            )
            if alpha:
                out.putalpha(alpha)
            img = out if out.mode == "RGBA" else out.convert("RGBA")

        if self.filter_vars["Invert"].get():
            if img.mode == "RGBA":
                r, g, b, a = img.split()
                r, g, b = (c.point(lambda p: 255 - p) for c in (r, g, b))
                img = Image.merge("RGBA", (r, g, b, a))
            else:
                img = Image.eval(img, lambda p: 255 - p).convert("RGBA")

        if self.filter_vars["Emboss"].get():
            if img.mode == "RGBA":
                r, g, b, a = img.split()
                rgb = Image.merge("RGB", (r, g, b))
                embossed = rgb.filter(ImageFilter.EMBOSS)
                r2, g2, b2 = embossed.split()
                img = Image.merge("RGBA", (r2, g2, b2, a))
            else:
                img = img.filter(ImageFilter.EMBOSS).convert("RGBA")

        bits = int(self.filter_slider_vars["Posterize"].get())
        if bits < 8:
            bits = max(1, bits)
            if img.mode == "RGBA":
                r, g, b, a = img.split()
                rgb = Image.merge("RGB", (r, g, b))
                poster = ImageOps.posterize(rgb, bits)
                r2, g2, b2 = poster.split()
                img = Image.merge("RGBA", (r2, g2, b2, a))
            else:
                img = ImageOps.posterize(img, bits).convert("RGBA")

        radius = self.filter_slider_vars["Blur"].get()
        if radius > 0.1:
            img = img.filter(ImageFilter.GaussianBlur(radius=radius))

        block = int(self.filter_slider_vars["Pixelate"].get())
        if block >= 2:
            small = img.resize(
                (max(1, img.width // block), max(1, img.height // block)),
                Image.NEAREST,
            )
            img = small.resize(img.size, Image.NEAREST)

        if self.filter_vars["Edge Detect"].get():
            if img.mode == "RGBA":
                r, g, b, a = img.split()
                rgb = Image.merge("RGB", (r, g, b))
                edges = rgb.filter(ImageFilter.FIND_EDGES)
                r2, g2, b2 = edges.split()
                img = Image.merge("RGBA", (r2, g2, b2, a))
            else:
                img = img.filter(ImageFilter.FIND_EDGES).convert("RGBA")

        self.current_image = img
        self.refresh()

    def _reset_filter_state(self):
        if self._filter_job:
            self.root.after_cancel(self._filter_job)
            self._filter_job = None
        self.filtering = False
        self.filter_base = None
        for name, var in self.filter_vars.items():
            var.set(False)
        defaults = {"Blur": 0.0, "Posterize": 8.0, "Pixelate": 1.0}
        for name, var in self.filter_slider_vars.items():
            var.set(defaults.get(name, 0.0))
        for name, lbl in self.filter_labels.items():
            v = defaults.get(name, 0.0)
            if name == "Blur":
                lbl.config(text=f"{name}: {v:.1f}")
            else:
                lbl.config(text=f"{name}: {int(v)}")

    def apply_filters(self):
        if not self.filtering:
            return
        if self._filter_job:
            self.root.after_cancel(self._filter_job)
            self._filter_job = None
        self._update_filter_preview()
        self.undo_stack.append(self.filter_base)
        if len(self.undo_stack) > 25:
            self.undo_stack.pop(0)
        self.redo_stack.clear()
        self._reset_filter_state()
        self.status.set("Filters applied")

    def cancel_filters(self):
        if not self.filtering:
            return
        self.current_image = self.filter_base
        self._dirty = self._filter_pre_dirty
        self._reset_filter_state()
        self.refresh()
        self.status.set("Filters cancelled")

    def _commit_pending_filters(self):
        if self.filtering and self.filter_base is not None:
            self.apply_filters()

    def _commit_pending_edits(self):
        self._commit_pending_adjustments()
        self._commit_pending_filters()
        self._commit_pending_rotation()

    def start_crop(self):
        if self.current_image is None:
            return
        if self.crop_mode:
            self.cancel_crop()
            return
        if self.filter_visible:
            self.toggle_filter_panel()
        if self.adjust_visible:
            self.toggle_adjust_panel()
        if self.rotate_visible:
            self.toggle_rotate_panel()
        self._cancel_modes()
        self._exit_hand_mode()
        self.crop_mode = True
        W, H = self.current_image.size
        self.crop_rect_img = (0, 0, W, H)
        self._crop_dragging = None
        self._set_active_tool("crop")
        self._show_crop_action_bar()
        self.refresh()
        self.status.set("Crop: drag a side handle, then click ✓")

    def resize_dialog(self):
        if self.current_image is None:
            return
        w, h = self.current_image.size
        dlg = NumberDialog(
            self.root,
            "Resize",
            f"New width (current {w}):",
            initialvalue=w,
            minvalue=1,
            is_float=False,
        )
        if dlg.result is None:
            return
        new_w = int(dlg.result)
        new_h = max(1, int(h * new_w / w))
        self._cancel_modes()
        self._commit_pending_edits()
        self.push_undo()
        self.current_image = self.current_image.resize((new_w, new_h), Image.LANCZOS)
        self.pan_x = self.pan_y = 0
        self.refresh()
        self.status.set(f"Resized to {new_w}x{new_h}")

    def start_text(self):
        if self.current_image is None:
            return
        self._cancel_modes()
        self._exit_hand_mode()
        dlg = TextDialog(
            self.root,
            self.pending_text,
            self.pending_font_size,
            self.pending_color,
            self.pending_bold,
            self.pending_italic,
            self.pending_outline,
        )
        if dlg.result is None:
            return
        (
            self.pending_text,
            self.pending_font_size,
            self.pending_color,
            self.pending_bold,
            self.pending_italic,
            self.pending_outline,
        ) = dlg.result
        self.text_mode = True
        self.canvas.config(cursor="tcross")
        self._set_active_tool("text")
        self.status.set(f"Click on the image to place: '{self.pending_text}'")

    def _load_font(self, size, bold=False, italic=False):
        if bold and italic:
            candidates = [
                "arialbi.ttf",
                "Arial Bold Italic.ttf",
                "DejaVuSans-BoldOblique.ttf",
            ]
        elif bold:
            candidates = [
                "arialbd.ttf",
                "Arial Bold.ttf",
                "DejaVuSans-Bold.ttf",
            ]
        elif italic:
            candidates = [
                "ariali.ttf",
                "Arial Italic.ttf",
                "DejaVuSans-Oblique.ttf",
            ]
        else:
            candidates = [
                "arial.ttf",
                "Arial.ttf",
                "DejaVuSans.ttf",
                "/System/Library/Fonts/Helvetica.ttc",
            ]
        for name in candidates:
            try:
                return ImageFont.truetype(name, size)
            except OSError:
                continue
        if bold or italic:
            for name in ("arial.ttf", "Arial.ttf", "DejaVuSans.ttf"):
                try:
                    return ImageFont.truetype(name, size)
                except OSError:
                    continue
        try:
            return ImageFont.load_default(size=size)
        except TypeError:
            return ImageFont.load_default()

    def place_text(self, ix, iy):
        self._commit_pending_edits()
        self.push_undo()
        draw = ImageDraw.Draw(self.current_image)
        font = self._load_font(
            self.pending_font_size,
            self.pending_bold,
            self.pending_italic,
        )

        draw_kwargs = {
            "fill": self.pending_color,
            "font": font,
            "anchor": "mm",
        }
        if self.pending_outline:
            draw_kwargs["stroke_width"] = max(2, self.pending_font_size // 25)
            draw_kwargs["stroke_fill"] = "black"

        draw.text((ix, iy), self.pending_text, **draw_kwargs)

        self._cancel_modes()
        self.refresh()
        self.status.set(f"Text placed at ({ix}, {iy}) (centered)")

    def start_shape(self):
        if self.current_image is None:
            return
        self._cancel_modes()
        self._exit_hand_mode()
        dlg = ShapeDialog(
            self.root,
            self.shape_type,
            self.shape_color,
            self.shape_width,
            self.shape_fill,
        )
        if dlg.result is None:
            return
        self.shape_type, self.shape_color, self.shape_width, self.shape_fill = (
            dlg.result
        )
        self.shape_mode = True
        self.shape_start = None
        self.canvas.config(cursor="crosshair")
        self._set_active_tool("shape")
        self.status.set(f"Shape: drag to draw {self.shape_type}")

    def _draw_shape(self, x0, y0, x1, y1):
        draw = ImageDraw.Draw(self.current_image)
        fill = self.shape_color if self.shape_fill else None
        if self.shape_type == "Rectangle":
            draw.rectangle(
                (x0, y0, x1, y1),
                outline=self.shape_color,
                width=self.shape_width,
                fill=fill,
            )
        elif self.shape_type == "Ellipse":
            draw.ellipse(
                (x0, y0, x1, y1),
                outline=self.shape_color,
                width=self.shape_width,
                fill=fill,
            )
        elif self.shape_type == "Line":
            draw.line((x0, y0, x1, y1), fill=self.shape_color, width=self.shape_width)
        elif self.shape_type == "Arrow":
            angle = math.atan2(y1 - y0, x1 - x0)
            ah = max(self.shape_width * 4, 15)
            head_angle = math.pi / 7
            base_dist = ah * math.cos(head_angle)
            line_end_x = x1 - base_dist * math.cos(angle)
            line_end_y = y1 - base_dist * math.sin(angle)
            draw.line(
                (x0, y0, line_end_x, line_end_y),
                fill=self.shape_color,
                width=self.shape_width,
            )
            pts = [(x1, y1)]
            for sign in (-1, 1):
                a = angle + math.pi + sign * head_angle
                pts.append((x1 + ah * math.cos(a), y1 + ah * math.sin(a)))
            draw.polygon(pts, fill=self.shape_color)

    def on_mouse_down(self, evt):
        if self.hand_mode:
            self.pan_anchor = (evt.x, evt.y)
            return
        if self.crop_mode:
            handle = self._hit_crop_handle(evt.x, evt.y)
            if handle:
                self._crop_dragging = handle
                self._crop_drag_orig = self.crop_rect_img
            return
        if self.text_mode:
            ix, iy = self.canvas_to_image(evt.x, evt.y)
            self.place_text(ix, iy)
        elif self.shape_mode:
            self.shape_start = (evt.x, evt.y)
            self.shape_preview = None

    def on_mouse_drag(self, evt):
        if self.hand_mode and self.pan_anchor is not None:
            dx = evt.x - self.pan_anchor[0]
            dy = evt.y - self.pan_anchor[1]
            self.pan_x += dx
            self.pan_y += dy
            self.pan_anchor = (evt.x, evt.y)
            self._apply_pan()
            return
        if self.crop_mode and self._crop_dragging and self._crop_drag_orig:
            ix, iy = self.canvas_to_image(evt.x, evt.y)
            ox0, oy0, ox1, oy1 = self._crop_drag_orig
            W, H = self.current_image.size
            handle = self._crop_dragging
            y0 = iy if handle in ("top", "tl", "tr") else oy0
            y1 = iy if handle in ("bottom", "bl", "br") else oy1
            x0 = ix if handle in ("left", "tl", "bl") else ox0
            x1 = ix if handle in ("right", "tr", "br") else ox1
            x0 = max(0, min(x0, W))
            y0 = max(0, min(y0, H))
            x1 = max(0, min(x1, W))
            y1 = max(0, min(y1, H))
            if x1 - x0 < 5:
                if handle in ("left", "tl", "bl"):
                    x0 = x1 - 5
                else:
                    x1 = x0 + 5
            if y1 - y0 < 5:
                if handle in ("top", "tl", "tr"):
                    y0 = y1 - 5
                else:
                    y1 = y0 + 5
            self.crop_rect_img = (x0, y0, x1, y1)
            self._draw_crop_overlay()
            return
        if self.shape_mode and self.shape_start:
            self.canvas.delete("shape_preview")
            self.shape_preview = None
            x0, y0 = self.shape_start
            x1, y1 = evt.x, evt.y
            width_px = max(1, int(round(self.shape_width * self.scale)))
            if self.shape_type == "Arrow":
                angle = math.atan2(y1 - y0, x1 - x0)
                ah_canvas = max(self.shape_width * 4, 15) * self.scale
                head_angle = math.pi / 7
                base_dist = ah_canvas * math.cos(head_angle)
                line_end_x = x1 - base_dist * math.cos(angle)
                line_end_y = y1 - base_dist * math.sin(angle)
                self.canvas.create_line(
                    x0,
                    y0,
                    line_end_x,
                    line_end_y,
                    fill=self.shape_color,
                    width=width_px,
                    tags="shape_preview",
                )
                pts = [(x1, y1)]
                for sign in (-1, 1):
                    a = angle + math.pi + sign * head_angle
                    pts.append(
                        (x1 + ah_canvas * math.cos(a), y1 + ah_canvas * math.sin(a))
                    )
                self.canvas.create_polygon(
                    pts,
                    fill=self.shape_color,
                    outline=self.shape_color,
                    tags="shape_preview",
                )
            elif self.shape_type == "Line":
                self.canvas.create_line(
                    x0,
                    y0,
                    x1,
                    y1,
                    fill=self.shape_color,
                    width=width_px,
                    tags="shape_preview",
                )
            elif self.shape_type == "Rectangle":
                self.canvas.create_rectangle(
                    x0,
                    y0,
                    x1,
                    y1,
                    outline=self.shape_color,
                    width=width_px,
                    tags="shape_preview",
                )
            elif self.shape_type == "Ellipse":
                self.canvas.create_oval(
                    x0,
                    y0,
                    x1,
                    y1,
                    outline=self.shape_color,
                    width=width_px,
                    tags="shape_preview",
                )

    def on_mouse_up(self, evt):
        if self.hand_mode:
            self.pan_anchor = None
            return
        if self.crop_mode:
            self._crop_dragging = None
            return
        if self.shape_mode and self.shape_start:
            x0, y0 = self.shape_start
            x1, y1 = evt.x, evt.y
            self._cancel_modes()

            if self.shape_type in ("Line", "Arrow"):
                ix0, iy0 = self.canvas_to_image(x0, y0)
                ix1, iy1 = self.canvas_to_image(x1, y1)
            else:
                ix0, iy0 = self.canvas_to_image(min(x0, x1), min(y0, y1))
                ix1, iy1 = self.canvas_to_image(max(x0, x1), max(y0, y1))

            if abs(ix1 - ix0) < 2 and abs(iy1 - iy0) < 2:
                self.status.set("Shape cancelled (too small)")
                self.refresh()
                return

            self._commit_pending_edits()
            self.push_undo()
            self._draw_shape(ix0, iy0, ix1, iy1)
            self.refresh()
            self.status.set(f"Drew {self.shape_type}")
            return


if __name__ == "__main__":
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("com.motaka.app")
    except Exception:
        pass

    root = TkinterDnD.Tk()
    Motaka(root)

    if pyi_splash is not None:
        pyi_splash.close()

    root.mainloop()
