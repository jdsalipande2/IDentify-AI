from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from app.database import initialize_database

from app.services.record_service import (
    create_record,
    get_record,
    get_all_records,
    delete_record,
)

from app.services.image_service import (
    upload_record_image,
    delete_record_images,
    MAX_FILE_SIZE,
)

from app.services.export_service import export_verified_records_to_excel
from app.services.field_storage_service import get_extracted_fields
from app.services.processing_service import process_record
from app.services.field_storage_service import update_corrected_value
from app.services.verification_service import verify_field
from app.services.field_applicability_service import mark_field_not_applicable

from app.schemas.field_schema import FieldCorrectionRequest

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize the database when the application starts.
    initialize_database()
    yield


app = FastAPI(
    title="IDentify AI",
    description="Local OCR-based Philippine National ID data-entry application.",
    version="0.1.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "IDentify AI API is running!"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.post("/records", status_code=201)
def create_person():
    record_id = create_record()
    return get_record(record_id)


@app.get("/records")
def list_people():
    return get_all_records()


@app.delete("/records/{record_id}")
def delete_person_record(record_id: str):
    """Delete a person record and its uploaded images."""

    record = get_record(record_id)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Person record not found."
        )

    try:
        delete_record_images(record_id)
        delete_record(record_id)

        return {
            "message": "Person record deleted successfully.",
            "record_id": record_id
        }

    except OSError as error:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete record images: {error}"
        )


@app.get("/records/export")
def export_verified_people():
    """Export all verified person records as an Excel file."""

    verified_records = [
        record
        for record in get_all_records()
        if record["status"] == "verified"
    ]

    excel_file = export_verified_records_to_excel(verified_records)

    return StreamingResponse(
        excel_file,
        media_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        headers={
            "Content-Disposition": (
                'attachment; filename="IDentify-AI-Verified-Records.xlsx"'
            )
        }
    )


@app.get("/records/{record_id}")
def retrieve_person(record_id: str):
    record = get_record(record_id)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Person record not found."
        )

    return record


@app.get("/records/{record_id}/fields")
def get_record_fields(record_id: str):
    """Retrieve all extracted fields for a person record."""

    record = get_record(record_id)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Record not found."
        )

    return get_extracted_fields(record_id)


@app.post("/records/{record_id}/process")
def process_person_record(record_id: str):
    """Run OCR on the available images of a person."""

    record = get_record(record_id)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Person record not found."
        )

    # Make sure at least one image is available.
    if not record["front_image_path"] and not record["back_image_path"]:
        raise HTTPException(
            status_code=400,
            detail="No images uploaded for this person."
        )

    try:
        return process_record(record_id)

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )



@app.post("/records/{record_id}/images/{side}")
async def upload_person_image(
    record_id: str,
    side: str,
    file: UploadFile = File(...)
):
    """Upload the front or back image of a person."""

    if side not in {"front", "back"}:
        raise HTTPException(
            status_code=400,
            detail="Side must be either 'front' or 'back'."
        )

    try:
        # Read at most 10 MB plus one byte to detect oversized files.
        image_bytes = await file.read(MAX_FILE_SIZE + 1)

        if len(image_bytes) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="Image must not exceed 10 MB."
            )

        return upload_record_image(
            record_id,
            side,
            image_bytes
        )

    except ValueError as error:
        status_code = (
            404 if str(error) == "Person record not found."
            else 400
        )

        raise HTTPException(
            status_code=status_code,
            detail=str(error)
        )

    finally:
        await file.close()



@app.patch("/records/{record_id}/fields/{field_name}")
def correct_person_field(
    record_id: str,
    field_name: str,
    request: FieldCorrectionRequest
):
    """Save and revalidate a manually corrected field."""

    record = get_record(record_id)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Person record not found."
        )

    try:
        update_corrected_value(
            record_id,
            field_name,
            request.corrected_value
        )

        from app.services.field_storage_service import get_extracted_fields

        updated_fields = get_extracted_fields(record_id)

        return {
            "message": "Field correction saved successfully.",
            "field": updated_fields[field_name]
        }

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )



@app.patch("/records/{record_id}/fields/{field_name}/verify")
def verify_person_field(record_id: str, field_name: str):
    """Verify a field and recalculate the overall record status."""

    record = get_record(record_id)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Person record not found."
        )

    try:
        verify_field(record_id, field_name)

        # Recalculate the overall record review status.
        from app.services.record_review_service import (
            evaluate_record_review
        )

        record_review = evaluate_record_review(record_id)

        updated_fields = get_extracted_fields(record_id)

        return {
            "message": "Field verified successfully.",
            "field": updated_fields[field_name],
            "record_review": record_review
        }

    except ValueError as error:
        message = str(error)

        if message == "Extracted field not found.":
            raise HTTPException(status_code=404, detail=message)

        raise HTTPException(status_code=400, detail=message)



@app.patch("/records/{record_id}/fields/{field_name}/not-applicable")
def mark_person_field_not_applicable(record_id: str, field_name: str):
    """Mark a field as not applicable and recalculate record status."""

    record = get_record(record_id)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Person record not found."
        )

    try:
        result = mark_field_not_applicable(record_id, field_name)

        updated_fields = get_extracted_fields(record_id)

        return {
            "message": "Field marked as not applicable successfully.",
            "field": updated_fields[field_name],
            "record_review": result["record_review"]
        }

    except ValueError as error:
        message = str(error)

        if message in {
            "Person record not found.",
            "Field not found."
        }:
            raise HTTPException(status_code=404, detail=message)

        raise HTTPException(status_code=400, detail=message)

