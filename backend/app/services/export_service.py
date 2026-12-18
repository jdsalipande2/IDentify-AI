from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from app.services.field_storage_service import get_extracted_fields


FIELD_LABELS = {
    "pcn": "PhilSys Card Number",
    "last_name": "Last Name",
    "given_name": "Given Name",
    "middle_name": "Middle Name",
    "date_of_birth": "Date of Birth",
    "address": "Address",
    "date_of_issue": "Date of Issue",
    "sex": "Sex",
    "blood_type": "Blood Type",
    "marital_status": "Marital Status",
    "place_of_birth": "Place of Birth",
}


def export_verified_records_to_excel(records: list[dict]) -> BytesIO:
    """Export all verified person records into one Excel workbook."""

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Verified Records"

    headers = list(FIELD_LABELS.values())
    worksheet.append(headers)

    for cell in worksheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(
            start_color="2563EB",
            end_color="2563EB",
            fill_type="solid",
        )
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
        )

    for record in records:
        fields = get_extracted_fields(record["id"])
        row = []

        for field_name in FIELD_LABELS:
            field = fields.get(field_name, {})

            if field.get("is_not_applicable"):
                value = "Not Applicable"
            else:
                value = (
                    field.get("corrected_value")
                    or field.get("value")
                    or ""
                )

            row.append(value)

        worksheet.append(row)

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions
    worksheet.row_dimensions[1].height = 30

    for column_index, label in enumerate(headers, start=1):
        column_letter = get_column_letter(column_index)
        worksheet.column_dimensions[column_letter].width = max(
            len(label) + 4,
            20,
        )

    for row in worksheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True,
            )

    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    return output