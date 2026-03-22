import { useCallback } from 'react'

const API_BASE = '/api'

export function usePrismSession() {
  const upload = useCallback(async (file: File) => {
    const formData = new FormData()
    formData.append('file', file)

    try {
      const res = await fetch(`${API_BASE}/upload`, {
        method: 'POST',
        body: formData,
      })
      if (!res.ok) {
        const err = await res.json()
        throw new Error(err.detail || 'Upload failed')
      }
      return await res.json()
    } catch (e) {
      console.error('Upload error:', e)
      return null
    }
  }, [])

  const startAnalysis = useCallback(async (sessionId: string) => {
    try {
      const res = await fetch(`${API_BASE}/analyze/${sessionId}`, {
        method: 'POST',
      })
      if (!res.ok) {
        const err = await res.json()
        throw new Error(err.detail || 'Analysis start failed')
      }
      return await res.json()
    } catch (e) {
      console.error('Analysis start error:', e)
      return null
    }
  }, [])

  const loadDemo = useCallback(async (datasetName: string) => {
    try {
      const res = await fetch(`${API_BASE}/demo/${datasetName}`, {
        method: 'POST',
      })
      if (!res.ok) {
        const err = await res.json()
        throw new Error(err.detail || 'Demo load failed')
      }
      return await res.json()
    } catch (e) {
      console.error('Demo load error:', e)
      return null
    }
  }, [])

  return { upload, startAnalysis, loadDemo }
}
