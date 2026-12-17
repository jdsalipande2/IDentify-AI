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


# 15. BILINGUAL FRONT-SIDE LABEL RECOGNITION
bilingual_front_result = extract_fields(
    [
        {"text": "Apelyido/Last Name: SYNTHETIC_SURNAME", "confidence": 0.98},
        {"text": "Mga Pangalan/Given Names: SYNTHETIC_GIVEN", "confidence": 0.98},
        {"text": "Gitnang Apelyido/Middle Name: SYNTHETIC_MIDDLE", "confidence": 0.98},
        {"text": "Petsa ng Kapanganakan/Date of Birth: 15 JANUARY 2000", "confidence": 0.98},
        {"text": "Tirahan/Address: SYNTHETIC_ADDRESS", "confidence": 0.98},
    ],
    "front",
)

assert bilingual_front_result["last_name"]["value"] == "SYNTHETIC_SURNAME"
assert bilingual_front_result["given_name"]["value"] == "SYNTHETIC_GIVEN"
assert bilingual_front_result["middle_name"]["value"] == "SYNTHETIC_MIDDLE"
assert bilingual_front_result["date_of_birth"]["value"] == "15 JANUARY 2000"
assert bilingual_front_result["address"]["value"] == "SYNTHETIC_ADDRESS"

print("SUCCESS: Bilingual front-side label recognition passed!")


# 16. BILINGUAL BACK-SIDE LABEL RECOGNITION
bilingual_back_result = extract_fields(
    [
        {"text": "Araw ng pagkakaloob/Date of issue: 01 JANUARY 2020", "confidence": 0.98},
        {"text": "Kasarian/Sex: MALE", "confidence": 0.98},
        {"text": "Uri ng Dugo/Blood Type: O+", "confidence": 0.98},
        {"text": "Kalagayang Sibil/Marital Status: SINGLE", "confidence": 0.98},
        {"text": "Lugar ng Kapanganakan/Place of Birth: MANILA", "confidence": 0.98},
    ],
    "back",
)

assert bilingual_back_result["date_of_issue"]["value"] == "01 JANUARY 2020"
assert bilingual_back_result["sex"]["value"] == "MALE"
assert bilingual_back_result["blood_type"]["value"] == "O+"
assert bilingual_back_result["marital_status"]["value"] == "SINGLE"
assert bilingual_back_result["place_of_birth"]["value"] == "MANILA"

print("SUCCESS: Bilingual back-side label recognition passed!")


# 17. BILINGUAL LABEL WITH VALUE BELOW
bilingual_vertical_result = extract_fields(
    [
        {
            "text": "Apelyido/Last Name",
            "confidence": 0.98,
            "box": [50, 100, 300, 130],
        },
        {
            "text": "SYNTHETIC_SURNAME",
            "confidence": 0.97,
            "box": [50, 135, 300, 165],
        },
    ],
    "front",
)

assert (
    bilingual_vertical_result["last_name"]["value"]
    == "SYNTHETIC_SURNAME"
)

print("SUCCESS: Bilingual vertical label-value matching passed!")


# 18. SYNTHETIC FRONT-SIDE NATIONAL ID LAYOUT
realistic_front_result = extract_fields(
    [
        {"text": "Apelyido/Last Name", "confidence": 0.98, "box": [50, 100, 300, 130]},
        {"text": "SYNTHETIC_SURNAME", "confidence": 0.97, "box": [50, 135, 300, 165]},

        {"text": "Mga Pangalan/Given Names", "confidence": 0.98, "box": [350, 100, 650, 130]},
        {"text": "SYNTHETIC_GIVEN", "confidence": 0.97, "box": [350, 135, 650, 165]},

        {"text": "Gitnang Apelyido/Middle Name", "confidence": 0.98, "box": [50, 190, 350, 220]},
        {"text": "SYNTHETIC_MIDDLE", "confidence": 0.97, "box": [50, 225, 350, 255]},

        {"text": "Petsa ng Kapanganakan/Date of Birth", "confidence": 0.98, "box": [400, 190, 750, 220]},
        {"text": "15 JANUARY 2000", "confidence": 0.97, "box": [400, 225, 750, 255]},

        {"text": "Tirahan/Address", "confidence": 0.98, "box": [50, 280, 300, 310]},
        {"text": "SYNTHETIC ADDRESS, MANILA, METRO MANILA", "confidence": 0.97, "box": [50, 315, 750, 345]},
    ],
    "front",
)

assert realistic_front_result["last_name"]["value"] == "SYNTHETIC_SURNAME"
assert realistic_front_result["given_name"]["value"] == "SYNTHETIC_GIVEN"
assert realistic_front_result["middle_name"]["value"] == "SYNTHETIC_MIDDLE"
assert realistic_front_result["date_of_birth"]["value"] == "15 JANUARY 2000"
assert realistic_front_result["address"]["value"] == "SYNTHETIC ADDRESS, MANILA, METRO MANILA"

print("SUCCESS: Synthetic front-side National ID layout passed!")


# 19. SYNTHETIC BACK-SIDE NATIONAL ID LAYOUT
realistic_back_result = extract_fields(
    [
        {"text": "Araw ng pagkakaloob/Date of Issue", "confidence": 0.98, "box": [50, 100, 350, 130]},
        {"text": "15 DECEMBER 2025", "confidence": 0.97, "box": [50, 135, 350, 165]},

        {"text": "Kasarian/Sex", "confidence": 0.98, "box": [400, 100, 600, 130]},
        {"text": "MALE", "confidence": 0.97, "box": [400, 135, 600, 165]},

        {"text": "Uri ng Dugo/Blood Type", "confidence": 0.98, "box": [50, 190, 350, 220]},
        {"text": "O+", "confidence": 0.97, "box": [50, 225, 350, 255]},

        {"text": "Kalagayang Sibil/Marital Status", "confidence": 0.98, "box": [400, 190, 750, 220]},
        {"text": "SINGLE", "confidence": 0.97, "box": [400, 225, 750, 255]},

        {"text": "Lugar ng Kapanganakan/Place of Birth", "confidence": 0.98, "box": [50, 280, 450, 310]},
        {"text": "SYNTHETIC CITY, PHILIPPINES", "confidence": 0.97, "box": [50, 315, 450, 345]},
    ],
    "back",
)

assert realistic_back_result["date_of_issue"]["value"] == "15 DECEMBER 2025"
assert realistic_back_result["sex"]["value"] == "MALE"
assert realistic_back_result["blood_type"]["value"] == "O+"
assert realistic_back_result["marital_status"]["value"] == "SINGLE"
assert realistic_back_result["place_of_birth"]["value"] == "SYNTHETIC CITY, PHILIPPINES"

print("SUCCESS: Synthetic back-side National ID layout passed!")


print("\nALL FIELD EXTRACTION TESTS PASSED!")