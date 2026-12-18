export type RecordStatus =
  | 'incomplete'
  | 'ready'
  | 'processing'
  | 'needs_review'
  | 'verified'
  | 'failed'

export interface PersonRecord {
  id: string
  status: RecordStatus
  front_image_path: string | null
  back_image_path: string | null
  created_at: string
  updated_at: string
}

export interface ExtractedField {
  id: number
  record_id: string
  field_name: string
  value: string | null
  normalized_value: string | null
  corrected_value: string | null
  confidence: number | null
  confidence_level: 'high' | 'medium' | 'low' | 'unavailable'
  status: string
  validation_status: string
  validation_message: string | null
  review_status: string
  review_message: string | null
  is_verified: number
  is_not_applicable: number
}

export interface RecordReview {
  record_id: string
  status: RecordStatus
  total_fields: number
  verified_fields: number
  not_applicable_count: number
  not_applicable_fields: string[]
  completed_fields: number
  missing_images: string[]
  missing_fields: string[]
  invalid_fields: string[]
  unverified_fields: string[]
}

export interface RecordProcessingResponse {
  record_id: string
  front: {
    ocr_results: unknown
    fields: Record<string, ExtractedField>
  } | null
  back: {
    ocr_results: unknown
    fields: Record<string, ExtractedField>
  } | null
  fields: Record<string, ExtractedField>
  record_review: RecordReview
}