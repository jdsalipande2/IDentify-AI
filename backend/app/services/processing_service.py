import re
import tempfile

from PIL import Image
from app.services.confidence_service import evaluate_confidence
from pathlib import Path

from app.database import BASE_DIR
from app.services.record_service import (
    get_record,
    update_record_status
)
from app.services.ocr_service import extract_text
from app.services.field_extraction_service import extract_fields
from app.services.field_validation_service import validate_fields
from app.services.review_service import determine_fields_review_status
from app.services.field_storage_service import save_extracted_fields
from app.services.record_review_service import evaluate_record_review


def merge_fields(front_fields: dict | None, back_fields: dict | None) -> dict:
    """Combine extracted fields from the front and back ID images."""

    merged_fields = {}

    # Add fields extracted from the front image.
    if front_fields:
        merged_fields.update(front_fields)

    # Add fields extracted from the back image.
    if back_fields:
        merged_fields.update(back_fields)

    return merged_fields



def extract_blood_type_fallback(
    image_path: Path,
    ocr_results: list[dict],
    field_results: dict,
) -> None:
    """Retry blood type recognition using a targeted image crop."""

    if field_results["blood_type"]["value"] is not None:
        return

    # Locate the blood type label.
    label_item = next(
        (
            item for item in ocr_results
            if re.search(
                r"blood\s*type|uri\s+ng\s+dugo",
                item["text"],
                re.IGNORECASE
            )
        ),
        None
    )

    if label_item is None or not label_item.get("box"):
        return

    _, label_y1, label_x2, label_y2 = label_item["box"]

    with Image.open(image_path) as image:
        width, height = image.size

        # Crop the area immediately below the blood type label.
        crop = image.crop((
            max(0, int(label_item["box"][0]) - 35),
            max(0, int(label_y2) - 5),
            min(width, int(label_x2) + 265),
            min(height, int(label_y2) + 76),
        ))

        with tempfile.TemporaryDirectory() as temp_dir:
            crop_path = Path(temp_dir) / "blood_type_crop.png"
            crop.save(crop_path)

            targeted_results = extract_text(str(crop_path))

    # Accept only recognized blood type values.
    valid_values = {"A", "B", "AB", "O", "0", "A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"}

    candidates = []

    for item in targeted_results:
        value = item["text"].strip().upper()

        if value in valid_values:
            # OCR may confuse the letter O with the digit zero.
            if value.startswith("0"):
                value = "O" + value[1:]

            candidates.append((value, item["confidence"]))

    if not candidates:
        return

    value, confidence = max(candidates, key=lambda candidate: candidate[1])

    field_results["blood_type"] = {
        "value": value,
        "confidence": confidence,
        "status": "extracted",
        **evaluate_confidence(confidence)
    }



def process_record(record_id: str) -> dict:
    """Run OCR, extract fields, and save the results for a person record."""

    record = get_record(record_id)

    if record is None:
        raise ValueError("Person record not found.")

    # Mark the record as currently processing.
    update_record_status(record_id, "processing")

    try:
        extracted_data = {
            "record_id": record_id,
            "front": None,
            "back": None
        }

        # Process each available image independently.
        for side in ("front", "back"):
            image_path = record[f"{side}_image_path"]

            if not image_path:
                continue

            full_image_path = BASE_DIR / image_path

            if not full_image_path.is_file():
                raise FileNotFoundError(
                    f"The {side} image for this record could not be found."
                )

            # Recognize text from the image.
            ocr_results = extract_text(str(full_image_path))

            print(f"\n--- {side.upper()} OCR DIAGNOSTICS ---")
            print(f"Detected text regions: {len(ocr_results)}")

            for index, item in enumerate(ocr_results):
                print({
                    "index": index,
                    "contains_colon": ":" in item["text"],
                    "text_length": len(item["text"]),
                    "confidence": round(item["confidence"], 3)
                })

            # Extract fields based on the image side.
            field_results = extract_fields(ocr_results, side)

            # Retry blood type recognition if the normal OCR missed it.
            if side == "back":
                extract_blood_type_fallback(
                    full_image_path,
                    ocr_results,
                    field_results
                )

            extracted_data[side] = {
                "ocr_results": ocr_results,
                "fields": field_results
            }

        # Combine fields after processing all available images.
        merged_fields = merge_fields(
            extracted_data["front"]["fields"]
            if extracted_data["front"] else None,

            extracted_data["back"]["fields"]
            if extracted_data["back"] else None
        )

        # Validate and evaluate all consolidated fields.
        validated_fields = validate_fields(merged_fields)

        reviewed_fields = determine_fields_review_status(
            validated_fields
        )

        # Save the consolidated fields into SQLite.
        save_extracted_fields(record_id, reviewed_fields)

        extracted_data["fields"] = reviewed_fields

        # Evaluate the record based on required fields and verification.
        record_review = evaluate_record_review(record_id)

        extracted_data["record_review"] = record_review

        return extracted_data

    except Exception:
        # Mark the record as failed if processing encounters an error.
        update_record_status(record_id, "failed")
        raise
