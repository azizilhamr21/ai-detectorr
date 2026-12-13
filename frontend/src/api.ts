export const labels = { REAL: 'Foto asli', AI_GENERATED: 'Buatan AI' }
export type Detection = {
  corner_mark?: boolean
  provenance?: 'ai_declared' | 'no_declaration' | 'unverified' | 'unavailable'
  research?: { model: 'texture96' | 'combined914'; label: keyof typeof labels }
  label: keyof typeof labels
  scores: Record<keyof typeof labels, number>
  confidence: number
  device: string
  best_epoch: number
}
export type Entry = {
  id: string
  created_at: string
  detection: Detection
  image: { format: string; width: number; height: number }
}
export const rawScore = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 3 })

const messages: Record<string, string> = {
  research_unavailable: 'Bobot riset tidak tersedia atau tidak cocok. Nonaktifkan perbandingan untuk memakai CNN.',
  authentication_required: 'Masuk dengan akun dan kata sandi dari terminal backend.',
  inference_unavailable: 'Model tidak tersedia. Periksa checkpoint di backend.',
  storage_unavailable: 'Penyimpanan riwayat tidak tersedia.',
  server_busy: 'Dua unggahan sedang diproses. Coba lagi sebentar.',
  rate_limited: 'Batas permintaan tercapai. Coba lagi dalam satu menit.',
  image_too_large: 'Batas gambar 20 juta piksel dan 8192 piksel per sisi.',
  animated_image: 'Gambar animasi belum didukung.',
  accounts_unconfigured: 'Jalankan Uvicorn dengan serve:local --factory.',
}
export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch('/api/' + path, { cache: 'no-store', ...init })
  const data = await response.json()
  if (!response.ok) throw new Error(messages[data.error?.code] ??
    (response.status >= 500 ? 'Server lokal bermasalah.' : 'Permintaan ditolak. Periksa format dan isi gambar.'))
  return data
}
export function explain(error: unknown) {
  return error instanceof Error && !(error instanceof TypeError || error instanceof SyntaxError)
    ? error.message : 'Tidak dapat menghubungi API. Periksa Uvicorn di port 8001.'
}
export function send(path: 'upload' | 'predict', file: File, compare: 'none' | 'texture96' | 'combined914' = 'none') {
  const body = new FormData()
  body.append('file', file, 'gambar')
  return request<Pick<Entry, 'image'> & Partial<Pick<Entry, 'detection'>>>(
    compare === 'combined914' ? 'predict?compare_combined=true' :
      compare === 'texture96' ? 'predict?compare_texture=true' : path, { method: 'POST', body })
}
