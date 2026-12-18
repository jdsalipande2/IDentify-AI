import { useEffect, useState } from 'react'
import { getRecords } from '../services/recordService'
import type { PersonRecord } from '../../../types/record'

export function useRecords() {
  const [records, setRecords] = useState<PersonRecord[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  async function fetchRecords() {
    try {
      setIsLoading(true)
      setError(null)

      const data = await getRecords()
      setRecords(data)
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Failed to load records.',
      )
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    fetchRecords()
  }, [])

  return {
    records,
    isLoading,
    error,
    refreshRecords: fetchRecords,
  }
}