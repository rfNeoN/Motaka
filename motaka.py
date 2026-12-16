import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog, colorchooser

from PIL import Image, ImageDraw, ImageFont, ImageFilter
from PIL import ImageEnhance, ImageOps, ImageTk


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


class SimplePhotoshop:
    def __init__(self, root):
        self.root = root
        root.title("Simple Photoshop")
        root.state("zoomed")

        self.current_image = None
        self.original = None
        self.undo_stack = []
        self.photo = None

        self.scale = 1.0
        self.offset_x = self.offset_y = 0

        self.crop_mode = False
        self.crop_start = None
        self.crop_rect = None
        self.text_mode = False
        self.pending_text = ""
        self.pending_font_size = 30
        self.pending_color = "red"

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
        ttk.Button(bar, text="Add Text", command=self.start_text).pack(
            side=tk.LEFT, padx=2
        )

        self.canvas = tk.Canvas(self.root, bg="#2b2b2b", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<ButtonPress-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)
        self.canvas.bind("<Configure>", lambda e: self.refresh())

        self.status = tk.StringVar(value="Open an image to start")
        ttk.Label(self.root, textvariable=self.status, anchor=tk.W).pack(
            side=tk.BOTTOM, fill=tk.X, padx=6, pady=3
        )

    def _bind_shortcuts(self):
        self.root.bind("<Control-o>", lambda e: self.open_image())
        self.root.bind("<Control-s>", lambda e: self.save_image())
        self.root.bind("<Control-z>", lambda e: self.undo())

    def open_image(self):
        path = filedialog.askopenfilename(
            filetypes=[
                ("Images", "*.png *.jpg *.jpeg *.bmp *.gif *.webp"),
                ("All files", "*.*"),
            ]
        )
        if not path:
            return
        self.current_image = Image.open(path).convert("RGBA")
        self.original = self.current_image.copy()
        self.undo_stack.clear()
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
        if not self.undo_stack:
            self.status.set("Nothing to undo")
            return
        self.current_image = self.undo_stack.pop()
        self.refresh()
        self.status.set("Undo")

    def reset(self):
        if self.original is None:
            return
        self.push_undo()
        self.current_image = self.original.copy()
        self.refresh()
        self.status.set("Reset to original")

    def refresh(self):
        if self.current_image is None:
            return
        cw = max(self.canvas.winfo_width(), 1)
        ch = max(self.canvas.winfo_height(), 1)
        iw, ih = self.current_image.size
        self.scale = min(cw / iw, ch / ih, 1.0)
        dw, dh = int(iw * self.scale), int(ih * self.scale)

        disp = self.current_image.resize((dw, dh), Image.LANCZOS)
        self.photo = ImageTk.PhotoImage(disp)

        self.canvas.delete("all")
        self.offset_x = (cw - dw) // 2
        self.offset_y = (ch - dh) // 2
        self.canvas.create_image(
            self.offset_x, self.offset_y, anchor=tk.NW, image=self.photo
        )

    def canvas_to_image(self, cx, cy):
        return int((cx - self.offset_x) / self.scale), int(
            (cy - self.offset_y) / self.scale
        )

    def apply_filter(self, _=None):
        if self.current_image is None:
            return
        name = self.filter_var.get()
        self.filter_var.set("Filters")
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
            img = ImageEnhance.Brightness(img).enhance(1.2)
        elif name == "Brightness-":
            img = ImageEnhance.Brightness(img).enhance(0.8)
        elif name == "Contrast+":
            img = ImageEnhance.Contrast(img).enhance(1.2)
        elif name == "Contrast-":
            img = ImageEnhance.Contrast(img).enhance(0.8)

        self.current_image = img
        self.refresh()
        self.status.set(f"Applied filter: {name}")

    def start_crop(self):
        if self.current_image is None:
            return
        self.crop_mode = True
        self.crop_start = None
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
        )
        if angle is None:
            return
        self.push_undo()
        self.current_image = self.current_image.rotate(-angle, expand=True)
        self.refresh()
        self.status.set(f"Rotated {angle}°")

    def resize_dialog(self):
        if self.current_image is None:
            return
        w, h = self.current_image.size
        new_w = simpledialog.askinteger(
            "Resize", f"New width (current {w}):", initialvalue=w, minvalue=1
        )
        if not new_w:
            return
        new_h = int(h * new_w / w)  
        self.push_undo()
        self.current_image = self.current_image.resize((new_w, new_h), Image.LANCZOS)
        self.refresh()
        self.status.set(f"Resized to {new_w}x{new_h}")

    def start_text(self):
        if self.current_image is None:
            return
        dlg = TextDialog(
            self.root, self.pending_text, self.pending_font_size, self.pending_color
        )
        if dlg.result is None:
            return  
        self.pending_text, self.pending_font_size, self.pending_color = dlg.result
        self.text_mode = True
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
        self.push_undo()
        draw = ImageDraw.Draw(self.current_image)
        font = self._load_font(self.pending_font_size)
        draw.text(
            (ix, iy), self.pending_text, fill=self.pending_color, font=font, anchor="mm"
        )  
        self.text_mode = False
        self.refresh()
        self.status.set(f"Text placed at ({ix}, {iy}) (centered)")

    def on_mouse_down(self, evt):
        if self.crop_mode:
            self.crop_start = (evt.x, evt.y)
            self.crop_rect = None
        elif self.text_mode:
            ix, iy = self.canvas_to_image(evt.x, evt.y)
            self.place_text(ix, iy)

    def on_mouse_drag(self, evt):
        if not (self.crop_mode and self.crop_start):
            return
        if self.crop_rect:
            self.canvas.delete(self.crop_rect)
        x0, y0 = self.crop_start
        self.crop_rect = self.canvas.create_rectangle(
            x0, y0, evt.x, evt.y, outline="yellow", width=2, dash=(4, 4)
        )

    def on_mouse_up(self, evt):
        if not (self.crop_mode and self.crop_start):
            return
        x0, y0 = self.crop_start
        x1, y1 = evt.x, evt.y
        self.crop_mode = False
        self.crop_start = None

        ix0, iy0 = self.canvas_to_image(min(x0, x1), min(y0, y1))
        ix1, iy1 = self.canvas_to_image(max(x0, x1), max(y0, y1))
        W, H = self.current_image.size
        ix0, iy0 = max(0, ix0), max(0, iy0)
        ix1, iy1 = min(W, ix1), min(H, iy1)

        if ix1 - ix0 < 5 or iy1 - iy0 < 5:
            self.status.set("Crop cancelled (selection too small)")
            self.refresh()
            return

        self.push_undo()
        self.current_image = self.current_image.crop((ix0, iy0, ix1, iy1))
        self.refresh()
        self.status.set(f"Cropped to {ix1 - ix0}x{iy1 - iy0}")


if __name__ == "__main__":
    root = tk.Tk()
    SimplePhotoshop(root)
    root.mainloop()
