"""Opening, saving, and keeping track of image document history."""

from io import BytesIO
import tkinter as tk
from tkinter import filedialog, messagebox

from PIL import Image, ImageDraw

from .dialogs import CompressDialog, ConfirmDialog, WarningDialog


class DocumentMixin:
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
