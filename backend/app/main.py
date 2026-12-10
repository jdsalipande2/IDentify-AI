from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from app.database import initialize_database
from app.services.record_service import (
    create_record,
    get_record,
    get_all_records
)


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