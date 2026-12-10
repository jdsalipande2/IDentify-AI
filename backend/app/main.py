from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, UploadFile, File

from app.database import initialize_database
from app.services.record_service import (
    create_record,
    get_record,
    get_all_records
)
from app.services.image_service import (
    upload_record_image,
    MAX_FILE_SIZE
)
from app.services.processing_service import process_record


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


@app.get("/records/{record_id}")
def retrieve_person(record_id: str):
    record = get_record(record_id)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Person record not found."
        )

    return record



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
