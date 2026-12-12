import test from 'node:test'
import assert from 'node:assert/strict'
import { conclusion } from './src/conclusion.ts'

test('Empat kombinasi pada riwayat pengguna', () => {
  for (const label of ['AI_GENERATED', 'REAL']) {
    assert.equal(conclusion({ provenance: 'ai_declared', label: 'REAL',
      research: { label }, corner_mark: true }), 'C2PA mencatat penggunaan AI')
  }
  assert.match(conclusion({ label: 'REAL', research: { label: 'AI_GENERATED' } }), /Belum pasti/)
  assert.equal(conclusion({ label: 'REAL', research: { label: 'REAL' } }), 'Pola visual menyerupai foto asli')
})

test('Petunjuk visual dan riwayat lama tidak dianggap deklarasi', () => {
  assert.match(conclusion({ label: 'REAL', corner_mark: true }), /mirip tanda air/)
  assert.match(conclusion({ label: 'AI_GENERATED' }), /Pola visual/)
  assert.doesNotMatch(conclusion({ label: 'REAL', provenance: 'unverified' }), /C2PA|%/)
})
