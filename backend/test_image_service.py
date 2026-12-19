from io import BytesIO
import pytest
from PIL import Image, ImageOps, UnidentifiedImageError

from app.database import initialize_database, BASE_DIR
from app.services.record_service import create_record, get_record
from app.services.image_service import (
    UPLOAD_DIR,
    upload_record_image,
    validate_image,
    normalize_image,
    MAX_FILE_SIZE,
    MAX_IMAGE_PIXELS
)

from unittest.mock import patch


# Initialize the database.
initialize_database()

# Generate a synthetic JPEG image in memory.
image_buffer = BytesIO()

Image.new("RGB", (1200, 800), color="white").save(
    image_buffer,
    format="JPEG"
)

image_bytes = image_buffer.getvalue()

# Test image validation using a valid synthetic JPEG.
validation_result = validate_image(image_bytes)

assert validation_result["format"] == "JPEG"
assert validation_result["width"] == 1200
assert validation_result["height"] == 800

print("SUCCESS: Valid JPEG image accepted!")

# Test that empty files are rejected.
with pytest.raises(ValueError, match="empty"):
    validate_image(b"")

print("SUCCESS: Empty image rejected!")

# Test that non-image files are rejected.
with pytest.raises(ValueError, match="not a valid image"):
    validate_image(b"This is not an image.")

print("SUCCESS: Invalid file rejected!")

# Test that files exceeding the size limit are rejected.
oversized_data = b"x" * (MAX_FILE_SIZE + 1)

with pytest.raises(ValueError, match="10 MB"):
    validate_image(oversized_data)

print("SUCCESS: Oversized image rejected!")

# Test that images exceeding the pixel limit are rejected.
large_image = BytesIO()

Image.new(
    "RGB",
    (MAX_IMAGE_PIXELS + 1, 1)
).save(large_image, format="PNG")

with pytest.raises(ValueError, match="dimensions are too large"):
    validate_image(large_image.getvalue())

print("SUCCESS: Oversized image dimensions rejected!")

# Test EXIF orientation correction.
exif_image = BytesIO()

test_image = Image.new("RGB", (1200, 800), color="white")

exif = Image.Exif()
exif[274] = 6  # Orientation: rotate 90 degrees clockwise.

test_image.save(
    exif_image,
    format="JPEG",
    exif=exif
)

corrected_bytes = normalize_image(exif_image.getvalue())

with Image.open(BytesIO(corrected_bytes)) as corrected_image:
    assert corrected_image.size == (800, 1200)

print("SUCCESS: EXIF orientation correction passed!")

# Create a person record.
record_id = create_record()

print(f"Created person: {record_id}")

# Upload the front image.
front_record = upload_record_image(
    record_id,
    "front",
    image_bytes
)

print("\nAfter front image upload:")
print(front_record)

# Remember the original front image.
old_front_path = BASE_DIR / front_record["front_image_path"]

assert old_front_path.exists()

# Upload a replacement front image.
replacement_record = upload_record_image(
    record_id,
    "front",
    image_bytes
)

new_front_path = BASE_DIR / replacement_record["front_image_path"]

print("\nAfter replacing the front image:")
print(replacement_record)

# Verify that a new file was created.
assert new_front_path.exists()

# Verify that the old file was deleted.
assert not old_front_path.exists()

# Verify that the database points to the new file.
assert replacement_record["front_image_path"] != front_record["front_image_path"]

print("\nSUCCESS: Image replacement test passed!")

# Test what happens when the database update fails.
current_front_path = replacement_record["front_image_path"]

# Record the files that currently exist.
person_folder = UPLOAD_DIR / record_id
files_before_failure = set(person_folder.iterdir())

with patch(
    "app.services.image_service.update_image_path",
    side_effect=Exception("Simulated database failure")
):
    try:
        upload_record_image(
            record_id,
            "front",
            image_bytes
        )

    except Exception as error:
        print(f"\nExpected error: {error}")

# Check that the database still points to the original image.
current_record = get_record(record_id)

assert current_record["front_image_path"] == current_front_path

# Check that the original image still exists.
original_file = BASE_DIR / current_front_path
assert original_file.exists()

print("SUCCESS: Original image preserved after database failure!")

# Verify that the failed upload left no extra files.
files_after_failure = set(person_folder.iterdir())

assert files_after_failure == files_before_failure

print("SUCCESS: Failed upload file was cleaned up!")

# Upload the back image.
back_record = upload_record_image(
    record_id,
    "back",
    image_bytes
)

print("\nAfter back image upload:")
print(back_record)