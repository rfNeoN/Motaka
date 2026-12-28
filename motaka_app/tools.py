"""Crop, resize, text, shape, and pointer interaction tools."""

import math
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageDraw, ImageFont

from .dialogs import NumberDialog, ShapeDialog, TextDialog


class ToolsMixin:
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
