<p align="center">
  <img src="motaka.png" alt="Motaka icon" width="120">
</p>

# Motaka

A simple image editor built with Python, Tkinter, and Pillow. Side project for uni.

why Motaka ? its just a formal version of pillow in persian

## Features

- Open images PNG, JPEG, BMP, GIF, WEBP
- Save as PNG, JPEG, BMP, GIF, WEBP, TIFF
- Drag and drop images onto the canvas
- Filters: Grayscale, Sepia, Invert, Blur (live preview)
- Adjustments: Brightness, Contrast, Saturation, Sharpness (live preview)
- Crop, rotate, resize
- Add text (custom size and color)
- Draw shapes: rectangle, ellipse, line, arrow
- Zoom (Ctrl + wheel, +/−, Fit) and pan (hand tool, H key)
- Undo / Redo (Ctrl+Z / Ctrl+Y), Reset
- Compress dialog (JPEG/WebP, quality slider, size estimate, preview)
- Unsaved-changes prompt on close / open / drop
- Transparency warning when saving
- Transparency checkerboard

## Build from source

```bash
pip install pillow sv-ttk "tkinter-icons[material]" tkinterdnd2 pywinstyles pyinstaller
pyinstaller Motaka.spec --noconfirm
```

Output: `dist/Motaka.exe`

The `Motaka.spec` file contains all the build configuration — icon, splash screen, dependencies, and excludes. No extra flags needed.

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
