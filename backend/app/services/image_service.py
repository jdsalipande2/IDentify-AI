import shutil

from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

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

    except Image.DecompressionBombError:
        raise ValueError("Image dimensions are too large.")

    except OSError:
        raise ValueError("The image file is corrupted or unreadable.")


def normalize_image(image_bytes: bytes) -> bytes:
    """Correct image orientation using EXIF metadata."""

    with Image.open(BytesIO(image_bytes)) as image:
        image_format = image.format

        # Apply the orientation stored in the EXIF metadata.
        corrected_image = ImageOps.exif_transpose(image)

        # Save the corrected image into memory.
        output = BytesIO()
        corrected_image.save(output, format=image_format)

        return output.getvalue()


import uuid
from pathlib import Path

from app.database import BASE_DIR


import os

UPLOAD_DIR = Path(
    os.getenv("IDENTIFY_AI_UPLOAD_DIR", BASE_DIR / "uploads")
)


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

    normalized_bytes = normalize_image(image_bytes)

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

    # Generate a unique filename to prevent overwriting existing images.
    unique_filename = f"{side}_{uuid.uuid4().hex}{extension}"
    image_path = person_folder / unique_filename

    # Write the validated image bytes.
    image_path.write_bytes(normalized_bytes)

    # Return the path relative to the project root.
    return str(image_path.relative_to(BASE_DIR))


def upload_record_image(
    record_id: str,
    side: str,
    image_bytes: bytes
) -> dict:
    """Save an image and safely update its person's database record."""

    # Confirm that the person record exists.
    record = get_record(record_id)

    if record is None:
        raise ValueError("Person record not found.")

    # Remember the existing image path before uploading a replacement.
    old_image_path = record[f"{side}_image_path"]

    # Save the new image using a unique filename.
    new_image_path = save_image(record_id, side, image_bytes)

    try:
        # Update the database to point to the new image.
        update_image_path(record_id, side, new_image_path)

    except Exception:
        # If the database update fails, remove only the new image.
        new_file = BASE_DIR / new_image_path

        if new_file.exists():
            new_file.unlink()

        raise

    # Delete the previous image only after the database update succeeds.
    if old_image_path:
        old_file = BASE_DIR / old_image_path

        if old_file.exists():
            old_file.unlink()

    # Return the updated record.
    return get_record(record_id)

def delete_record_images(record_id: str):
    """Delete the uploaded image folder for a person record."""

    # Validate the record ID before constructing the folder path.
    try:
        uuid.UUID(record_id)
    except ValueError:
        raise ValueError("Invalid person record ID.")

    person_folder = UPLOAD_DIR / record_id

    if person_folder.exists():
        if not person_folder.is_dir():
            raise ValueError("Record image path is not a directory.")

        shutil.rmtree(person_folder)
