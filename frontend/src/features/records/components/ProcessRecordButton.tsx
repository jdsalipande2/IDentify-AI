import { useState } from 'react'
import { processRecord } from '../services/recordService'

interface ProcessRecordButtonProps {
  recordId: string
  status: string
  onProcessed: () => void
}

function ProcessRecordButton({
  recordId,
  status,
  onProcessed,
}: ProcessRecordButtonProps) {
  const [isProcessing, setIsProcessing] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const canProcess =
    status === 'ready' ||
    status === 'needs_review' ||
    status === 'failed'

  
  async function handleProcess() {
    try {
        setIsProcessing(true)
        setError(null)

        const result = await processRecord(recordId)

        console.log('OCR Processing Results:', result)

        await onProcessed()
    } catch (err) {
        setError(
        err instanceof Error
            ? err.message
            : 'Failed to process record.',
        )
    } finally {
        setIsProcessing(false)
    }
  }

  if (!canProcess) return null

  return (
    <div>
      <button
        onClick={handleProcess}
        disabled={isProcessing}
        className="rounded-lg bg-blue-600 px-3 py-2 text-xs font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {isProcessing ? 'Processing...' : 'Process ID'}
      </button>

      {error && (
        <p className="mt-1 max-w-40 text-xs text-red-600">
          {error}
        </p>
      )}
    </div>
  )
}

export default ProcessRecordButton
