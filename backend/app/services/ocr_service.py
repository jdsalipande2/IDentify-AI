from paddleocr import PaddleOCR

# Store one OCR engine instance for reuse.
_ocr_engine = None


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
    """Extract recognized text and confidence scores from an image."""

    ocr = get_ocr_engine()

    results = ocr.predict(image_path)

    extracted_data = []

    for result in results:
        recognized_texts = result["rec_texts"]
        confidence_scores = result["rec_scores"]

        for text, confidence in zip(
            recognized_texts,
            confidence_scores
        ):
            extracted_data.append({
                "text": text,
                "confidence": float(confidence)
            })

    return extracted_data