const fs=require('fs'), assert=require('node:assert/strict')
const local=require('module').createRequire(process.cwd()+'/package.json')
const ts=local('typescript')
const real=local('react/jsx-runtime')
const code=ts.transpileModule(fs.readFileSync('src/QrPairing.tsx','utf8'),{compilerOptions:{jsx:ts.JsxEmit.ReactJSX,target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.CommonJS,esModuleInterop:true}}).outputText
async function run(mode){
 const result=[],states=[],refs=[],timers=new Map()
 let now=0,idx=0,stops=0,tick,unmount
 const api={useEffectEvent:f=>f,useEffect:fn=>{unmount=fn},useRef:()=>{let ref={};refs.push(ref);return ref},useState:i=>{let n=states.length;states.push(i);return [i,s=>states[n]=s]}}
 const jsqr=()=>({data: mode==='foreign'?'https://example.org/':'sendix:v1:'+'x'.repeat(43)})
 const win={isSecureContext:mode!=="http",setTimeout(f){timers.set(++idx,f);return idx},clearTimeout(n){timers.delete(n)},setInterval(f){tick=f;return 1},clearInterval(){},addEventListener(){},removeEventListener(){}}
 const doc={createElement(){return {getContext:()=>({drawImage(){},getImageData(){return {data:[],width:4,height:4}}})}}}
 const nav={mediaDevices:{async getUserMedia(){if(mode==='blocked') throw Error();return {getTracks:()=>[{stop(){stops++}}]}}}}
 let exp={}
 new Function('require','exports','window','document','navigator','Date',code)(
 n=>({'react':api,'react/jsx-runtime':real,'./scanResume':{scanEnd:()=>0},'./qrText':{qrText:{en:{}}},'jsqr':jsqr}[n]||{}),exp,win,doc,nav,{now:()=>now})
 exp.Scanner({language:'en',watch:()=>null,onTimeout:()=>result.push('timeout'),onTicket:t=>result.push(t)})
 refs[0].current={readyState:3,videoWidth:4,videoHeight:4,async play(){}}
 refs[1].current={addEventListener(){},removeEventListener(){}}
 refs[2].current={addEventListener(){},removeEventListener(){}}
 const cleanup=unmount()
 const pending=timers.get(1)?.()
 if(mode==='late')cleanup()
 await pending
 await new Promise(r=>setImmediate(r))
 if(mode==='blocked'||mode==='http')assert.equal(states[1],true)
 if(mode==='http'){
   assert.equal(timers.size,0)
   assert.equal(result.length,0)
   now=60000; tick()
   assert.deepEqual(result,['timeout'])
 }
 if(mode==='valid')assert.deepEqual(result,['x'.repeat(43)])
 if(mode==='foreign'||mode==='blocked'){
   assert.deepEqual(result,[]); now=60000;tick();assert.deepEqual(result,['timeout'])
 }
 if(mode==='late')assert.deepEqual(result,[])
 cleanup()
 assert.equal(stops,(mode==='blocked'||mode==='http')?0:1)
 console.log('PASS: mocked scanner '+mode)
}
;(async()=>{for(let mode of ['valid','foreign','late','blocked','http'])await run(mode)})()
