// Run from the repository root with node scripts/tests/test_m23.cjs
const fs = require('node:fs')
const assert = require('node:assert/strict')
const local = require('node:module').createRequire(process.cwd() + '/frontend/package.json')
const ts = local('typescript')
const read = path => fs.readFileSync('frontend/src/' + path, 'utf8')
function load(file, mocks = {}) {
  const output = ts.transpileModule(read(file), {compilerOptions: {
    module:ts.ModuleKind.CommonJS, target:ts.ScriptTarget.ES2022,
    jsx:ts.JsxEmit.ReactJSX, esModuleInterop:true
  }}).outputText
  const values = {}
  new Function('exports', ...Object.keys(mocks),output)(values,...Object.values(mocks))
  return values
}
const {newDraft, changeCode, chooseLanguage, resolveTitle, toSubmission, identify}=load('snippetTitles.ts')
const cases = {
  java:'public class Main { public static void main(String[] a){ System.out.println(42); }}',
  javascript:'const plus = (a, b) => a + b',
  typescript:'export interface Person { name: string; }',
  python:'def print_me(x):\n    print(x)',
  bash:'#!/usr/bin/env bash\nset -e',
  css:'.fileRow { display: flex; }',
  html:'<div>Sendix</div>',
  json:'{"test":true}',
  sql:'SELECT name FROM users;',
  text:'some ordinary text, with no obvious syntax',
}
for (const [lang, content] of Object.entries(cases)) {
  const draft=changeCode(newDraft(3),content,100)
  assert.equal(draft.title,'script-3')
  assert.equal(resolveTitle(draft,5099).title,'script-3')
  const next=resolveTitle(draft,5100)
  assert.equal(next.language,lang)
  assert.equal(next.title,(lang==='text'?'':lang+'-')+'script-3')
  assert.deepEqual(toSubmission(draft),{title:next.title,language:lang,code:content})
}
console.log('PASS: nine language suggestions, unknown input, title timing and upload schema')
const original=changeCode(newDraft(1),cases.java,0)
const changed=changeCode(original,cases.python,4999)
assert.equal(resolveTitle(changed,5000).title,'script-1')
assert.equal(resolveTitle(changed,9999).title,'python-script-1')
assert.equal(resolveTitle({...original,customTitle:true,title:'Demo'},5010).title,'Demo')
assert.equal(resolveTitle(chooseLanguage(original,'bash'),5010).language,'bash')
assert.equal(identify('Please review my Java code.'),'text')
assert.equal(changeCode(newDraft(2),'',0).due,0)
console.log('PASS: inactivity resets, manual edits, independent numbering')
let time=1200
const data=new Map()
const storage={setItem:(k,v)=>data.set(k,v),getItem:k=>data.get(k),removeItem:k=>data.delete(k)}
const resume=load('scanResume.ts',{sessionStorage:storage,Date:{now:()=>time}})
assert.equal(resume.previousScan(),null)
resume.rememberScan(61200)
time=60000
assert.equal(resume.previousScan(),'active')
assert.deepEqual([...data.values()],['61200'])
time=61200
assert.equal(resume.previousScan(),'expired')
resume.rememberScan(null)
assert.equal(resume.previousScan(),null)
console.log('PASS: restored scanner keeps original deadline and stores no photo or QR')
assert.match(read('App.css'),/\.autoConfirmPause \{ position:static;/)
assert.match(read('App.tsx'),/href="https:\/\/paypal\.me\/feove31"/)
assert(!read('App.tsx').includes('@gmail.com'))
assert(read('CodeSnippet.tsx').includes('titleActivity'))
console.log('PASS: review button placement, tip link and loading indicator markup')

async function photoTest(kind){
  let now=1000, cleanup, decoded=0, closed=0
  const calls=[], refs=[], winEvents={}, events={}, states=[]
  const hooks={
    useRef(){const r={}; refs.push(r);return r},
    useEffect(fn){cleanup=fn},
    useEffectEvent:f=>f,
    useState(initial){const id=states.length;states.push(initial);return [initial,n=>states[id]=n]}
  }
  const win={isSecureContext:false,setInterval:()=>1,clearInterval(){},clearTimeout(){},
    addEventListener:(e,f)=>{winEvents[e]=f},removeEventListener(){}}
  const context={drawImage(){},getImageData:()=>({data:[],width:2,height:2})}
  const ticket='a'.repeat(43)
  const jsqr=()=>({data: ++decoded===2 ? 'sendix:v1:'+ticket : ''})
  const {Scanner}=load('QrPairing.tsx',{
    require:n=>({'react':hooks,'react/jsx-runtime':local('react/jsx-runtime'),'./qrText':{qrText:{en:{}}},
      './scanResume':{scanEnd:()=>61000},'jsqr':jsqr}[n]||{}),
    window:win,document:{createElement:()=>({getContext:()=>context})},navigator:{},Date:{now:()=>now},
    createImageBitmap:async()=>({width:1600,height:2400,close(){closed++}})
  })
  Scanner({language:'en',watch:()=>null,onTicket:t=>calls.push(t),onTimeout:()=>calls.push('timeout')})
  refs[0].current={}
  for(const ref of refs.slice(1))ref.current={addEventListener:(name,f)=>{events[name]=f},removeEventListener(){}}
  const dispose=cleanup()
  winEvents.pagehide()
  assert.deepEqual(calls,[])
  now=kind==='late'?62000:45000
  winEvents.pageshow()
  await events.change({currentTarget:{files:[{}],value:'image'}})
  assert.deepEqual(calls,[kind==='late'?'timeout':ticket])
  assert.equal(closed,kind==='late'?0:1)
  dispose()
}
;(async()=>{await photoTest('ok');await photoTest('late');console.log('PASS: simulated camera picker return, crop retry and expiry')})()
