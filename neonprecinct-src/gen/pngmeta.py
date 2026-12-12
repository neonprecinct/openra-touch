from PIL import Image, PngImagePlugin
def save_sheet(frames, path, cols=None, meta=None):
    """frames: list of RGBA images of the same size. Saves an RGBA sheet with OpenRA PngSheet metadata."""
    w, h = frames[0].size
    n = len(frames)
    cols = cols or min(n, max(1, 2048 // w))
    rows = (n + cols - 1) // cols
    sheet = Image.new('RGBA', (cols * w, rows * h), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        sheet.paste(f, ((i % cols) * w, (i // cols) * h))
    info = PngImagePlugin.PngInfo()
    info.add_text('FrameSize', '%d,%d' % (w, h))
    info.add_text('FrameAmount', str(n))
    for k, v in (meta or {}).items(): info.add_text(k, v)
    sheet.save(path, pnginfo=info, optimize=True)
