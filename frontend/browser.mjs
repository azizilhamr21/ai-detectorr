import assert from 'node:assert/strict'
import { chromium } from 'playwright-core'
import { createServer } from 'vite'

const { TEST_PASSWORD, TEST_IMAGE, TEST_API } = process.env
assert(TEST_PASSWORD && TEST_IMAGE && TEST_API)
const vite = await createServer({
  server: { port: 5174, proxy: { '/api/': { target: TEST_API } } },
})
let browser
try {
  await vite.listen()
  browser = await chromium.launch({ channel: 'chrome', headless: true })
  for (const [url, width] of [[vite.resolvedUrls.local[0], 1280], [TEST_API + '/app/', 375]]) {
    const page = await browser.newPage({
      httpCredentials: { username: 'browser', password: TEST_PASSWORD },
      viewport: { width, height: 850 },
    })
    page.setDefaultTimeout(15000)
    const errors = []
    page.on('pageerror', error => errors.push(error.message))
    await page.goto(url)
    await page.getByText('Belum ada gambar yang dianalisis.').waitFor()
    const input = page.locator('input[type=file]')
    await input.setInputFiles({name: 'invalid.png', mimeType: 'image/png', buffer: Buffer.from('bad')})
    await page.getByRole('alert').waitFor()
    await input.setInputFiles(width === 375 ? process.env.TEST_AI : TEST_IMAGE)
    await page.getByAltText('Pratinjau gambar').waitFor()
    if (width === 375) await page.getByRole('combobox').selectOption('combined914')
    await page.getByRole('button', { name: 'Analisis gambar' }).click()
    const details = page.locator('details')
    await details.waitFor({timeout: 40000})
    assert.equal(await details.evaluate(el => el.open), false)
    await details.locator('summary').click()
    assert.equal(await page.locator('progress').count(), 2)
    await page.locator('#history time').waitFor()
    const headline = await page.locator('h3').innerText()
    assert.equal(await page.locator('#history b').first().innerText(), headline)
    assert.doesNotMatch(await page.locator('main').innerText(), /%/)
    if (width === 375) {
      await page.getByText(/^Gabungan 9.14 · (Foto asli|Buatan AI)/).waitFor()
      assert.match(headline, /^C2PA/)
      await page.locator('#history').getByText(/^C2PA/).waitFor()
      await details.locator('summary').click()
      await page.locator('#history').getByText(/Gabungan 9.14/).waitFor()
      await page.getByRole('combobox').selectOption('texture96')
      await input.setInputFiles(process.env.TEST_JPEG)
      await page.getByText('converted.jpg').waitFor()
      await page.getByRole('button', { name: 'Analisis gambar' }).click()
      await page.getByRole('heading', {name: 'Ada pola mirip tanda air Gemini'}).waitFor()
      await page.getByText(/^Tekstur 224 px · (Foto asli|Buatan AI)/).waitFor()
      await page.locator('#history time').nth(1).waitFor()
    } else {
      assert.match(headline, /Tidak dapat dipastikan · hanya CNN/)
    }
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth))
    page.once('dialog', dialog => dialog.accept())
    await page.getByText('Hapus riwayat saya').click()
    await page.getByText('Belum ada gambar yang dianalisis.').waitFor()
    assert.deepEqual(errors, [])
    console.log('Lulus Chrome', width, 'px')
    await page.close()
  }
} finally {
  await browser?.close()
  await vite.close()
}
