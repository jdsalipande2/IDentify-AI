import { useState } from 'react'
import RecordsList from './features/records/components/RecordsList'
import { useRecords } from './features/records/hooks/useRecords'
import {
  createRecord,
  exportVerifiedRecordsToExcel,
} from './features/records/services/recordService'
import RecordReview from './features/records/components/RecordReview'

function App() {
  const {
    records,
    isLoading,
    error,
    refreshRecords,
  } = useRecords()

  const [isCreating, setIsCreating] = useState(false)
  const [createError, setCreateError] = useState<string | null>(null)
  const [selectedRecordId, setSelectedRecordId] = useState<string | null>(null)
  const [isExporting, setIsExporting] = useState(false)
  const [exportError, setExportError] = useState<string | null>(null)

  async function handleCreateRecord() {
    try {
      setIsCreating(true)
      setCreateError(null)

      await createRecord()
      await refreshRecords()
    } catch (err) {
      setCreateError(
        err instanceof Error ? err.message : 'Failed to create record.',
      )
    } finally {
      setIsCreating(false)
    }
  }

  async function handleExport() {
    try {
      setIsExporting(true)
      setExportError(null)

      await exportVerifiedRecordsToExcel()
    } catch (err) {
      setExportError(
        err instanceof Error ? err.message : 'Failed to export records.',
      )
    } finally {
      setIsExporting(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="border-b border-gray-200 bg-white px-8 py-5">
        <h1 className="text-2xl font-bold text-gray-900">
          IDentify-AI
        </h1>

        <p className="mt-1 text-sm text-gray-500">
          National ID Information Extraction and Verification
        </p>
      </header>

      <main className="mx-auto max-w-7xl px-8 py-10">
        {selectedRecordId ? (
          <RecordReview
            recordId={selectedRecordId}
            onBack={async () => {
              await refreshRecords()
              setSelectedRecordId(null)
            }}
          />
        ) : (
          <>
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <h2 className="text-xl font-semibold text-gray-900">
                  Person Records
                </h2>

                <p className="mt-2 text-gray-500">
                  Manage National ID records and review extracted information.
                </p>
              </div>

              <div className="flex flex-wrap gap-3">
                <button
                  onClick={handleExport}
                  disabled={isExporting}
                  className="rounded-lg border border-gray-300 bg-white px-5 py-2.5 text-sm font-medium text-gray-700 hover:bg-gray-100 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {isExporting ? 'Exporting...' : 'Export Verified Records'}
                </button>

                <button
                  onClick={handleCreateRecord}
                  disabled={isCreating}
                  className="rounded-lg bg-gray-900 px-5 py-2.5 text-sm font-medium text-white hover:bg-gray-700 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {isCreating ? 'Creating...' : '+ New Record'}
                </button>
              </div>
            </div>

            {createError && (
              <p className="mt-4 text-sm text-red-600">
                {createError}
              </p>
            )}

            {exportError && (
              <p className="mt-4 text-sm text-red-600">
                {exportError}
              </p>
            )}

            <div className="mt-8">
              <RecordsList
                records={records}
                isLoading={isLoading}
                error={error}
                onRetry={refreshRecords}
                onSelectRecord={setSelectedRecordId}
              />
            </div>
          </>
        )}
      </main>
    </div>
  )
}

export default App
