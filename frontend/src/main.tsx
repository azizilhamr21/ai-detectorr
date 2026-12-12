import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowRight, ChartNoAxesColumn, CircleAlert, Cpu, FileImage, History, ImageUp,
  Info, LoaderCircle, LockKeyhole, RefreshCw, ScanLine, ShieldCheck, Trash2, X,
} from 'lucide-react'
import { explain, labels, percent, request, send, type Detection, type Entry } from './api'
import './style.css'

function conclusion(result: Detection) {
  if (result.provenance === 'ai_declared') return 'Metadata mencatat penggunaan AI'
  if (result.corner_mark) return 'Ada pola mirip tanda air Gemini'
  if (result.research && result.research.label !== result.label) return 'Kedua model berbeda pendapat'
  return result.label === 'REAL' ? 'Keaslian belum bisa dipastikan' : 'Pola visual menyerupai gambar AI'
}

function originNote(result: Detection) {
  switch (result.provenance) {
    case 'ai_declared':
      return 'C2PA mencatat penggunaan AI generatif saat membuat atau mengedit gambar. Identitas penerbit belum dipastikan. Skor visual bisa berbeda.'
    case 'no_declaration':
      return 'Tidak ditemukan deklarasi AI yang dikenali. Menyimpan ulang atau mengambil tangkapan layar bisa menghilangkan metadata.'
    case 'unverified':
      return 'Metadata C2PA tidak lolos pemeriksaan. Asal gambar belum diketahui.'
    default:
      return 'Pemeriksaan metadata tidak tersedia. Perbarui backend dan periksa dependensi.'
  }
}

function Results({ result, thinking }: { result?: Detection; thinking: boolean }) {
  return <section className="flex flex-col" aria-live="polite">
    <h2><ChartNoAxesColumn/> Hasil analisis</h2>
    {result ? <div className="my-auto py-6">
      <h3 className="text-2xl font-bold mb-2">{conclusion(result)}</h3>
      <p className="mb-4">{originNote(result)}</p>
      {result.corner_mark && <p className="text-mint mb-4">Pola bintang di kanan bawah menyerupai tanda air Gemini. Ikon serupa bisa ditambahkan siapa saja. Pemeriksaan ini tidak membaca SynthID.</p>}
      {result.research && <div className="text-sm mb-4 rounded-lg bg-[#0b172c] p-3">
        <div>CNN 32 px · {labels[result.label]}</div>
        <div className="text-mint">Tekstur 224 px · {labels[result.research.label]}</div>
        <p className="mt-2">Tekstur hanya memberi label. Model ini salah menandai 14 dari 23 referensi eksternal sebagai AI.</p>
      </div>}
      <h4 className="text-sm font-semibold mb-2">Skor mentah CNN 32 px</h4>
      {(['AI_GENERATED', 'REAL'] as const).map(key =>
        <label className="block mb-4" key={key}>
          <output className="float-right font-semibold">{percent.format(result.scores[key])}</output>
          Pola {labels[key].toLowerCase()}
          <progress className={key} value={result.scores[key]} max={1}/>
        </label>)}
      <p className="flex gap-2 items-center"><Cpu size={16}/> CNN · Epoch {result.best_epoch} · {result.device.toUpperCase()}</p>
    </div> : <div className="flex flex-col items-center justify-center flex-1 py-7 text-center">
      <div className="radar">{thinking ? <LoaderCircle className="animate-spin"/> : <ScanLine/>}</div>
      <h3 className="font-semibold text-lg mt-4">{thinking ? 'Menganalisis gambar…' : 'Menunggu analisis'}</h3>
      <p className="mt-1">{thinking ? 'Model sedang membaca pola gambar.' : 'Skor buatan AI dan foto asli akan muncul di sini.'}</p>
    </div>}
    <aside className="flex gap-3"><Info size={17} className="shrink-0 mt-0.5"/>
      <div>Skor mentah CIFAKE 32 × 32 bukan bukti keaslian. Dalam uji kecil di luar CIFAKE, model hanya mengenali 2 dari 12 gambar AI.</div>
    </aside>
  </section>
}

function HistoryPanel({ revision, analyzing }: { revision: number; analyzing: boolean }) {
  const [items, setItems] = useState<Entry[]>([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [reload, setReload] = useState(0)
  const [clearing, setClearing] = useState(false)
  useEffect(() => {
    const controller = new AbortController()
    setLoading(true)
    setError('')
    request<{items: Entry[]}>('history', { signal: controller.signal })
      .then(data => { if (!controller.signal.aborted) setItems(data.items) })
      .catch(e => { if (!controller.signal.aborted) { setItems([]); setError(explain(e)) } })
      .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [revision, reload])
  async function clear() {
    if (!confirm('Hapus semua hasil analisis akun ini? Tindakan ini tidak dapat dibatalkan.')) return
    setClearing(true)
    try {
      await request('history', { method: 'DELETE' })
      setReload(n => n + 1)
    } catch (e) { setError(explain(e)) }
    finally { setClearing(false) }
  }
  return <section id="history" className="mt-5 scroll-mt-4" aria-live="polite">
    <div className="flex justify-between gap-3 flex-wrap">
      <h2><History/> Riwayat analisis</h2>
      <div className="flex gap-4">
        <button disabled={loading || clearing} onClick={() => setReload(n => n + 1)}><RefreshCw size={16}/> Muat ulang</button>
        {!!items.length && <button className="danger" disabled={loading || clearing || analyzing} onClick={clear}><Trash2 size={16}/> Hapus riwayat saya</button>}
      </div>
    </div>
    <div className="mt-5 border-t border-line">
      {error && <p role="alert">{error}</p>}
      {loading ? <p className="pt-5">Memuat riwayat…</p> : !error && !items.length &&
        <p className="flex justify-center items-center gap-2 pt-6 pb-2"><FileImage size={19}/> Belum ada gambar yang dianalisis.</p>}
      {items.map(({id, created_at, image, detection}) =>
        <div key={id} className="flex flex-wrap justify-between gap-2 py-4 border-b border-line text-sm">
          <time dateTime={created_at}>{new Date(created_at).toLocaleString('id-ID')}</time>
          <p>{image.format} · {image.width} × {image.height} px</p>
          <b>{detection.provenance === 'ai_declared' && <span className="block text-mint">C2PA · Deklarasi AI</span>}
            {detection.corner_mark && <span className="block text-mint">Pola mirip tanda air Gemini</span>}
            CNN · Pola {labels[detection.label].toLowerCase()} · {percent.format(detection.confidence)}
            {detection.research && <span className="block text-mint">Tekstur · {labels[detection.research.label]}</span>}
          </b>
        </div>)}
    </div>
  </section>
}

function App() {
  const [selection, setSelection] = useState<{file: File; url: string}>()
  const [result, setResult] = useState<Detection>()
  const [compare, setCompare] = useState(false)
  const [busy, setBusy] = useState<'upload' | 'predict'>()
  const [error, setError] = useState('')
  const [drag, setDrag] = useState(false)
  const [revision, setRevision] = useState(0)
  const input = useRef<HTMLInputElement>(null)
  useEffect(() => () => { if (selection) URL.revokeObjectURL(selection.url) }, [selection])
  function reset() {
    setSelection(undefined)
    setResult(undefined)
    setError('')
  }
  async function choose(files: FileList) {
    if (busy || !files.length) return
    const file = files[0]
    reset()
    if (files.length !== 1 || !file.size || file.size > 10 * 1024 * 1024) {
      setError('Pilih satu gambar berukuran hingga 10 MiB.')
      return
    }
    setBusy('upload')
    try {
      await send('upload', file)
      setSelection({ file, url: URL.createObjectURL(file) })
    } catch (e) { setError(explain(e)) }
    finally { setBusy(undefined) }
  }
  async function analyze() {
    if (!selection || busy) return
    setBusy('predict')
    setError('')
    setResult(undefined)
    try {
      const { detection } = await send('predict', selection.file, compare)
      if (!detection) throw new Error('Hasil analisis tidak tersedia.')
      if (compare && !detection.research) setError('Backend lama hanya menjalankan CNN. Mulai ulang backend untuk membandingkan model.')
      setResult(detection)
      setRevision(n => n + 1)
    } catch (e) { setError(explain(e)) }
    finally { setBusy(undefined) }
  }
  return <>
    <header><div className="wrap flex justify-between items-center gap-3">
      <div className="brand"><ScanLine size={30}/> AI Detector</div>
      <a href="#history"><History size={17}/> Riwayat</a>
    </div></header>
    <main className="wrap">
      <div className="flex items-center gap-2 text-mint text-xs tracking-widest uppercase font-semibold"><ShieldCheck size={16}/> Pemrosesan lokal</div>
      <h1>Periksa asal gambar</h1>
      <p className="intro">Bandingkan pola gambar dengan foto asli dan gambar buatan AI dalam dataset CIFAKE.</p>
      <div className="grid md:grid-cols-[1.15fr_1fr] gap-5 mt-8">
        <section>
          <h2><ImageUp/> Unggah gambar</h2>
          <div className={'drop ' + (drag ? 'active' : '')}
            onDragOver={e => { e.preventDefault(); setDrag(true) }}
            onDragLeave={() => setDrag(false)}
            onDrop={e => { e.preventDefault(); setDrag(false); void choose(e.dataTransfer.files) }}>
            <input hidden ref={input} type="file" accept="image/jpeg,image/png,image/webp"
              onChange={e => { if (e.target.files) void choose(e.target.files); e.target.value = '' }}/>
            {selection ? <>
              <img alt="Pratinjau gambar" src={selection.url}/>
              <span className="truncate max-w-full">{selection.file.name}</span>
              <div className="flex gap-5"><button disabled={!!busy} onClick={() => input.current?.click()}>Ganti gambar</button>
                <button disabled={!!busy} onClick={reset}><X size={15}/> Lepas</button></div>
            </> : <>
              <div className="icon">{busy ? <LoaderCircle className="animate-spin"/> : <ImageUp/>}</div>
              <b>{busy ? 'Memeriksa berkas…' : 'Seret gambar ke sini'}</b>
              <p>JPEG, PNG, atau WebP statis · Maks. 10 MiB</p>
              <button className="pick" disabled={!!busy} onClick={() => input.current?.click()}>Pilih gambar</button>
            </>}
          </div>
          <label className="flex items-start gap-3 mb-4 text-sm cursor-pointer">
            <input type="checkbox" className="mt-1 accent-mint" checked={compare} disabled={!!busy}
              onChange={e => { setCompare(e.target.checked); setResult(undefined); setError('') }}/>
            <span>Bandingkan dengan model tekstur 224 px
              <span className="block text-xs text-[#b3c4de]">Eksperimen khusus riset nonkomersial · rentan salah menandai foto asli</span>
            </span>
          </label>
          <button className="primary" onClick={analyze} disabled={!selection || !!busy}>
            {busy === 'predict' ? 'Menganalisis…' : 'Analisis gambar'} <ArrowRight size={18}/></button>
          {error && <p role="alert"><CircleAlert className="inline mr-2" size={16}/>{error}</p>}
        </section>
        <Results result={result} thinking={busy === 'predict'}/>
      </div>
      <HistoryPanel revision={revision} analyzing={!!busy}/>
      <footer><LockKeyhole size={15}/> Hingga 100 hasil per akun disimpan secara lokal tanpa gambar atau nama berkas.</footer>
    </main>
  </>
}
createRoot(document.getElementById('root')!).render(<App/>)
