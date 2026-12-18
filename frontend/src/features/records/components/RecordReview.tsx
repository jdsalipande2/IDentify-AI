import { useState } from 'react'
import { useRecordFields } from '../hooks/useRecordFields'
import {
  correctRecordField,
  verifyRecordField,
  markRecordFieldNotApplicable,
} from '../services/recordService'

interface RecordReviewProps {
  recordId: string
  onBack: () => void
}

const FIELD_LABELS: Record<string, string> = {
  pcn: 'PhilSys Card Number',
  last_name: 'Last Name',
  given_name: 'Given Name',
  middle_name: 'Middle Name',
  date_of_birth: 'Date of Birth',
  address: 'Address',
  date_of_issue: 'Date of Issue',
  sex: 'Sex',
  blood_type: 'Blood Type',
  marital_status: 'Marital Status',
  place_of_birth: 'Place of Birth',
}

const FIELD_ORDER = Object.keys(FIELD_LABELS)

function RecordReview({ recordId, onBack }: RecordReviewProps) {
  const {
    fields,
    isLoading,
    error,
    refreshFields,
  } = useRecordFields(recordId)


    const [editingValues, setEditingValues] = useState<Record<string, string>>({})
    const [savingField, setSavingField] = useState<string | null>(null)
    const [actionError, setActionError] = useState<string | null>(null)

    async function handleSaveCorrection(fieldName: string) {
    const correctedValue = editingValues[fieldName]?.trim()

    if (!correctedValue) {
        setActionError('Please enter a corrected value.')
        return
    }

    try {
        setSavingField(fieldName)
        setActionError(null)

        await correctRecordField(recordId, fieldName, correctedValue)
        await refreshFields()

        setEditingValues((current) => {
            const updated = { ...current }
            delete updated[fieldName]
            return updated
        })
    } catch (err) {
        setActionError(
        err instanceof Error ? err.message : 'Failed to save correction.',
        )
    } finally {
        setSavingField(null)
    }
    }

    async function handleVerifyField(fieldName: string) {
        try {
            setSavingField(fieldName)
            setActionError(null)

            await verifyRecordField(recordId, fieldName)
            await refreshFields()
        } catch (err) {
            setActionError(
            err instanceof Error ? err.message : 'Failed to verify field.',
            )
        } finally {
            setSavingField(null)
        }
    }

    async function handleMarkNotApplicable(fieldName: string) {
    try {
        setSavingField(fieldName)
        setActionError(null)

        await markRecordFieldNotApplicable(recordId, fieldName)
        await refreshFields()
    } catch (err) {
        setActionError(
        err instanceof Error
            ? err.message
            : 'Failed to mark field as not applicable.',
        )
    } finally {
        setSavingField(null)
    }
    }


  return (
    <div>
      <div className="mb-8 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <button
            onClick={onBack}
            className="mb-3 text-sm font-medium text-gray-600 hover:text-gray-900"
          >
            ← Back to Records
          </button>

          <h2 className="text-xl font-semibold text-gray-900">
            Record Review
          </h2>

          <p className="mt-1 text-sm text-gray-500">
            Review the information extracted from the National ID.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
            <button
                onClick={refreshFields}
                disabled={isLoading}
                className="rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-100 disabled:opacity-50"
            >
                Refresh Fields
            </button>
        </div>
      </div>

      <div className="mb-6 rounded-lg border border-gray-200 bg-white p-4">
        <p className="text-xs font-medium uppercase text-gray-500">
          Record ID
        </p>
        <p className="mt-1 break-all font-mono text-sm text-gray-700">
          {recordId}
        </p>
      </div>
      {actionError && (
        <p className="mb-4 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700">
            {actionError}
        </p>
      )}

      {isLoading && (
        <div className="rounded-xl border border-gray-200 bg-white p-8 text-center text-gray-500">
          Loading extracted fields...
        </div>
      )}

      {error && (
        <div className="rounded-xl border border-red-200 bg-white p-6">
          <p className="text-sm text-red-600">{error}</p>

          <button
            onClick={refreshFields}
            className="mt-3 text-sm font-medium text-gray-900 underline"
          >
            Try again
          </button>
        </div>
      )}

      {!isLoading && !error && (
        <div className="overflow-hidden rounded-xl border border-gray-200 bg-white">
          <div className="border-b border-gray-200 px-6 py-4">
            <h3 className="font-semibold text-gray-900">
              Extracted Information
            </h3>
            <p className="mt-1 text-sm text-gray-500">
              {Object.keys(fields).length} fields retrieved
            </p>
          </div>

          <div className="divide-y divide-gray-100">
            {FIELD_ORDER.map((fieldName) => {
              const field = fields[fieldName]

              const displayValue = field?.is_not_applicable
                ? 'Not Applicable'
                : field?.corrected_value ?? field?.value ?? 'Not detected'

              return (
                <div
                  key={fieldName}
                  className="grid grid-cols-1 gap-2 px-6 py-5 sm:grid-cols-2"
                >
                  <div>
                    <p className="text-sm font-medium text-gray-700">
                      {FIELD_LABELS[fieldName]}
                    </p>

                    <p className="mt-1 break-words text-sm text-gray-900">
                      {displayValue}
                    </p>

                    {field?.corrected_value && (
                      <p className="mt-1 text-xs text-gray-500">
                        Original OCR: {field.value ?? 'Not detected'}
                      </p>
                    )}
                    <div className="mt-3 flex flex-col gap-2 sm:flex-row">
                    <input
                        type="text"
                        disabled={
                        !field ||
                        Boolean(field.is_not_applicable) ||
                        savingField === fieldName
                        }
                        value={
                        editingValues[fieldName] ??
                        field?.corrected_value ??
                        field?.value ??
                        ''
                        }
                        onChange={(event) =>
                        setEditingValues((current) => ({
                            ...current,
                            [fieldName]: event.target.value,
                        }))
                        }
                        placeholder="Enter corrected value"
                        className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
                    />

                    <button
                        onClick={() => handleSaveCorrection(fieldName)}
                        disabled={
                        !field ||
                        Boolean(field.is_not_applicable) ||
                        savingField === fieldName
                        }
                        className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
                    >
                        {savingField === fieldName ? 'Saving...' : 'Save Correction'}
                    </button>
                    <button
                    onClick={() => handleVerifyField(fieldName)}
                    disabled={
                        !field ||
                        Boolean(field.is_verified) ||
                        Boolean(field.is_not_applicable) ||
                        savingField === fieldName
                    }
                    className="rounded-lg bg-green-600 px-4 py-2 text-sm font-medium text-white hover:bg-green-700 disabled:opacity-50"
                    >
                    {savingField === fieldName
                        ? 'Processing...'
                        : field?.is_verified
                        ? 'Verified'
                        : 'Verify'}
                    </button>
                    <button
                    onClick={() => handleMarkNotApplicable(fieldName)}
                    disabled={
                        !field ||
                        Boolean(field.is_verified) ||
                        Boolean(field.is_not_applicable) ||
                        savingField === fieldName
                    }
                    className="rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-100 disabled:opacity-50"
                    >
                    {field?.is_not_applicable ? 'Not Applicable' : 'Mark N/A'}
                    </button>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-2 sm:justify-end">
                    <span className="rounded-full bg-gray-100 px-3 py-1 text-xs text-gray-700">
                      {field?.confidence_level ?? 'unavailable'}
                      {field?.confidence != null
                        ? ` · ${(field.confidence * 100).toFixed(1)}%`
                        : ''}
                    </span>

                    <span className="rounded-full bg-gray-100 px-3 py-1 text-xs text-gray-700">
                      {field?.validation_status ?? 'unavailable'}
                    </span>

                    <span className="rounded-full bg-gray-100 px-3 py-1 text-xs text-gray-700">
                      {field?.is_not_applicable
                        ? 'Not Applicable'
                        : field?.is_verified
                          ? 'Verified'
                          : field
                            ? 'Not Verified'
                            : 'Unavailable'}
                    </span>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}

export default RecordReview