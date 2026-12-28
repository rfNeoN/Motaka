"""Dialog windows used by the Motaka editor."""

import sys
from io import BytesIO
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk

from PIL import Image, ImageTk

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

