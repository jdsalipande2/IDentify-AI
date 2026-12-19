from paddleocr import PaddleOCR

# Initialize the OCR engine using CPU inference.
ocr = PaddleOCR(
    lang="en",
    device="cpu",
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False,
    engine="paddle",
)

# Process the synthetic document.
results = ocr.predict("sample_data/ocr_test.png")

# Display recognized text and confidence scores.
for result in results:
    recognized_texts = result["rec_texts"]
    confidence_scores = result["rec_scores"]

    for text, confidence in zip(recognized_texts, confidence_scores):
        print(f"{text} | Confidence: {confidence:.4f}")