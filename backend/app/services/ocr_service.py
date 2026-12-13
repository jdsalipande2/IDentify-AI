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
    """Extract recognized text, confidence scores, and coordinates."""

    ocr = get_ocr_engine()
    results = ocr.predict(image_path)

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
            extracted_data.append({
                "text": text,
                "confidence": float(confidence),
                "box": box.tolist(),
            })

    return extracted_data
