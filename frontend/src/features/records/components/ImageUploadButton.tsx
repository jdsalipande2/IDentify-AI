import { useState } from 'react'
import type { ChangeEvent } from 'react'
import { uploadRecordImage } from '../services/recordService'

interface ImageUploadButtonProps {
  recordId: string
  side: 'front' | 'back'
  hasImage: boolean
  onUploaded: () => void
}

function ImageUploadButton({
  recordId,
  side,
  hasImage,
  onUploaded,
}: ImageUploadButtonProps) {
  const [isUploading, setIsUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleFileChange(
    event: ChangeEvent<HTMLInputElement>,
  ) {
    const file = event.target.files?.[0]

    if (!file) return

    try {
      setIsUploading(true)
      setError(null)

      await uploadRecordImage(recordId, side, file)
      await onUploaded()
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Image upload failed.',
      )
    } finally {
      setIsUploading(false)
      event.target.value = ''
    }
  }

  return (
    <div>
      <label className="inline-flex cursor-pointer items-center rounded-lg border border-gray-300 px-3 py-2 text-xs font-medium text-gray-700 hover:bg-gray-50">
        {isUploading
          ? 'Uploading...'
          : hasImage
            ? 'Replace Image'
            : 'Upload Image'}

        <input
          type="file"
          accept="image/jpeg,image/png,image/webp"
          onChange={handleFileChange}
          disabled={isUploading}
          className="hidden"
        />
      </label>

      {error && (
        <p className="mt-1 text-xs text-red-600">{error}</p>
      )}
    </div>
  )
}

export default ImageUploadButton