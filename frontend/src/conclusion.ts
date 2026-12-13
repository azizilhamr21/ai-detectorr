import type { Detection } from './api'

type Evidence = Pick<Detection, 'provenance' | 'corner_mark' | 'label' | 'research'>

// Urutan bukti untuk tampilan. Skor CNN tidak dikalibrasi lintas generator.
export function conclusion(result: Evidence) {
  if (result.provenance === 'ai_declared') return 'C2PA mencatat penggunaan AI'
  if (result.corner_mark) return 'Ada pola mirip tanda air Gemini'
  if (!result.research) return 'Tidak dapat dipastikan · hanya CNN'
  if (result.research.label !== result.label)
    return 'Tidak dapat dipastikan · model berbeda pendapat'
  if (result.research.model !== 'combined914')
    return 'Tidak dapat dipastikan · pembanding tekstur lama'
  return result.label === 'REAL'
    ? 'Pola visual menyerupai foto asli'
    : 'Pola visual menyerupai gambar AI'
}
