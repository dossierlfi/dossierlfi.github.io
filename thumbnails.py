from PIL import Image, ImageOps

SIZE = (320, 240)

def thumbnail_path(image):
    return f"thumbnails/{image.removeprefix('images/')}.webp"

def write_thumbnail(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(source) as original:
        ImageOps.fit(original.convert("RGB"), SIZE).save(target, quality=80)
