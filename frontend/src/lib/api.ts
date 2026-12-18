const API_BASE_URL = import.meta.env.VITE_API_BASE_URL

export async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {},
): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${endpoint}`, options)

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || `Request failed with status ${response.status}`,
    )
  }

  return response.json() as Promise<T>
}