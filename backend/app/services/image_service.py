from io import BytesIO

from PIL import Image, UnidentifiedImageError

from app.services.record_service import (
    get_record,
    update_image_path
)


MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
MAX_IMAGE_PIXELS = 25_000_000

ALLOWED_FORMATS = {
    "JPEG",
    "PNG",
    "WEBP"
}


def validate_image(image_bytes: bytes) -> dict:
    """Validate an image using its actual file contents."""

    if not image_bytes:
        raise ValueError("The uploaded file is empty.")

    if len(image_bytes) > MAX_FILE_SIZE:
        raise ValueError("Image must not exceed 10 MB.")

    try:
        with Image.open(BytesIO(image_bytes)) as image:

            # Check the actual image format, not its filename.
            if image.format not in ALLOWED_FORMATS:
                raise ValueError(
                    "Unsupported image format. Use JPEG, PNG, or WEBP."
                )

            width, height = image.size

            if width <= 0 or height <= 0:
                raise ValueError("Invalid image dimensions.")

            if width * height > MAX_IMAGE_PIXELS:
                raise ValueError("Image dimensions are too large.")

            # Verify that the image data is not corrupted.
            image.verify()

            return {
                "format": image.format,
                "width": width,
                "height": height,
                "size": len(image_bytes)
            }

    except UnidentifiedImageError:
        raise ValueError("The uploaded file is not a valid image.")

    except OSError:
        raise ValueError("The image file is corrupted or unreadable.")


import uuid
from pathlib import Path

from app.database import BASE_DIR


UPLOAD_DIR = BASE_DIR / "uploads"


def save_image(record_id: str, side: str, image_bytes: bytes) -> str:
    """Validate and save an image for a specific person record."""

    if side not in {"front", "back"}:
        raise ValueError("Side must be either 'front' or 'back'.")

    # Validate the internal record ID.
    try:
        uuid.UUID(record_id)
    except ValueError:
        raise ValueError("Invalid person record ID.")

    # Validate image contents.
    image_info = validate_image(image_bytes)

    # Map verified image formats to safe file extensions.
    extensions = {
        "JPEG": ".jpg",
        "PNG": ".png",
        "WEBP": ".webp"
    }

    extension = extensions[image_info["format"]]

    # Create a dedicated folder for this person.
    person_folder = UPLOAD_DIR / record_id
    person_folder.mkdir(parents=True, exist_ok=True)

    # Save using a predictable side-based filename.
    image_path = person_folder / f"{side}{extension}"

    # Write the validated image bytes.
    image_path.write_bytes(image_bytes)

    # Return the path relative to the project root.
    return str(image_path.relative_to(BASE_DIR))


def upload_record_image(
    record_id: str,
    side: str,
    image_bytes: bytes
) -> dict:
    """Save an image and update its person's database record."""

    # Confirm that the person record exists.
    record = get_record(record_id)

    if record is None:
        raise ValueError("Person record not found.")

    # Validate and save the image.
    saved_path = save_image(record_id, side, image_bytes)

    try:
        # Update the corresponding database column.
        update_image_path(record_id, side, saved_path)

    except Exception:
        # Remove the newly saved file if the database update fails.
        saved_file = BASE_DIR / saved_path

        if saved_file.exists():
            saved_file.unlink()

        raise

    # Return the updated record.
    return get_record(record_id)
