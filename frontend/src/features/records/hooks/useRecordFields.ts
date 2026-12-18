import { useCallback, useEffect, useState } from 'react'
import { getRecordFields } from '../services/recordService'
import type { ExtractedField } from '../../../types/record'

export function useRecordFields(recordId: string | null) {
  const [fields, setFields] = useState<Record<string, ExtractedField>>({})
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchFields = useCallback(async () => {
    if (!recordId) {
      setFields({})
      return
    }

    try {
      setIsLoading(true)
      setError(null)

      const data = await getRecordFields(recordId)
      setFields(data)
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Failed to load extracted fields.',
      )
    } finally {
      setIsLoading(false)
    }
  }, [recordId])

  useEffect(() => {
    fetchFields()
  }, [fetchFields])

  return {
    fields,
    isLoading,
    error,
    refreshFields: fetchFields,
  }
}