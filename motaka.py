import math
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog, colorchooser

from PIL import Image, ImageDraw, ImageFont, ImageFilter
from PIL import ImageEnhance, ImageOps, ImageTk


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


class TextDialog(tk.Toplevel):
    def __init__(self, parent, text="", size=30, color="red"):
        super().__init__(parent)
        self.title("Add Text")
        self.transient(parent)
        self.grab_set()
        self.result = None

        ttk.Label(self, text="Text:").grid(row=0, column=0, sticky=tk.W, padx=8, pady=6)
        self.text_var = tk.StringVar(value=text)
        entry = ttk.Entry(self, textvariable=self.text_var, width=32)
        entry.grid(row=0, column=1, padx=8, pady=6)
        entry.focus_set()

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

        btn = ttk.Frame(self)
        btn.grid(row=3, column=0, columnspan=2, pady=10)
        ttk.Button(btn, text="OK", command=self._ok).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn, text="Cancel", command=self._cancel).pack(side=tk.LEFT, padx=4)

        self.bind("<Return>", lambda e: self._ok())
        self.bind("<Escape>", lambda e: self._cancel())

        self.update_idletasks()
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"+{px + (pw - w) // 2}+{py + (ph - h) // 2}")
        self.wait_window(self)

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
        self.result = (text, size, self.color_var.get())
        self.destroy()

    def _cancel(self):
        self.destroy()


class ShapeDialog(tk.Toplevel):
    def __init__(self, parent, shape="Rectangle", color="yellow", width=3, fill=False):
        super().__init__(parent)
        self.title("Draw Shape")
        self.transient(parent)
        self.grab_set()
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
        self.color_btn.grid(row=1, column=1, sticky=tk.W, padx=8, pady=6)

        ttk.Label(self, text="Width:").grid(
            row=2, column=0, sticky=tk.W, padx=8, pady=6
        )
        self.width_var = tk.IntVar(value=width)
        ttk.Spinbox(self, from_=1, to=30, textvariable=self.width_var, width=10).grid(
            row=2, column=1, sticky=tk.W, padx=8, pady=6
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

        self.update_idletasks()
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"+{px + (pw - w) // 2}+{py + (ph - h) // 2}")
        self.wait_window(self)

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


class SimplePhotoshop:
    def __init__(self, root):
        self.root = root
        root.title("Simple Photoshop")
        root.state("zoomed")

        self.current_image = None
        self.original = None
        self.undo_stack = []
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
        self.text_mode = False
        self.pending_text = ""
        self.pending_font_size = 30
        self.pending_color = "red"
        self.shape_mode = False
        self.shape_type = "Rectangle"
        self.shape_color = "yellow"
        self.shape_width = 3
        self.shape_fill = False
        self.shape_start = None
        self.shape_preview = None

        self.hand_mode = False
        self.hand_var = tk.BooleanVar(value=False)

        self.adjust_base = None
        self.adjusting = False
        self.adjust_vars = {}
        self.adjust_labels = {}
        self._adjust_job = None

        self._build_ui()
        self._bind_shortcuts()

    def _build_ui(self):
        bar = ttk.Frame(self.root)
        bar.pack(side=tk.TOP, fill=tk.X, padx=6, pady=6)

        ttk.Button(bar, text="Open", command=self.open_image).pack(side=tk.LEFT, padx=2)
        ttk.Button(bar, text="Save", command=self.save_image).pack(side=tk.LEFT, padx=2)
        ttk.Separator(bar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=6)
        ttk.Button(bar, text="Undo", command=self.undo).pack(side=tk.LEFT, padx=2)
        ttk.Button(bar, text="Reset", command=self.reset).pack(side=tk.LEFT, padx=2)
        ttk.Separator(bar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=6)

        self.filter_var = tk.StringVar(value="Filters")
        fm = ttk.Combobox(bar, textvariable=self.filter_var, width=14, state="readonly")
        fm["values"] = (
            "Grayscale",
            "Blur",
            "Sharpen",
            "Sepia",
            "Invert",
            "Brightness+",
            "Brightness-",
            "Contrast+",
            "Contrast-",
        )
        fm.pack(side=tk.LEFT, padx=2)
        fm.bind("<<ComboboxSelected>>", self.apply_filter)

        ttk.Separator(bar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=6)
        ttk.Button(bar, text="Crop", command=self.start_crop).pack(side=tk.LEFT, padx=2)
        ttk.Button(bar, text="Rotate", command=self.rotate_dialog).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(bar, text="Resize", command=self.resize_dialog).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(bar, text="Text", command=self.start_text).pack(side=tk.LEFT, padx=2)
        ttk.Button(bar, text="Shape", command=self.start_shape).pack(
            side=tk.LEFT, padx=2
        )

        ttk.Separator(bar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=6)
        ttk.Checkbutton(
            bar,
            text="Hand",
            variable=self.hand_var,
            style="Toolbutton",
            command=self.on_hand_toggle,
        ).pack(side=tk.LEFT, padx=2)
        ttk.Button(bar, text="−", width=3, command=self.zoom_out).pack(
            side=tk.LEFT, padx=1
        )
        ttk.Button(bar, text="+", width=3, command=self.zoom_in).pack(
            side=tk.LEFT, padx=1
        )
        ttk.Button(bar, text="Fit", command=self.zoom_fit).pack(side=tk.LEFT, padx=2)

        main = ttk.Frame(self.root)
        main.pack(fill=tk.BOTH, expand=True, padx=6, pady=(0, 6))

        self.canvas = tk.Canvas(main, bg="#2b2b2b", highlightthickness=0)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.canvas.bind("<ButtonPress-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)
        self.canvas.bind("<Configure>", lambda e: self.refresh())
        self.canvas.bind("<ButtonPress-2>", self.on_pan_start)
        self.canvas.bind("<B2-Motion>", self.on_pan_drag)
        self.canvas.bind("<ButtonRelease-2>", self.on_pan_end)
        self.canvas.bind("<Control-MouseWheel>", self.on_mouse_wheel)
        self.canvas.bind("<Control-Button-4>", lambda e: self._zoom_at(e.x, e.y, 1.1))
        self.canvas.bind(
            "<Control-Button-5>", lambda e: self._zoom_at(e.x, e.y, 1 / 1.1)
        )
        self.canvas.bind("<Motion>", self.on_mouse_move)

        self._build_adjust_panel(main)

        status_frame = ttk.Frame(self.root)
        status_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=6, pady=3)
        self.status = tk.StringVar(value="Open an image to start")
        ttk.Label(status_frame, textvariable=self.status, anchor=tk.W).pack(
            side=tk.LEFT
        )
        self.zoom_var = tk.StringVar(value="")
        ttk.Label(status_frame, textvariable=self.zoom_var, anchor=tk.E).pack(
            side=tk.RIGHT
        )

    def _build_adjust_panel(self, parent):
        frame = ttk.LabelFrame(parent, text="Adjustments", padding=8)
        frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(6, 0))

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

    def _bind_shortcuts(self):
        self.root.bind("<Control-o>", lambda e: self.open_image())
        self.root.bind("<Control-s>", lambda e: self.save_image())
        self.root.bind("<Control-z>", lambda e: self.undo())
        self.root.bind("<KeyPress-h>", self._on_h_key)
        self.root.bind("<KeyPress-H>", self._on_h_key)

    def _on_h_key(self, event):
        if isinstance(event.widget, (tk.Entry, ttk.Entry, tk.Text, ttk.Combobox)):
            return
        self.hand_var.set(not self.hand_var.get())
        self.on_hand_toggle()

    def _cancel_modes(self):
        self.crop_mode = False
        self.crop_start = None
        self.crop_rect = None
        self.text_mode = False
        self.shape_mode = False
        self.shape_start = None
        self.shape_preview = None
        self.canvas.config(cursor="hand2" if self.hand_mode else "")

    def _exit_hand_mode(self):
        if self.hand_mode:
            self.hand_mode = False
            self.hand_var.set(False)
            if self.canvas.cget("cursor") == "hand2":
                self.canvas.config(cursor="")

    def on_hand_toggle(self):
        if self.hand_var.get():
            if self.current_image is None:
                self.hand_var.set(False)
                return
            self._cancel_modes()
            self.hand_mode = True
            self.canvas.config(cursor="hand2")
            self.status.set("Hand tool: drag to pan the image")
        else:
            self.hand_mode = False
            self.canvas.config(cursor="")
            self.status.set("")

    def open_image(self):
        path = filedialog.askopenfilename(
            filetypes=[
                ("Images", "*.png *.jpg *.jpeg *.bmp *.gif *.webp"),
                ("All files", "*.*"),
            ]
        )
        if not path:
            return
        self._cancel_modes()
        self._exit_hand_mode()
        self._reset_adjust_state()
        self.current_image = Image.open(path).convert("RGBA")
        self.original = self.current_image.copy()
        self.undo_stack.clear()
        self.user_zoom = 1.0
        self.pan_x = self.pan_y = 0
        self.refresh()
        self.status.set(
            f"Opened: {path}  ({self.current_image.width}x{self.current_image.height})"
        )

    def save_image(self):
        if not self.current_image:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg"), ("All files", "*.*")],
        )
        if not path:
            return
        img = self.current_image
        if path.lower().endswith((".jpg", ".jpeg")):
            img = img.convert("RGB")
        img.save(path)
        self.status.set(f"Saved: {path}")

    def push_undo(self):
        self.undo_stack.append(self.current_image.copy())
        if len(self.undo_stack) > 25:
            self.undo_stack.pop(0)

    def undo(self):
        if self.adjusting:
            self.cancel_adjustments()
        if not self.undo_stack:
            self.status.set("Nothing to undo")
            return
        self.current_image = self.undo_stack.pop()
        self.refresh()
        self.status.set("Undo")

    def reset(self):
        if self.original is None:
            return
        if self.adjusting:
            self.current_image = self.adjust_base
            self._reset_adjust_state()
        self.push_undo()
        self.current_image = self.original.copy()
        self.pan_x = self.pan_y = 0
        self.refresh()
        self.status.set("Reset to original")

    def refresh(self):
        if self.current_image is None:
            return
        cw = max(self.canvas.winfo_width(), 1)
        ch = max(self.canvas.winfo_height(), 1)
        iw, ih = self.current_image.size
        fit = min(cw / iw, ch / ih, 1.0)
        self.scale = fit * self.user_zoom
        dw, dh = max(1, int(iw * self.scale)), max(1, int(ih * self.scale))

        disp = self.current_image.resize((dw, dh), Image.LANCZOS)
        self.photo = ImageTk.PhotoImage(disp)

        self.canvas.delete("all")
        self.offset_x = (cw - dw) // 2 + self.pan_x
        self.offset_y = (ch - dh) // 2 + self.pan_y
        self.image_item_id = self.canvas.create_image(
            self.offset_x, self.offset_y, anchor=tk.NW, image=self.photo
        )
        self.zoom_var.set(f"Zoom: {int(self.scale * 100)}%")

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
        self._zoom_at(
            self.canvas.winfo_width() // 2, self.canvas.winfo_height() // 2, 1.25
        )

    def zoom_out(self):
        if self.current_image is None:
            return
        self._zoom_at(
            self.canvas.winfo_width() // 2, self.canvas.winfo_height() // 2, 0.8
        )

    def on_mouse_wheel(self, evt):
        if self.current_image is None:
            return
        self._zoom_at(evt.x, evt.y, 1.1 if evt.delta > 0 else 1 / 1.1)

    def _zoom_at(self, cx, cy, factor):
        if self.current_image is None or self.scale <= 0:
            return
        ix = (cx - self.offset_x) / self.scale
        iy = (cy - self.offset_y) / self.scale
        self.user_zoom = max(0.05, min(20.0, self.user_zoom * factor))
        iw, ih = self.current_image.size
        cw = max(self.canvas.winfo_width(), 1)
        ch = max(self.canvas.winfo_height(), 1)
        fit = min(cw / iw, ch / ih, 1.0)
        new_scale = fit * self.user_zoom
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
        ix, iy = self.canvas_to_image(evt.x, evt.y)
        if 0 <= ix < self.current_image.width and 0 <= iy < self.current_image.height:
            self.zoom_var.set(f"({ix}, {iy})  Zoom: {int(self.scale * 100)}%")
        else:
            self.zoom_var.set(f"Zoom: {int(self.scale * 100)}%")

    def apply_filter(self, _=None):
        if self.current_image is None:
            return
        name = self.filter_var.get()
        self.filter_var.set("Filters")
        if name == "Filters":
            return
        self._cancel_modes()
        self._commit_pending_adjustments()
        self.push_undo()
        img = self.current_image

        if name == "Grayscale":
            alpha = img.split()[3] if img.mode == "RGBA" else None
            out = img.convert("L").convert("RGBA")
            if alpha:
                out.putalpha(alpha)
            img = out
        elif name == "Blur":
            img = img.filter(ImageFilter.BLUR)
        elif name == "Sharpen":
            img = img.filter(ImageFilter.SHARPEN)
        elif name == "Sepia":
            alpha = img.split()[3] if img.mode == "RGBA" else None
            gray = img.convert("L")
            out = ImageOps.colorize(
                gray, black="#382814", white="#f0e6d2", mid="#b8916b"
            )
            if alpha:
                out.putalpha(alpha)
            img = out if out.mode == "RGBA" else out.convert("RGBA")
        elif name == "Invert":
            if img.mode == "RGBA":
                r, g, b, a = img.split()
                r, g, b = (c.point(lambda p: 255 - p) for c in (r, g, b))
                img = Image.merge("RGBA", (r, g, b, a))
            else:
                img = Image.eval(img, lambda p: 255 - p).convert("RGBA")
        elif name == "Brightness+":
            img = _enhance(img, "Brightness", 1.2)
        elif name == "Brightness-":
            img = _enhance(img, "Brightness", 0.8)
        elif name == "Contrast+":
            img = _enhance(img, "Contrast", 1.2)
        elif name == "Contrast-":
            img = _enhance(img, "Contrast", 0.8)

        self.current_image = img
        self.refresh()
        self.status.set(f"Applied filter: {name}")

    def _on_adjust_change(self, name, value):
        if self.current_image is None:
            return
        value = float(value)
        if not self.adjusting:
            self.adjust_base = self.current_image.copy()
            self.adjusting = True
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
        self._reset_adjust_state()
        self.status.set("Adjustments applied")

    def cancel_adjustments(self):
        if not self.adjusting:
            return
        self.current_image = self.adjust_base
        self._reset_adjust_state()
        self.refresh()
        self.status.set("Adjustments cancelled")

    def _commit_pending_adjustments(self):
        if self.adjusting and self.adjust_base is not None:
            self.apply_adjustments()

    def start_crop(self):
        if self.current_image is None:
            return
        self._cancel_modes()
        self._exit_hand_mode()
        self.crop_mode = True
        self.crop_start = None
        self.canvas.config(cursor="crosshair")
        self.status.set("Crop: drag on the image, then release")

    def rotate_dialog(self):
        if self.current_image is None:
            return
        angle = simpledialog.askfloat(
            "Rotate",
            "Angle in degrees (clockwise):",
            initialvalue=90,
            minvalue=-360,
            maxvalue=360,
            parent=self.root,
        )
        if angle is None:
            return
        self._cancel_modes()
        self._commit_pending_adjustments()
        self.push_undo()
        self.current_image = self.current_image.rotate(-angle, expand=True)
        self.pan_x = self.pan_y = 0
        self.refresh()
        self.status.set(f"Rotated {angle}°")

    def resize_dialog(self):
        if self.current_image is None:
            return
        w, h = self.current_image.size
        new_w = simpledialog.askinteger(
            "Resize",
            f"New width (current {w}):",
            initialvalue=w,
            minvalue=1,
            parent=self.root,
        )
        if not new_w:
            return
        new_h = max(1, int(h * new_w / w))
        self._cancel_modes()
        self._commit_pending_adjustments()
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
            self.root, self.pending_text, self.pending_font_size, self.pending_color
        )
        if dlg.result is None:
            return
        self.pending_text, self.pending_font_size, self.pending_color = dlg.result
        self.text_mode = True
        self.canvas.config(cursor="tcross")
        self.status.set(f"Click on the image to place: '{self.pending_text}'")

    def _load_font(self, size):
        for candidate in (
            "arial.ttf",
            "Arial.ttf",
            "DejaVuSans.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ):
            try:
                return ImageFont.truetype(candidate, size)
            except OSError:
                continue
        try:
            return ImageFont.load_default(size=size)
        except TypeError:
            return ImageFont.load_default()

    def place_text(self, ix, iy):
        self._commit_pending_adjustments()
        self.push_undo()
        draw = ImageDraw.Draw(self.current_image)
        font = self._load_font(self.pending_font_size)
        draw.text(
            (ix, iy), self.pending_text, fill=self.pending_color, font=font, anchor="mm"
        )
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
            draw.line((x0, y0, x1, y1), fill=self.shape_color, width=self.shape_width)
            angle = math.atan2(y1 - y0, x1 - x0)
            ah = max(self.shape_width * 4, 15)
            head_angle = math.pi / 7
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
            self.crop_start = (evt.x, evt.y)
            self.crop_rect = None
        elif self.text_mode:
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
        if self.crop_mode and self.crop_start:
            if self.crop_rect:
                self.canvas.delete(self.crop_rect)
            x0, y0 = self.crop_start
            self.crop_rect = self.canvas.create_rectangle(
                x0, y0, evt.x, evt.y, outline="yellow", width=2, dash=(4, 4)
            )
        elif self.shape_mode and self.shape_start:
            if self.shape_preview:
                self.canvas.delete(self.shape_preview)
            x0, y0 = self.shape_start
            x1, y1 = evt.x, evt.y
            if self.shape_type in ("Line", "Arrow"):
                self.shape_preview = self.canvas.create_line(
                    x0,
                    y0,
                    x1,
                    y1,
                    fill=self.shape_color,
                    width=self.shape_width,
                    arrow=tk.LAST if self.shape_type == "Arrow" else tk.NONE,
                )
            elif self.shape_type == "Rectangle":
                self.shape_preview = self.canvas.create_rectangle(
                    x0, y0, x1, y1, outline=self.shape_color, width=self.shape_width
                )
            elif self.shape_type == "Ellipse":
                self.shape_preview = self.canvas.create_oval(
                    x0, y0, x1, y1, outline=self.shape_color, width=self.shape_width
                )

    def on_mouse_up(self, evt):
        if self.hand_mode:
            self.pan_anchor = None
            return
        if self.crop_mode and self.crop_start:
            x0, y0 = self.crop_start
            x1, y1 = evt.x, evt.y
            self._cancel_modes()

            ix0, iy0 = self.canvas_to_image(min(x0, x1), min(y0, y1))
            ix1, iy1 = self.canvas_to_image(max(x0, x1), max(y0, y1))
            W, H = self.current_image.size
            ix0, iy0 = max(0, ix0), max(0, iy0)
            ix1, iy1 = min(W, ix1), min(H, iy1)

            if ix1 - ix0 < 5 or iy1 - iy0 < 5:
                self.status.set("Crop cancelled (selection too small)")
                self.refresh()
                return

            self._commit_pending_adjustments()
            self.push_undo()
            self.current_image = self.current_image.crop((ix0, iy0, ix1, iy1))
            self.pan_x = self.pan_y = 0
            self.refresh()
            self.status.set(f"Cropped to {ix1 - ix0}x{iy1 - iy0}")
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

            self._commit_pending_adjustments()
            self.push_undo()
            self._draw_shape(ix0, iy0, ix1, iy1)
            self.refresh()
            self.status.set(f"Drew {self.shape_type}")
            return


if __name__ == "__main__":
    root = tk.Tk()
    SimplePhotoshop(root)
    root.mainloop()
