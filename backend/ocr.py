"""Read Thai and English text from an uploaded image."""

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PIL.Image import Image as PillowImage


IMAGE_SUFFIXES = {".bmp", ".jpeg", ".jpg", ".png", ".webp"}


def _straighten(image: "PillowImage") -> "PillowImage":
    """Estimate small camera tilt from horizontal lines of text."""
    from PIL import Image, ImageOps

    preview = image.copy()
    preview.thumbnail((640, 640), Image.Resampling.LANCZOS)
    ink = ImageOps.invert(preview)

    def line_score(angle: int) -> int:
        rotated = ink.rotate(angle, resample=Image.Resampling.BILINEAR, fillcolor=0)
        rows = list(rotated.resize((1, rotated.height), Image.Resampling.BOX).getdata())
        return sum((after - before) ** 2 for before, after in zip(rows, rows[1:]))

    baseline = line_score(0)
    angle, score = max(((angle, line_score(angle)) for angle in range(-20, 21, 2)),
                       key=lambda candidate: candidate[1])
    if angle and score > baseline * 1.15:
        return image.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True, fillcolor=255)
    return image


def read_image_text(path: str | Path, *, config: str = "", enhance: bool = False, orientation_confidence: float = 5) -> str:
    try:
        import pytesseract
        from PIL import Image, ImageFilter, ImageOps
    except ImportError as error:
        raise RuntimeError("Install Pillow and pytesseract to read images") from error

    try:
        with Image.open(path) as source:
            image = ImageOps.exif_transpose(source)
            if enhance:
                try:
                    orientation = pytesseract.image_to_osd(
                        image, config="--dpi 150", output_type=pytesseract.Output.DICT
                    )
                except pytesseract.TesseractError:
                    orientation = {}
                rotation = orientation.get("rotate")
                if rotation in (90, 180, 270) and orientation.get("orientation_conf", 0) >= orientation_confidence:
                    image = image.rotate(-rotation, expand=True)
                image = ImageOps.autocontrast(ImageOps.grayscale(image), cutoff=1)
                image = _straighten(image)
                longest_side = max(image.size)
                target = min(2800, max(2200, longest_side))
                scale = min(3, target / longest_side)
                if scale != 1:
                    image = image.resize(
                        tuple(max(1, round(side * scale)) for side in image.size),
                        Image.Resampling.LANCZOS,
                    )
                image = image.filter(ImageFilter.UnsharpMask(radius=1.4, percent=125, threshold=3))
            try:
                return pytesseract.image_to_string(image, lang="eng+tha", config=config)
            except pytesseract.TesseractError:
                return pytesseract.image_to_string(image, lang="eng", config=config)
    except pytesseract.TesseractNotFoundError as error:
        raise RuntimeError("Install Tesseract to read images") from error
    except OSError as error:
        raise ValueError("Could not read the image") from error
