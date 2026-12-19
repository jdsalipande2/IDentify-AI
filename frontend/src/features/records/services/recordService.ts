import { apiRequest } from '../../../lib/api'
import type {
  PersonRecord,
  ExtractedField,
  RecordReview,
  RecordProcessingResponse,
} from '../../../types/record'

interface FieldActionResponse {
  message: string
  field: ExtractedField
  record_review?: RecordReview
}

export async function createRecord(): Promise<PersonRecord> {
  return apiRequest<PersonRecord>('/records', {
    method: 'POST',
  })
}

export async function getRecords(): Promise<PersonRecord[]> {
  return apiRequest<PersonRecord[]>('/records')
}

export async function getRecord(
  recordId: string,
): Promise<PersonRecord> {
  return apiRequest<PersonRecord>(`/records/${recordId}`)
}

export async function uploadRecordImage(
  recordId: string,
  side: 'front' | 'back',
  file: File,
): Promise<PersonRecord> {
  const formData = new FormData()
  formData.append('file', file)

  return apiRequest<PersonRecord>(
    `/records/${recordId}/images/${side}`,
    {
      method: 'POST',
      body: formData,
    },
  )
}

export async function processRecord(
  recordId: string,
): Promise<RecordProcessingResponse> {
  return apiRequest<RecordProcessingResponse>(
    `/records/${recordId}/process`,
    {
      method: 'POST',
    },
  )
}

export async function getRecordFields(
  recordId: string,
): Promise<Record<string, ExtractedField>> {
  return apiRequest<Record<string, ExtractedField>>(
    `/records/${recordId}/fields`,
  )
}

export async function correctRecordField(
  recordId: string,
  fieldName: string,
  correctedValue: string,
): Promise<FieldActionResponse> {
  return apiRequest<FieldActionResponse>(
    `/records/${recordId}/fields/${fieldName}`,
    {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        corrected_value: correctedValue,
      }),
    },
  )
}

export async function verifyRecordField(
  recordId: string,
  fieldName: string,
): Promise<FieldActionResponse> {
  return apiRequest<FieldActionResponse>(
    `/records/${recordId}/fields/${fieldName}/verify`,
    {
      method: 'PATCH',
    },
  )
}

export async function verifyAllRecordFields(
  recordId: string,
  fields: Record<string, ExtractedField>,
): Promise<void> {
  const fieldsToVerify = Object.entries(fields)
    .filter(
      ([, field]) =>
        !field.is_verified &&
        !field.is_not_applicable,
    )
    .map(([fieldName]) => fieldName)

  for (const fieldName of fieldsToVerify) {
    await verifyRecordField(recordId, fieldName)
  }
}

export async function markRecordFieldNotApplicable(
  recordId: string,
  fieldName: string,
): Promise<FieldActionResponse> {
  return apiRequest<FieldActionResponse>(
    `/records/${recordId}/fields/${fieldName}/not-applicable`,
    {
      method: 'PATCH',
    },
  )
}

export async function exportVerifiedRecordsToExcel(): Promise<void> {
  const response = await fetch(
    `${import.meta.env.VITE_API_BASE_URL}/records/export`,
  )

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to export verified records.',
    )
  }

  const blob = await response.blob()
  const downloadUrl = window.URL.createObjectURL(blob)

  const link = document.createElement('a')
  link.href = downloadUrl
  link.download = 'IDentify-AI-Verified-Records.xlsx'

  document.body.appendChild(link)
  link.click()
  link.remove()

  window.URL.revokeObjectURL(downloadUrl)
}

export async function deleteRecord(recordId: string): Promise<void> {
  const response = await fetch(
    `${import.meta.env.VITE_API_BASE_URL}/records/${recordId}`,
    {
      method: 'DELETE',
    },
  )

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || 'Failed to delete record.',
    )
  }
}