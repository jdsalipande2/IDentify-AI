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



# ==========================================
# 5. HORIZONTAL LABEL-VALUE MATCHING
# ==========================================

horizontal_result = extract_fields(
    [
        {
            "text": "Last Name",
            "confidence": 0.98,
            "box": [50, 100, 200, 130],
        },
        {
            "text": "SYNTHETIC_LAST",
            "confidence": 0.97,
            "box": [220, 101, 400, 130],
        },
    ],
    "front",
)

assert horizontal_result["last_name"]["value"] == "SYNTHETIC_LAST"

print("SUCCESS: Horizontal label-value matching passed!")


# ==========================================
# 6. VERTICAL LABEL-VALUE MATCHING
# ==========================================

vertical_result = extract_fields(
    [
        {
            "text": "First Name",
            "confidence": 0.98,
            "box": [50, 100, 200, 130],
        },
        {
            "text": "SYNTHETIC_FIRST",
            "confidence": 0.97,
            "box": [55, 135, 220, 165],
        },
    ],
    "front",
)

assert vertical_result["given_name"]["value"] == "SYNTHETIC_FIRST"

print("SUCCESS: Vertical label-value matching passed!")


# ==========================================
# 7. FIELD LABEL REJECTION
# ==========================================

label_rejection_result = extract_fields(
    [
        {
            "text": "Last Name",
            "confidence": 0.98,
            "box": [50, 100, 200, 130],
        },
        {
            "text": "First Name",
            "confidence": 0.97,
            "box": [220, 101, 400, 130],
        },
    ],
    "front",
)

assert label_rejection_result["last_name"]["value"] is None

print("SUCCESS: Field label rejection passed!")


# ==========================================
# 8. MISSING COORDINATES
# ==========================================

missing_coordinates_result = extract_fields(
    [
        {
            "text": "Last Name",
            "confidence": 0.98,
        },
    ],
    "front",
)

assert missing_coordinates_result["last_name"]["value"] is None

print("SUCCESS: Missing coordinates test passed!")


# 9. AMBIGUOUS VALUE REJECTION
ambiguous_result = extract_fields(
    [
        {"text": "Last Name", "confidence": 0.98, "box": [50, 100, 200, 130]},
        {"text": "SYNTHETIC_A", "confidence": 0.97, "box": [210, 101, 300, 130]},
        {"text": "SYNTHETIC_B", "confidence": 0.96, "box": [211, 101, 301, 130]},
    ],
    "front",
)

assert ambiguous_result["last_name"]["value"] is None
print("SUCCESS: Ambiguous value rejection passed!")


# 10. CLEARLY CLOSER VALUE SELECTION
closer_value_result = extract_fields(
    [
        {"text": "Last Name", "confidence": 0.98, "box": [50, 100, 200, 130]},
        {"text": "SYNTHETIC_WRONG", "confidence": 0.97, "box": [250, 101, 400, 130]},
        {"text": "SYNTHETIC_CORRECT", "confidence": 0.96, "box": [210, 101, 240, 130]},
    ],
    "front",
)

assert closer_value_result["last_name"]["value"] == "SYNTHETIC_CORRECT"
print("SUCCESS: Clearly closer value selection passed!")


# 11. PREVENT DUPLICATE VALUE ASSIGNMENT
duplicate_assignment_result = extract_fields(
    [
        {"text": "Last Name", "confidence": 0.98, "box": [50, 100, 150, 130]},
        {"text": "First Name", "confidence": 0.98, "box": [160, 100, 260, 130]},
        {"text": "SYNTHETIC_VALUE", "confidence": 0.97, "box": [270, 101, 350, 130]},
    ],
    "front",
)

assigned_values = [
    field["value"]
    for field in duplicate_assignment_result.values()
    if field["value"] is not None
]

assert assigned_values.count("SYNTHETIC_VALUE") == 1
print("SUCCESS: Duplicate value assignment prevention passed!")


# 12. IDENTICAL OCR ENTRIES
identical_entries_result = extract_fields(
    [
        {"text": "Last Name", "confidence": 0.98, "box": [50, 100, 150, 130]},
        {"text": "SYNTHETIC_VALUE", "confidence": 0.97, "box": [170, 101, 250, 130]},
        {"text": "SYNTHETIC_VALUE", "confidence": 0.97, "box": [170, 101, 250, 130]},
    ],
    "front",
)

assert identical_entries_result["last_name"]["value"] is None
print("SUCCESS: Identical OCR entries ambiguity test passed!")


# 13. PREVENT MATCHING A VALUE ACROSS ANOTHER FIELD LABEL
competing_labels_result = extract_fields(
    [
        {"text": "Last Name", "confidence": 0.98, "box": [50, 100, 150, 130]},
        {"text": "First Name", "confidence": 0.98, "box": [160, 100, 260, 130]},
        {"text": "SYNTHETIC_FIRST", "confidence": 0.97, "box": [270, 101, 400, 130]},
    ],
    "front",
)

assert competing_labels_result["last_name"]["value"] is None
assert competing_labels_result["given_name"]["value"] == "SYNTHETIC_FIRST"

print("SUCCESS: Competing field labels test passed!")


# 14. PREVENT MATCHING A VALUE ACROSS ANOTHER VERTICAL FIELD LABEL
vertical_competing_labels_result = extract_fields(
    [
        {"text": "Last Name", "confidence": 0.98, "box": [50, 100, 200, 130]},
        {"text": "First Name", "confidence": 0.98, "box": [50, 140, 200, 170]},
        {"text": "SYNTHETIC_FIRST", "confidence": 0.97, "box": [55, 175, 220, 205]},
    ],
    "front",
)

assert vertical_competing_labels_result["last_name"]["value"] is None
assert vertical_competing_labels_result["given_name"]["value"] == "SYNTHETIC_FIRST"

print("SUCCESS: Vertical competing field labels test passed!")


print("\nALL FIELD EXTRACTION TESTS PASSED!")