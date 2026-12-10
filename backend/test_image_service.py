from io import BytesIO
from PIL import Image

from app.database import initialize_database
from app.services.record_service import create_record
from app.services.image_service import upload_record_image


# Initialize the database.
initialize_database()

# Generate a synthetic JPEG image in memory.
image_buffer = BytesIO()

Image.new("RGB", (1200, 800), color="white").save(
    image_buffer,
    format="JPEG"
)

image_bytes = image_buffer.getvalue()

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

# Upload the back image.
back_record = upload_record_image(
    record_id,
    "back",
    image_bytes
)

print("\nAfter back image upload:")
print(back_record)