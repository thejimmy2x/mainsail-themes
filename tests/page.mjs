// The Theme page in Chrome, against a small stand-in for Moonraker. No printer is asked.
//   npm install --no-save playwright-core     once, in any folder; set PLAYWRIGHT_DIR to that folder
//   node tests/page.mjs                       CHROME=<path> if Chrome is somewhere unusual
import { createRequire } from 'node:module'
import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import http from 'node:http'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const ROOT = fileURLToPath(new URL('..', import.meta.url))
const { chromium } = createRequire(pathToFileURL((process.env.PLAYWRIGHT_DIR || ROOT) + '/'))('playwright-core')
const TEMP = fs.mkdtempSync(path.join(os.tmpdir(), 'theme-page-'))
const CONFIG = path.join(TEMP, 'config'), WEB = path.join(TEMP, 'web')
fs.mkdirSync(CONFIG)
fs.mkdirSync(WEB)
fs.writeFileSync(path.join(WEB, 'index.html'), '<title>Mainsail</title>')
execFileSync(process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3'), [ROOT + 'install.py', 'crayon', '--config', CONFIG, '--web', WEB])

let bad = 0
const check = (name, ok, detail = '') => { if (!ok) bad++; console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${ok || !detail ? '' : ' - ' + detail}`) }
const TYPES = { '.html': 'text/html', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.jpg': 'image/jpeg', '.png': 'image/png' }
const uploads = []

// Only what the page uses: read a file, upload, list, make, delete, copy and move.
const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x'), q = url.searchParams
  const at = (p) => { const full = path.join(TEMP, path.normalize(p)); if (!full.startsWith(TEMP + path.sep)) throw new Error('outside'); return full }
  const json = (body, status = 200) => { res.writeHead(status, { 'content-type': 'application/json' }); res.end(JSON.stringify(body)) }
  const send = (file) => { if (!fs.existsSync(file)) return json({}, 404); res.writeHead(200, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream' }); res.end(fs.readFileSync(file)) }
  try {
    if (url.pathname === '/server/database/item') return json({ result: { value: { a1: { name: 'Daily' }, a2: { name: 'Fans' } } } })
    if (url.pathname === '/server/files/upload') {
      const chunks = []
      for await (const c of req) chunks.push(c)
      const form = await new Response(Buffer.concat(chunks), { headers: { 'content-type': req.headers['content-type'] } }).formData()
      const file = form.get('file')
      uploads.push(file.name)
      fs.writeFileSync(at(path.join('config', form.get('path'), file.name)), Buffer.from(await file.arrayBuffer()))
      return json({ result: {} })
    }
    if (url.pathname === '/server/files/directory') {
      const dir = at(q.get('path'))
      if (req.method === 'POST') { fs.mkdirSync(dir); return json({ result: {} }) }
      if (req.method === 'DELETE') { fs.rmSync(dir, { recursive: true }); return json({ result: {} }) }
      if (!fs.existsSync(dir)) return json({}, 404)
      const all = fs.readdirSync(dir, { withFileTypes: true })
      return json({ result: { dirs: all.filter((e) => e.isDirectory()).map((e) => ({ dirname: e.name })), files: all.filter((e) => e.isFile()).map((e) => ({ filename: e.name })) } })
    }
    if (url.pathname === '/server/files/copy' || url.pathname === '/server/files/move') {
      const from = at(q.get('source'))
      let to = at(q.get('dest'))
      if (fs.existsSync(to) && fs.statSync(to).isDirectory()) to = path.join(to, path.basename(from))
      if (url.pathname.endsWith('copy')) fs.cpSync(from, to, { recursive: true }); else fs.renameSync(from, to)
      return json({ result: {} })
    }
    if (url.pathname.startsWith('/server/files/config/')) return send(at('config/' + decodeURIComponent(url.pathname.slice(21))))
    return send(at('web' + (url.pathname === '/' ? '/index.html' : url.pathname)))
  } catch (err) { json({ error: String(err) }, 400) }
})
await new Promise((done) => server.listen(0, '127.0.0.1', done))
const ORIGIN = 'http://127.0.0.1:' + server.address().port
const browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : { channel: 'chrome' })
const live = (name) => fs.readFileSync(path.join(CONFIG, '.theme', name), 'utf8')

try {
  const page = await browser.newPage({ viewport: { width: 1000, height: 900 } })
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  const open = async () => { await page.goto(ORIGIN + '/theme-settings.html'); await page.waitForSelector('#form:not([hidden])') }
  const status = () => page.locator('#status').innerText()
  const save = async () => { await page.locator('#save').click(); await page.waitForFunction(() => !document.getElementById('save').disabled && document.getElementById('status').textContent); return status() }
  const pick = async (name, text) => { await page.locator('#logo').setInputFiles({ name, mimeType: TYPES[path.extname(name)] || 'text/plain', buffer: Buffer.from(text) }); await page.waitForTimeout(250); return status() }
  const svg = (inner, attrs = '') => `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 9 9" ${attrs}>${inner}</svg>`

  await open()
  check('Crayon is marked as in use', (await page.locator('#themes li.in-use h3').innerText()) === 'Crayon')
  check('every theme and stock are offered', (await page.locator('#themes li').count()) === fs.readdirSync(ROOT + 'themes').length + 1)
  check('the page says that it has no login', /no login of its own/.test(await page.locator('main').innerText()))

  await page.locator('#colors input[type=color]').first().fill('#123456')
  await save()
  check('a color is saved', /#123456/.test(live('user.css')))

  // The refusals must stop the upload itself, not only show a message.
  uploads.length = 0
  for (const [what, text] of [
    ['a script', svg('<script>1</script>')],
    ['an event', svg('<path d="M0 0h9"/>', 'onload="1"')],
    ['foreign content', svg('<foreignObject><p xmlns="http://www.w3.org/1999/xhtml">x</p></foreignObject>')],
    ['a link', svg('<a xlink:href="javascript:1"><path d="M0 0h9"/></a>')],
    ['an outside picture', svg('<image href="https://example.com/a.png"/>')],
    ['animation', svg('<a href="#x"><animate attributeName="href" to="javascript:1"/></a>')],
    ['broken markup', '<svg><path></svg>'],
  ]) {
    const said = await pick('logo.svg', text)
    check(`an SVG with ${what} is refused`, /plain SVG|not a working SVG/.test(said), said)
    await save()
  }
  check('no refused logo was uploaded', !uploads.some((n) => n.startsWith('user-logo')), uploads.join(' '))
  check('a wrong file type is refused', /not supported/.test(await pick('logo.html', '<p>x</p>')))

  const plain = svg('<defs><linearGradient id="g"/></defs><use href="#g"/><path fill="url(#g)" d="M0 0h9v9z"/>')
  await pick('Mine.SVG', plain)
  await save()
  check('a plain SVG logo is saved', live('user-logo.svg') === plain && /--user-logo: url\("user-logo\.svg/.test(live('user.css')))

  await page.locator('#themes button', { hasText: 'Apply Tacticool' }).click()
  await page.waitForFunction(() => document.title === 'Mainsail', null, { timeout: 15000 })
  check('Apply switches the theme', JSON.parse(live('settings.json')).id === 'tacticool')
  await open()
  await page.locator('#themes button', { hasText: 'Apply Crayon' }).click()
  await page.waitForFunction(() => document.title === 'Mainsail', null, { timeout: 15000 })
  check('switching back keeps color and logo', /#123456/.test(live('user.css')) && live('user-logo.svg') === plain)

  await page.setViewportSize({ width: 390, height: 844 })
  await open()
  check('no sideways scroll at 390 px', await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth))
  check('no script errors', errors.length === 0, errors.join('; '))
} finally {
  await browser.close()
  server.close()
  fs.rmSync(TEMP, { recursive: true, force: true })
}
console.log(bad ? `${bad} FAILED` : 'all ok')
process.exit(bad ? 1 : 0)
