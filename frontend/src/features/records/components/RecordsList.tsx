import { useState } from 'react'
import type { PersonRecord } from '../../../types/record'
import ImageUploadButton from './ImageUploadButton'
import ProcessRecordButton from './ProcessRecordButton'
import {
  deleteRecord,
  exportVerifiedRecordsToExcel,
} from '../services/recordService'

interface RecordsListProps {
  records: PersonRecord[]
  isLoading: boolean
  error: string | null
  onRetry: () => void
  onSelectRecord: (recordId: string) => void
}

function formatDate(dateString: string) {
  return new Date(dateString.replace(' ', 'T') + 'Z').toLocaleString()
}

function getStatusStyle(status: PersonRecord['status']) {
  const styles = {
    incomplete: 'bg-gray-100 text-gray-700',
    ready: 'bg-blue-100 text-blue-700',
    processing: 'bg-yellow-100 text-yellow-700',
    needs_review: 'bg-orange-100 text-orange-700',
    verified: 'bg-green-100 text-green-700',
    failed: 'bg-red-100 text-red-700',
  }

  return styles[status]
}

function RecordsList({
  records,
  isLoading,
  error,
  onRetry,
  onSelectRecord,
}: RecordsListProps) {
  const [isExporting, setIsExporting] = useState(false)
  const [deletingRecordId, setDeletingRecordId] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)

  async function handleExport() {
    try {
      setIsExporting(true)
      setActionError(null)

      await exportVerifiedRecordsToExcel()
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : 'Failed to export records.',
      )
    } finally {
      setIsExporting(false)
    }
  }

  async function handleDelete(recordId: string) {
    const confirmed = window.confirm(
      'Are you sure you want to permanently delete this record and its uploaded images?',
    )

    if (!confirmed) return

    try {
      setDeletingRecordId(recordId)
      setActionError(null)

      await deleteRecord(recordId)
      onRetry()
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : 'Failed to delete record.',
      )
    } finally {
      setDeletingRecordId(null)
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-lg font-semibold text-gray-900">
          Person Records
        </h2>

        <button
          onClick={handleExport}
          disabled={isExporting}
          className="rounded-lg bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {isExporting ? 'Exporting...' : 'Export Verified Records'}
        </button>
      </div>

      {actionError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {actionError}
        </div>
      )}

      {isLoading ? (
        <div className="rounded-xl border border-gray-200 bg-white p-8 text-center text-gray-500">
          Loading records...
        </div>
      ) : error ? (
        <div className="rounded-xl border border-red-200 bg-white p-8 text-center">
          <p className="text-red-600">{error}</p>
          <button
            onClick={onRetry}
            className="mt-4 rounded-lg bg-gray-900 px-4 py-2 text-sm text-white hover:bg-gray-700"
          >
            Try again
          </button>
        </div>
      ) : records.length === 0 ? (
        <div className="rounded-xl border border-gray-200 bg-white p-8 text-center text-gray-500">
          No records found. Create your first record to get started.
        </div>
      ) : (
        <div className="overflow-hidden rounded-xl border border-gray-200 bg-white">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-gray-200 bg-gray-50 text-gray-500">
                <tr>
                  <th className="px-6 py-4 font-medium">Record ID</th>
                  <th className="px-6 py-4 font-medium">Front Image</th>
                  <th className="px-6 py-4 font-medium">Back Image</th>
                  <th className="px-6 py-4 font-medium">Status</th>
                  <th className="px-6 py-4 font-medium">Actions</th>
                  <th className="px-6 py-4 font-medium">Created At</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-gray-100">
                {records.map((record) => (
                  <tr key={record.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 font-mono text-xs text-gray-600">
                      {record.id}
                    </td>

                    <td className="px-6 py-4">
                      <div className="flex flex-col items-start gap-2">
                        <span className="text-gray-600">
                          {record.front_image_path ? 'Uploaded' : 'Missing'}
                        </span>

                        <ImageUploadButton
                          recordId={record.id}
                          side="front"
                          hasImage={Boolean(record.front_image_path)}
                          onUploaded={onRetry}
                        />
                      </div>
                    </td>

                    <td className="px-6 py-4">
                      <div className="flex flex-col items-start gap-2">
                        <span className="text-gray-600">
                          {record.back_image_path ? 'Uploaded' : 'Missing'}
                        </span>

                        <ImageUploadButton
                          recordId={record.id}
                          side="back"
                          hasImage={Boolean(record.back_image_path)}
                          onUploaded={onRetry}
                        />
                      </div>
                    </td>

                    <td className="px-6 py-4">
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-medium ${getStatusStyle(record.status)}`}
                      >
                        {record.status.replace('_', ' ')}
                      </span>
                    </td>

                    <td className="px-6 py-4">
                      <div className="flex flex-col items-start gap-2">
                        <ProcessRecordButton
                          recordId={record.id}
                          status={record.status}
                          onProcessed={onRetry}
                        />

                        <button
                          onClick={() => onSelectRecord(record.id)}
                          className="text-sm font-medium text-blue-600 hover:text-blue-800"
                        >
                          Review
                        </button>

                        <button
                          onClick={() => handleDelete(record.id)}
                          disabled={deletingRecordId === record.id}
                          className="text-sm font-medium text-red-600 hover:text-red-800 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          {deletingRecordId === record.id
                            ? 'Deleting...'
                            : 'Delete'}
                        </button>
                      </div>
                    </td>

                    <td className="whitespace-nowrap px-6 py-4 text-gray-500">
                      {formatDate(record.created_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}

export default RecordsList