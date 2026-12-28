"""Application entry point and top-level window state."""

import ctypes
import tkinter as tk
from tkinter import ttk

import sv_ttk
from tkinterdnd2 import TkinterDnD

from .canvas import CanvasMixin
from .dialogs import ConfirmDialog
from .documents import DocumentMixin
from .effects import EffectsMixin
from .tools import ToolsMixin
from .ui import UIMixin


class Motaka(UIMixin, DocumentMixin, CanvasMixin, EffectsMixin, ToolsMixin):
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


def run():
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("com.motaka.app")
    except Exception:
        pass

    root = TkinterDnD.Tk()
    Motaka(root)

    try:
        import pyi_splash
    except ImportError:
        pyi_splash = None
    if pyi_splash is not None:
        pyi_splash.close()

    root.mainloop()
