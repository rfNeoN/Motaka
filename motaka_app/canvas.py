"""Image canvas rendering, panning, and zoom controls."""

import tkinter as tk

from PIL import Image, ImageTk


class CanvasMixin:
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

