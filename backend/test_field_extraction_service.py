from app.services.field_extraction_service import extract_fields


# Simulated OCR output based on our synthetic document.
sample_ocr_results = [
    {"text": "SAMPLE DOCUMENT - NOT A REAL ID", "confidence": 0.9866},
    {"text": "Last Name: SANTOS", "confidence": 0.9726},
    {"text": "First Name: JUAN", "confidence": 0.9761},
    {"text": "Middle Name: DELA CRUZ", "confidence": 0.9999},
    {"text": "Date of Birth: 15 JANUARY 2000", "confidence": 0.9939},
    {"text": "Sex: MALE", "confidence": 0.9944},
    {"text": "Blood Type: O+", "confidence": 0.9916},
]


# ==========================================
# 1. FRONT-SIDE EXTRACTION
# ==========================================

results = extract_fields(sample_ocr_results, "front")

assert results["last_name"]["value"] == "SANTOS"
assert results["given_name"]["value"] == "JUAN"
assert results["middle_name"]["value"] == "DELA CRUZ"
assert results["date_of_birth"]["value"] == "15 JANUARY 2000"

# Verify missing front-side fields.
assert results["pcn"]["value"] is None
assert results["address"]["value"] is None

print("SUCCESS: Front-side extraction tests passed!")


# ==========================================
# 2. BACK-SIDE EXTRACTION
# ==========================================

back_results = extract_fields(sample_ocr_results, "back")

assert back_results["sex"]["value"] == "MALE"
assert back_results["blood_type"]["value"] == "O+"

# Verify missing back-side fields.
assert back_results["date_of_issue"]["value"] is None
assert back_results["marital_status"]["value"] is None
assert back_results["place_of_birth"]["value"] is None

print("SUCCESS: Back-side extraction tests passed!")


# ==========================================
# 3. MEDIUM-CONFIDENCE EXTRACTION
# ==========================================

medium_result = extract_fields(
    [
        {"text": "Last Name: SANTOS", "confidence": 0.80}
    ],
    "front"
)

assert medium_result["last_name"]["confidence_level"] == "medium"
assert medium_result["last_name"]["review_recommended"] is True

print("SUCCESS: Medium-confidence test passed!")


# ==========================================
# 4. LOW-CONFIDENCE EXTRACTION
# ==========================================

low_result = extract_fields(
    [
        {"text": "Last Name: SANTOS", "confidence": 0.50}
    ],
    "front"
)

assert low_result["last_name"]["confidence_level"] == "low"
assert low_result["last_name"]["review_recommended"] is True

print("SUCCESS: Low-confidence test passed!")


print("\nALL FIELD EXTRACTION TESTS PASSED!")