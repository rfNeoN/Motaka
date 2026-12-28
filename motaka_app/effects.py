"""Image adjustments, filters, and rotation controls."""

import tkinter as tk

from PIL import Image, ImageEnhance, ImageFilter, ImageOps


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


class EffectsMixin:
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

