<p align="center">
  <img src="motaka.png" alt="Motaka icon" width="120">
</p>

# Motaka

A simple image editor built with Python, Tkinter, and Pillow. Side project for uni.

why Motaka ? its just a formal version of pillow in persian

## Features

- Open images PNG, JPEG, BMP, GIF, WEBP
- Save as PNG, JPEG, BMP, GIF, WEBP, TIFF
- Drag and drop images onto the canvas.
- Filters: Grayscale, Blur, Sharpen, Sepia, Invert, Brightness ±, Contrast ±
- Adjustments panel: Brightness, Contrast, Saturation, Sharpness (live preview)
- Crop, rotate, resize
- Add text (custom size and color)
- Draw shapes: rectangle, ellipse, line, arrow
- Zoom (Ctrl + wheel, +/− buttons, Fit) and pan (hand tool, or H key)
- Undo and reset to original
- Transparency checkerboard for images with alpha

## Build a single .exe from source

```bash
pyinstaller --onefile --windowed --name Motaka --icon=motaka.ico --add-data "motaka.ico;." --splash splash.png --collect-all tkinterdnd2 --collect-all sv_ttk --hidden-import sv_ttk --hidden-import PIL._tkinter_finder --hidden-import pywinstyles motaka.py
```

Output: `dist/Motaka.exe`

## Dependencies

| Package | Purpose |
|---|---|
| `pillow` | Image processing |
| `sv-ttk` | Dark theme for ttk |
| `tkinter-icons[material]` | Icon font for the sidebar |
| `tkinterdnd2` | Drag and drop support |
| `pywinstyles` | Dark window title bar (Windows only) |

**Build only:**

| Package | Purpose |
|---|---|
| `pyinstaller` | Packages the app into a standalone executable |

```bash
pip install pillow sv-ttk "tkinter-icons[material]" tkinterdnd2
```
```bash
pip install pywinstyles  # Windows only — dark title bar
```

## Why a single file?

This project was built in a rush with a lot of AI assistance, which means:

- The source code is one big `motaka.py` file (a proud 1000+ lines).
- Don't look at the commit history. I don't even know what I did.
- There is exactly one (1) file. You want to fix a bug? You scroll. A lot.


It works. That's the important part :)

If you're here to learn best practices — look away.
