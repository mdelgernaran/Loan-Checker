"""Read Thai and English text from an uploaded image."""

from pathlib import Path


IMAGE_SUFFIXES = {".bmp", ".jpeg", ".jpg", ".png", ".webp"}


def read_image_text(path: str | Path, *, config: str = "") -> str:
    try:
        import pytesseract
        from PIL import Image, ImageOps
    except ImportError as error:
        raise RuntimeError("Install Pillow and pytesseract to read images") from error

    try:
        with Image.open(path) as source:
            image = ImageOps.exif_transpose(source)
            try:
                return pytesseract.image_to_string(image, lang="eng+tha", config=config)
            except pytesseract.TesseractError:
                return pytesseract.image_to_string(image, lang="eng", config=config)
    except pytesseract.TesseractNotFoundError as error:
        raise RuntimeError("Install Tesseract to read images") from error
    except OSError as error:
        raise ValueError("Could not read the image") from error
