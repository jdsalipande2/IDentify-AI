import { useCallback, useEffect, useRef, useState } from 'react'
import { getRecordFields } from '../services/recordService'
import type { ExtractedField } from '../../../types/record'

export function useRecordFields(recordId: string | null) {
  const [fields, setFields] = useState<Record<string, ExtractedField>>({})
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const hasLoaded = useRef(false)

  const fetchFields = useCallback(async () => {
    if (!recordId) {
      setFields({})
      return
    }

    try {
      if (!hasLoaded.current) {
        setIsLoading(true)
      }

      setError(null)

      const data = await getRecordFields(recordId)
      setFields(data)
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Failed to load extracted fields.',
      )
    } finally {
      hasLoaded.current = true
      setIsLoading(false)
    }
  }, [recordId])

  useEffect(() => {
    hasLoaded.current = false
    fetchFields()
  }, [fetchFields])

  return {
    fields,
    isLoading,
    error,
    refreshFields: fetchFields,
  }
}