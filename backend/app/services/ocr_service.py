from paddleocr import PaddleOCR
from PIL import Image, ImageOps
import tempfile
from pathlib import Path

# Store one OCR engine instance for reuse.
_ocr_engine = None


def normalize_image(image_path: str) -> tuple[Image.Image, float]:
    """Normalize image size and color mode while preserving aspect ratio."""

    with Image.open(image_path) as original:
        image = ImageOps.exif_transpose(original)
        image = image.convert("RGB")

        original_width, original_height = image.size
        max_dimension = max(original_width, original_height)

        target_dimension = 1600
        max_allowed_dimension = 3000

        if max_dimension < target_dimension:
            scale = target_dimension / max_dimension
        elif max_dimension > max_allowed_dimension:
            scale = max_allowed_dimension / max_dimension
        else:
            scale = 1.0

        if scale != 1.0:
            new_width = round(original_width * scale)
            new_height = round(original_height * scale)

            image = image.resize(
                (new_width, new_height),
                Image.Resampling.LANCZOS,
            )

        return image.copy(), scale


def get_ocr_engine():
    """Initialize the OCR engine only when first needed."""

    global _ocr_engine

    if _ocr_engine is None:
        _ocr_engine = PaddleOCR(
            lang="en",
            device="cpu",
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
            engine="paddle",
        )

    return _ocr_engine


def extract_text(image_path: str) -> list[dict]:
    """Extract recognized text, confidence scores, and original-scale coordinates."""

    ocr = get_ocr_engine()

    normalized_image, scale = normalize_image(image_path)

    with tempfile.TemporaryDirectory() as temp_dir:
        normalized_path = Path(temp_dir) / "normalized.png"
        normalized_image.save(normalized_path, format="PNG")

        results = ocr.predict(str(normalized_path))

    extracted_data = []

    for result in results:
        recognized_texts = result["rec_texts"]
        confidence_scores = result["rec_scores"]
        text_boxes = result["rec_boxes"]

        for text, confidence, box in zip(
            recognized_texts,
            confidence_scores,
            text_boxes,
        ):
            original_box = (box / scale).tolist()

            extracted_data.append({
                "text": text,
                "confidence": float(confidence),
                "box": original_box,
            })

    return extracted_data