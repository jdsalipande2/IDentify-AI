from app.services.confidence_service import evaluate_confidence
import re


def normalize_label(label: str) -> str:
    """Normalize labels for more flexible matching."""

    normalized = label.strip().lower()

    # Remove punctuation and normalize whitespace.
    normalized = re.sub(r"[^a-z0-9\s]", " ", normalized)
    normalized = re.sub(r"\s+", " ", normalized)

    return normalized.strip()




def find_nearby_value(
    label_item: dict,
    ocr_results: list[dict],
    used_indices: set[int],
) -> tuple[int, dict] | None:
    """Find a likely value to the right of or below a label."""

    label_box = label_item.get("box")

    if not label_box:
        return None

    label_x1, label_y1, label_x2, label_y2 = label_box

    label_center_x = (label_x1 + label_x2) / 2
    label_center_y = (label_y1 + label_y2) / 2

    candidates = []

    for index, item in enumerate(ocr_results):
        if index in used_indices or item is label_item:
            continue

        # Never use another recognized field label as a value.
        if is_field_label(item["text"]):
            continue

        box = item.get("box")

        if not box:
            continue

        value_x1, value_y1, value_x2, value_y2 = box

        value_center_x = (value_x1 + value_x2) / 2
        value_center_y = (value_y1 + value_y2) / 2

        # Option 1: Value is to the right on approximately the same line.
        if value_x1 >= label_x2:
            vertical_distance = abs(value_center_y - label_center_y)

            if vertical_distance <= (label_y2 - label_y1):

                # Check whether another field label is between
                # the current label and the candidate value.
                has_intervening_label = False

                for other_item in ocr_results:
                    if other_item is label_item:
                        continue

                    if not is_field_label(other_item["text"]):
                        continue

                    other_box = other_item.get("box")

                    if not other_box:
                        continue

                    other_x1, other_y1, other_x2, other_y2 = other_box

                    other_center_y = (other_y1 + other_y2) / 2

                    overlaps_horizontal_path = (
                        other_x1 < value_x1
                        and other_x2 > label_x2
                    )

                    overlaps_same_line = (
                        abs(other_center_y - label_center_y)
                        <= (label_y2 - label_y1)
                    )

                    if overlaps_horizontal_path and overlaps_same_line:
                        has_intervening_label = True
                        break

                if not has_intervening_label:
                    horizontal_distance = value_x1 - label_x2

                    candidates.append((
                        0,
                        vertical_distance + horizontal_distance,
                        index,
                        item,
                    ))

        # Option 2: Value is directly below the label.
        elif value_y1 >= label_y2:
            horizontal_distance = max(
                0,
                label_x1 - value_x2,
                value_x1 - label_x2,
            )
            vertical_distance = value_y1 - label_y2

            max_horizontal_distance = max(
                label_x2 - label_x1,
                100,
            )

            if horizontal_distance <= max_horizontal_distance:

                # Check whether another field label is between
                # the current label and the candidate value.
                has_intervening_label = False

                for other_item in ocr_results:
                    if other_item is label_item:
                        continue

                    if not is_field_label(other_item["text"]):
                        continue

                    other_box = other_item.get("box")

                    if not other_box:
                        continue

                    other_x1, other_y1, other_x2, other_y2 = other_box

                    other_center_x = (other_x1 + other_x2) / 2

                    overlaps_vertical_path = (
                        other_y1 < value_y1
                        and other_y2 > label_y2
                    )

                    overlaps_same_column = (
                        abs(other_center_x - label_center_x)
                        <= max_horizontal_distance
                    )

                    if overlaps_vertical_path and overlaps_same_column:
                        has_intervening_label = True
                        break

                if not has_intervening_label:
                    candidates.append((
                        1,
                        horizontal_distance + vertical_distance,
                        index,
                        item,
                    ))
    if not candidates:
        return None

    candidates.sort(key=lambda candidate: (
        candidate[0],
        candidate[1],
    ))

    # Reject ambiguous candidates with nearly identical distances.
    if len(candidates) > 1:
        best_candidate = candidates[0]
        second_candidate = candidates[1]

        if (
            best_candidate[0] == second_candidate[0]
            and abs(best_candidate[1] - second_candidate[1]) < 10
        ):
            return None

    return candidates[0][2], candidates[0][3]


def find_following_address_lines(
    address_item: dict,
    ocr_results: list[dict],
    used_indices: set[int],
) -> list[tuple[int, dict]]:
    """Find additional OCR lines belonging to a multiline address."""

    address_box = address_item.get("box")

    if not address_box:
        return []

    _, _, _, address_y2 = address_box

    address_x1, _, address_x2, _ = address_box
    address_width = address_x2 - address_x1

    following_lines = []

    for index, item in enumerate(ocr_results):
        if index in used_indices or item is address_item:
            continue

        if is_field_label(item["text"]):
            continue

        box = item.get("box")

        if not box:
            continue

        value_x1, value_y1, value_x2, value_y2 = box

        vertical_gap = value_y1 - address_y2

        if vertical_gap < 0 or vertical_gap > 40:
            continue

        horizontal_overlap = (
            value_x1 < address_x2
            and value_x2 > address_x1
        )

        if not horizontal_overlap:
            continue

        following_lines.append((index, item))

    following_lines.sort(
        key=lambda candidate: candidate[1]["box"][1]
    )

    return following_lines


# Fields expected on the front of the Philippine National ID.
FRONT_FIELD_LABELS = {
    "pcn": [
        "pcn",
        "philSys card number",
    ],
    "last_name": [
        "last name",
        "surname",
        "apelyido",
        "apelyido last name",
    ],
    "given_name": [
        "first name",
        "given name",
        "given names",
        "mga pangalan",
        "mga pangalan given names",
    ],
    "middle_name": [
        "middle name",
        "gitnang apelyido",
        "gitnang apelyido middle name",
    ],
    "date_of_birth": [
        "date of birth",
        "birth date",
        "dob",
        "petsa ng kapanganakan",
        "petsa ng kapanganakan date of birth",
    ],
    "address": [
        "address",
        "residential address",
        "tirahan",
        "tirahan address",
    ],
}


# Fields expected on the back of the Philippine National ID.
BACK_FIELD_LABELS = {
    "date_of_issue": [
        "date of issue",
        "issued date",
        "araw ng pagkakaloob",
        "araw ng pagkakaloob date of issue",
    ],
    "sex": [
        "sex",
        "gender",
        "kasarian",
        "kasarian sex",
    ],
    "blood_type": [
        "blood type",
        "blood group",
        "uri ng dugo",
        "uri ng dugo blood type",
    ],
    "marital_status": [
        "marital status",
        "civil status",
        "kalagayang sibil",
        "kalagayang sibil marital status",
    ],
    "place_of_birth": [
        "place of birth",
        "birthplace",
        "lugar ng kapanganakan",
        "lugar ng kapanganakan place of birth",
    ],
}



def is_field_label(text: str) -> bool:
    """Check whether an OCR region contains a known field label."""

    normalized_text = normalize_label(text)

    all_field_labels = {
        alias
        for aliases in (
            *FRONT_FIELD_LABELS.values(),
            *BACK_FIELD_LABELS.values(),
        )
        for alias in aliases
    }

    normalized_aliases = {
        normalize_label(alias)
        for alias in all_field_labels
    }

    return normalized_text in normalized_aliases



def extract_fields(ocr_results: list[dict], side: str) -> dict:
    """Extract structured fields using labels and spatial relationships."""

    if side == "front":
        field_labels = FRONT_FIELD_LABELS
    elif side == "back":
        field_labels = BACK_FIELD_LABELS
    else:
        raise ValueError("Side must be either 'front' or 'back'.")

    extracted_fields = {}

    for field_name in field_labels:
        extracted_fields[field_name] = {
            "value": None,
            "confidence": None,
            "status": "missing",
            **evaluate_confidence(None)
        }

    # Detect the unlabeled PCN using its expected number format.
    if side == "front":
        for index, item in enumerate(ocr_results):
            match = re.search(
                r"\b\d{4}-\d{4}-\d{4}-\d{4}\b",
                item["text"]
            )

            if match:
                value = match.group()
                confidence = item["confidence"]

                extracted_fields["pcn"] = {
                    "value": value,
                    "confidence": confidence,
                    "status": "extracted",
                    **evaluate_confidence(confidence)
                }

                break

    used_indices = set()

    for index, item in enumerate(ocr_results):
        recognized_text = item["text"]
        confidence = item["confidence"]

        matched_field = None

        # Identify the field label.
        for field_name, aliases in field_labels.items():
            normalized_aliases = [
                normalize_label(alias) for alias in aliases
            ]

            if ":" in recognized_text:
                label = recognized_text.split(":", 1)[0]
            else:
                label = recognized_text

            if normalize_label(label) in normalized_aliases:
                matched_field = field_name
                break

        if matched_field is None:
            continue

        # First, try extracting the value from the same OCR region.
        if ":" in recognized_text:
            value = recognized_text.split(":", 1)[1].strip()
            value_confidence = confidence

        else:
            # Otherwise, search for a separate region to the right.
            candidate_result = find_nearby_value(
                item,
                ocr_results,
                used_indices | {index}
            )

            if candidate_result is None:
                continue

            candidate_index, candidate = candidate_result

            value = candidate["text"].strip()
            value_confidence = candidate["confidence"]

            # Collect additional lines when extracting the address.
            if matched_field in {"address", "place_of_birth"}:
                additional_lines = find_following_address_lines(
                    candidate,
                    ocr_results,
                    used_indices | {index, candidate_index},
                )

                address_confidences = [value_confidence]

                for line_index, line_item in additional_lines:
                    value += " " + line_item["text"].strip()
                    address_confidences.append(line_item["confidence"])
                    used_indices.add(line_index)

                value_confidence = min(address_confidences)

        if not value:
            continue

        confidence_result = evaluate_confidence(value_confidence)

        extracted_fields[matched_field] = {
            "value": value,
            "confidence": value_confidence,
            "status": "extracted",
            **confidence_result
        }

        used_indices.add(index)

        if ":" not in recognized_text:
            used_indices.add(candidate_index)

    return extracted_fields
