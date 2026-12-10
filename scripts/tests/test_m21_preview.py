#!/usr/bin/env python3
"""Run from the Sendix root. Optional --browser uses Playwright and a running Vite server."""
import argparse
from pathlib import Path
import shutil
from urllib.parse import urlsplit

def check(ok, name):
    if not ok:
        raise SystemExit('FAIL: ' + name)
    print('PASS: ' + name, flush=True)

def source_tests():
    src = Path('frontend/src')
    app, api, ui, css = [(src / name).read_text(encoding='utf-8') for name in
                         ('App.tsx','api.ts','ReceivedImage.tsx','ReceivedImage.css')]
    inbox = app.split('className="surface inbox">')[-1].split('</section>')[0]
    check(app.count('<LocalFile ') == 2 and '<ReceivedImage ' in inbox, 'shared sender and receiver previews')
    check('download(attachment)' in inbox and 'downloadAll()' in inbox, 'individual and ZIP actions')
    check("['image/jpeg', 'image/png', 'image/webp'].includes(file.mediaType)" in api, 'supported images')
    check('await checked(`/transfers/${id}/files/${file.id}`, { signal })' in api, 'same-session file request')
    check(all(k in ui for k in ['onPointerEnter','onPointerLeave','onFocus','Escape','onClick','onBlur']), 'mouse, keyboard and touch controls')
    check('controller.abort()' in ui and 'URL.revokeObjectURL' in ui, 'preview cleanup')
    check('object-fit: contain' in css and 'pointer-events: none' in css, 'uncropped, non-blocking preview')

def api_tests():
    # Run the project's real TypeScript helper against a mock fetch. No network or database needed.
    import subprocess
    subprocess.run(['node','-e',r"""
const ts = require('typescript'), fs = require('node:fs'), assert = require('node:assert/strict')
const compiled = ts.transpileModule(fs.readFileSync('src/api.ts','utf8'), {
  compilerOptions: {module:ts.ModuleKind.CommonJS, target:ts.ScriptTarget.ES2022, esModuleInterop:true}
})
const api = {}
new Function('require','exports',compiled.outputText)(require,api)
async function run(){
  let requests = 0
  const controller = new AbortController()
  for (const [type,path] of [['image/jpeg','../scripts/tests/fixtures/sample.jpg'],
      ['image/webp','../scripts/tests/fixtures/sample.webp'],['image/png','../.github/sendix_logo_readme.png']]){
    const bytes = fs.readFileSync(path)
    global.fetch = async (url,options)=>{
      requests++
      assert.equal(url,'/api/transfers/demo/files/item')
      assert.equal(options.credentials,'same-origin')
      assert.equal(options.signal,controller.signal)
      return new Response(bytes,{headers:{'Content-Type':'application/octet-stream'}})
    }
    const blob = await api.fetchPreview('demo',{id:'item',mediaType:type},controller.signal)
    assert.equal(blob.type,type)
    assert.deepEqual(Buffer.from(await blob.arrayBuffer()),bytes)
    console.log('PASS: exact bytes and MIME '+type)
  }
  for(const mediaType of ['text/plain','application/pdf','image/svg+xml']){
    await assert.rejects(api.fetchPreview('demo',{id:'item',mediaType},controller.signal),/Unsupported/)
  }
  assert.equal(requests,3)
  global.fetch = async ()=>new Response('{}',{status:410})
  await assert.rejects(api.fetchPreview('demo',{id:'item',mediaType:'image/png'},controller.signal),
    error=>error.status===410)
  console.log('PASS: unsupported files skipped and expired transfers rejected')
}
run().catch(e=>{console.error(e);process.exitCode=1})
"""], cwd='frontend', check=True)

def browser_tests(url):
    from playwright.sync_api import sync_playwright
    fixtures = Path('scripts/tests/fixtures')
    samples = [('a.jpg','image/jpeg',fixtures/'sample.jpg'),
               ('b.webp','image/webp',fixtures/'sample.webp'),
               ('c.png','image/png',Path('.github/sendix_logo_readme.png')),
               ('d.txt','text/plain',None),('e.pdf','application/pdf',None),
               ('missing.jpeg','image/jpeg',None)]
    files = [dict(id=str(i),filename=name,mediaType=mime,sizeBytes=path.stat().st_size if path else 100)
             for i,(name,mime,path) in enumerate(samples)]
    hits = []
    def mock(route):
        path = urlsplit(route.request.url).path
        if '/files/' in path:
            index = int(path.split('/')[-1])
            hits.append(index)
            sample = samples[index][2]
            if sample:
                return route.fulfill(body=sample.read_bytes(), content_type='application/octet-stream',
                                     headers={'Content-Disposition':'attachment'})
            return route.fulfill(status=410, json={})
        data = {'transferId':'demo','id':'demo','status':'AVAILABLE','items':[],
                'senderConfirmed':True,'receiverConfirmed':True,'sender':None,'receiver':None}
        route.fulfill(json=files if path.endswith('/files') else data)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=None if Path(p.chromium.executable_path).exists() else shutil.which('chromium') or shutil.which('google-chrome'))
        for touch in [False,True]:
            hits.clear()
            page = browser.new_page(has_touch=touch, viewport={'width':360 if touch else 1200,'height':800})
            page.set_default_timeout(6000)
            page.route('https://**',lambda route: route.abort())
            page.route('**/api/**',mock)
            page.goto(url)
            page.locator('button.choice').last.click()
            page.get_by_role('button', name='Use pattern', exact=True).click()
            for dot in ['A1','A2','A3','B2','C1','C2']:
                page.locator('[aria-label="Dot '+dot+'"]').press('Enter')
            page.locator('.patternPanel button[type=submit]').click()
            triggers = page.locator('.imageTrigger')
            triggers.first.wait_for()
            page.wait_for_timeout(250)
            check(triggers.count()==4 and not hits, 'images only, no prefetch')
            pop = page.locator('.imagePopover')
            def visible(name):
                page.locator('.imagePopover img[alt="'+name+'"]').wait_for()
                page.wait_for_function('document.querySelector(".imagePopover img")?.naturalWidth > 0')
                box = pop.bounding_box()
                check(box['x']>=0 and box['x']+box['width']<=page.viewport_size['width'] and
                      box['y']>=0 and box['y']+box['height']<=800, 'visible preview '+name)
            if touch:
                triggers.first.tap()
                visible('a.jpg')
                triggers.first.tap()
                pop.wait_for(state='hidden')
                triggers.nth(1).tap()
                visible('b.webp')
                page.touchscreen.tap(4,4)
                pop.wait_for(state='hidden')
                check(hits==[0,1], 'touch toggle and outside dismissal')
            else:
                for i in range(3):
                    target = triggers.nth(i).locator('svg' if i==0 else 'span')
                    target.scroll_into_view_if_needed()
                    bounds = target.bounding_box()
                    page.mouse.move(bounds['x']+bounds['width']/2, bounds['y']+bounds['height']/2)
                    visible(samples[i][0])
                    page.mouse.move(2,2)
                    pop.wait_for(state='hidden')
                page.locator('.fileRow .outlineButton').first.focus()
                page.keyboard.press('Shift+Tab')
                visible('a.jpg')
                page.keyboard.press('Escape')
                pop.wait_for(state='hidden')
                check(hits==[0,1,2], 'keyboard dismissal and cached bytes')
                triggers.last.hover()
                page.get_by_text('Preview unavailable',exact=True).wait_for()
                with page.expect_download() as download:
                    page.locator('.fileRow .outlineButton').first.click()
                check(Path(download.value.path()).read_bytes()==samples[0][2].read_bytes(), 'download intact after preview error')
            page.close()
        browser.close()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser',action='store_true')
    parser.add_argument('--url',default='http://127.0.0.1:5173')
    args = parser.parse_args()
    source_tests()
    api_tests()
    if args.browser:
        browser_tests(args.url)
