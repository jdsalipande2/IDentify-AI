from pathlib import Path

from app.services.ocr_service import extract_text


# Locate the synthetic OCR test image.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
IMAGE_PATH = PROJECT_ROOT / "sample_data" / "ocr_test.png"


def test_extract_text():
    """Check whether the OCR service can recognize text."""

    extracted_data = extract_text(str(IMAGE_PATH))

    assert isinstance(extracted_data, list)
    assert len(extracted_data) > 0

    for item in extracted_data:
        assert "text" in item
        assert "confidence" in item
        assert isinstance(item["text"], str)
        assert isinstance(item["confidence"], float)

    print("\nRecognized text:")

    for item in extracted_data:
        print(
            f'{item["text"]} | '
            f'Confidence: {item["confidence"]:.4f}'
        )

    print("\nSUCCESS: OCR service test passed!")


if __name__ == "__main__":
    test_extract_text()