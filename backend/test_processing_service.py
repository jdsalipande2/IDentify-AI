from pathlib import Path

from app.database import initialize_database
from app.services.record_service import (
    create_record,
    update_image_path,
    get_record
)
from app.services.processing_service import process_record
from app.services.field_storage_service import get_extracted_fields



# Initialize the database.
initialize_database()

# Locate our synthetic test image.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
IMAGE_PATH = "sample_data/ocr_test.png"

FRONT_IMAGE_PATH = "sample_data/synthetic_front.png"
BACK_IMAGE_PATH = "sample_data/synthetic_back.png"


# Create a person record.
record_id = create_record()

# Attach the synthetic image to both sides.
# This is only for testing the processing workflow.
update_image_path(record_id, "front", IMAGE_PATH)
update_image_path(record_id, "back", IMAGE_PATH)

print(f"Testing person record: {record_id}")

# Process the person's images.
results = process_record(record_id)

# Verify the final status of the complete record.
saved_record = get_record(record_id)

assert saved_record["status"] == "needs_review"

print("SUCCESS: Complete record status updated to needs_review!")

# Verify that extracted fields were saved in SQLite.
saved_fields = get_extracted_fields(record_id)

assert len(saved_fields) == 11
assert saved_fields["last_name"]["value"] == "SANTOS"
assert saved_fields["given_name"]["value"] == "JUAN"
assert saved_fields["middle_name"]["value"] == "DELA CRUZ"
assert saved_fields["date_of_birth"]["normalized_value"] == "2000-01-15"
assert saved_fields["sex"]["value"] == "MALE"
assert saved_fields["blood_type"]["value"] == "O+"

print("\nSUCCESS: All 11 extracted fields were saved and retrieved from SQLite!")

# Verify that both sides were processed.
assert results["record_id"] == record_id

assert results["front"] is not None
assert results["back"] is not None

# Verify raw OCR results.
assert len(results["front"]["ocr_results"]) > 0
assert len(results["back"]["ocr_results"]) > 0

# Verify structured field extraction.
assert results["front"]["fields"]["last_name"]["value"] == "SANTOS"
assert results["front"]["fields"]["given_name"]["value"] == "JUAN"

assert "last_name" not in results["back"]["fields"]
assert "given_name" not in results["back"]["fields"]
assert "sex" in results["back"]["fields"]
assert "blood_type" in results["back"]["fields"]

# Verify the consolidated fields.
assert len(results["fields"]) == 11

assert results["fields"]["last_name"]["value"] == "SANTOS"
assert results["fields"]["given_name"]["value"] == "JUAN"
assert results["fields"]["middle_name"]["value"] == "DELA CRUZ"
assert results["fields"]["sex"]["value"] == "MALE"
assert results["fields"]["blood_type"]["value"] == "O+"

# Verify field validation.
assert results["fields"]["blood_type"]["validation_status"] == "valid"
assert results["fields"]["sex"]["validation_status"] == "valid"
assert results["fields"]["pcn"]["validation_status"] == "not_applicable"

print("\nCONSOLIDATED PERSON FIELDS:")

for field_name, field_data in results["fields"].items():
    print(f"{field_name}: {field_data}")

print("\nFRONT IMAGE OCR RESULTS:")

for item in results["front"]["ocr_results"]:
    print(f'{item["text"]} | Confidence: {item["confidence"]:.4f}')

print("\nFRONT IMAGE EXTRACTED FIELDS:")

for field_name, field_data in results["front"]["fields"].items():
    print(f"{field_name}: {field_data}")


print("\nBACK IMAGE OCR RESULTS:")

for item in results["back"]["ocr_results"]:
    print(f'{item["text"]} | Confidence: {item["confidence"]:.4f}')

print("\nBACK IMAGE EXTRACTED FIELDS:")

for field_name, field_data in results["back"]["fields"].items():
    print(f"{field_name}: {field_data}")

print("\nSUCCESS: Person record processing test passed!")

# Test an incomplete person record.
incomplete_record_id = create_record()

# Upload only the front image.
update_image_path(
    incomplete_record_id,
    "front",
    IMAGE_PATH
)

print(f"\nTesting incomplete record: {incomplete_record_id}")

incomplete_results = process_record(incomplete_record_id)

# Verify the incomplete record status.
incomplete_saved_record = get_record(incomplete_record_id)

assert incomplete_saved_record["status"] == "incomplete"

assert incomplete_results["record_id"] == incomplete_record_id

print("SUCCESS: Incomplete record status preserved!")

# Verify that incomplete record fields were also saved.
incomplete_saved_fields = get_extracted_fields(incomplete_record_id)

assert len(incomplete_saved_fields) == 6
assert incomplete_saved_fields["last_name"]["value"] == "SANTOS"
assert incomplete_saved_fields["pcn"]["value"] is None

print("SUCCESS: Incomplete record fields were saved correctly!")

print("\nINCOMPLETE RECORD FIELD DIAGNOSTICS:")

for field_name, field_data in incomplete_results["fields"].items():
    if field_data["value"] is None:
        print(f"{field_name}: {field_data}")

# Verify that missing fields are flagged for review.
for field_name in ("pcn", "address"):
    field_data = incomplete_results["fields"][field_name]

    assert field_data["value"] is None
    assert field_data["validation_status"] == "not_applicable"
    assert field_data["review_status"] == "needs_review"
    assert field_data["review_message"] == "Field is missing."

print("SUCCESS: Missing fields correctly flagged for review!")

# Verify that the front was processed.
assert incomplete_results["front"] is not None
assert len(incomplete_results["front"]["ocr_results"]) > 0
assert incomplete_results["front"]["fields"]["last_name"]["value"] == "SANTOS"

assert incomplete_results["back"] is None

# Verify that only front-side fields are included.
assert len(incomplete_results["fields"]) == 6
assert incomplete_results["fields"]["last_name"]["value"] == "SANTOS"

print("SUCCESS: Incomplete record handled correctly!")

# Test processing with the synthetic National ID images.
synthetic_record_id = create_record()

update_image_path(
    synthetic_record_id,
    "front",
    FRONT_IMAGE_PATH
)

update_image_path(
    synthetic_record_id,
    "back",
    BACK_IMAGE_PATH
)

print(f"\nTesting synthetic National ID record: {synthetic_record_id}")

synthetic_results = process_record(synthetic_record_id)

# Verify that both images were processed.
assert synthetic_results["front"] is not None
assert synthetic_results["back"] is not None

# Verify all extracted fields from the synthetic National ID.
expected_fields = {
    "pcn": "1234-5678-1234-5678",
    "last_name": "DELA CRUZ",
    "given_name": "JUAN CARLOS",
    "middle_name": "SANTOS",
    "date_of_birth": "AUGUST 01, 2000",
    "address": "1122 PADRE ZAMORA ST., BRGY. NARRA, CITY OF MAKATI NCR, PHILIPPINES",
    "date_of_issue": "01 SEPTEMBER 2018",
    "sex": "MALE",
    "blood_type": "O",
    "marital_status": "SINGLE",
    "place_of_birth": "CITY OF MAKATI, NCR FOURTH DISTRICT",
}

# Verify extracted values.
for field_name, expected_value in expected_fields.items():
    actual_value = synthetic_results["fields"][field_name]["value"]

    assert actual_value == expected_value, (
        f"{field_name} mismatch: "
        f"expected {expected_value!r}, got {actual_value!r}"
    )

# Verify that all 11 fields were saved to SQLite.
synthetic_saved_fields = get_extracted_fields(synthetic_record_id)

assert len(synthetic_saved_fields) == 11

for field_name, expected_value in expected_fields.items():
    actual_value = synthetic_saved_fields[field_name]["value"]

    assert actual_value == expected_value, (
        f"SQLite {field_name} mismatch: "
        f"expected {expected_value!r}, got {actual_value!r}"
    )

print("SUCCESS: All 11 synthetic National ID fields extracted and saved!")

# Verify field validation results.
synthetic_fields = synthetic_results["fields"]

# PCN should be valid when extracted.
assert synthetic_fields["pcn"]["validation_status"] == "valid"

# Date fields should be valid and normalized.
assert synthetic_fields["date_of_birth"]["validation_status"] == "valid"
assert synthetic_fields["date_of_birth"]["normalized_value"] == "2000-08-01"

assert synthetic_fields["date_of_issue"]["validation_status"] == "valid"
assert synthetic_fields["date_of_issue"]["normalized_value"] == "2018-09-01"

# Sex and blood type should be valid.
assert synthetic_fields["sex"]["validation_status"] == "valid"
assert synthetic_fields["blood_type"]["validation_status"] == "valid"

# Other extracted fields should be valid.
for field_name in (
    "last_name",
    "given_name",
    "middle_name",
    "address",
    "marital_status",
    "place_of_birth",
):
    assert synthetic_fields[field_name]["validation_status"] == "valid"

print("SUCCESS: All 11 synthetic National ID fields passed validation!")

print("SUCCESS: Synthetic National ID blood type extracted and saved!")