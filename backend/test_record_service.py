from app.services.record_service import (
    create_record,
    update_image_path,
    get_record,
    get_all_records
)

# Create a person.
record_id = create_record()
print(f"Created record: {record_id}")

# Attach both images.
update_image_path(record_id, "front", "uploads/test_front.png")
update_image_path(record_id, "back", "uploads/test_back.png")

# Retrieve one record.
print("\nIndividual record:")
print(get_record(record_id))

# Retrieve all records.
print("\nAll person records:")
for record in get_all_records():
    print(record)