<p align="center">
  <img src="motaka.png" alt="Motaka icon" width="120">
</p>

# Motaka

A simple image editor built with Python, Tkinter, and Pillow. Side project for uni.

why Motaka ? its just a formal version of pillow in persian

## Features

- Open / save images (PNG, JPEG, BMP, GIF, WEBP)
- Drag and drop images onto the canvas
- Filters: Grayscale, Blur, Sharpen, Sepia, Invert, Brightness ±, Contrast ±
- Adjustments panel: Brightness, Contrast, Saturation, Sharpness (live preview)
- Crop, rotate, resize
- Add text (custom size and color)
- Draw shapes: rectangle, ellipse, line, arrow
- Zoom (Ctrl + wheel, +/− buttons, Fit) and pan (hand tool, or H key)
- Undo and reset to original
- Transparency checkerboard for images with alpha

## Build a single .exe

```bash
pyinstaller --onefile --windowed --name Motaka --collect-all tkinterdnd2 --collect-all sv_ttk --hidden-import sv_ttk --hidden-import PIL._tkinter_finder motaka.py
```

Output: `dist/Motaka.exe`

## Dependencies

| Package | Purpose |
|---|---|
| `pillow` | Image processing |
| `sv-ttk` | Dark theme for ttk |
| `tkinter-icons[material]` | Icon font for the sidebar |
| `tkinterdnd2` | Drag and drop support |


```bash
pip install pillow sv-ttk "tkinter-icons[material]" tkinterdnd2
```
