// @vitest-environment node
import { existsSync, readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { webcrypto } from 'node:crypto'
import { expect, it, vi } from 'vitest'
import { BrowserEngine } from '../src/publication/engine'
import { sequenceTransition, sequenceExport, evaluatePlan, orderTasks } from '../src/publication/experiment4'
import type { Published, Wire } from '../src/publication/model'
vi.stubGlobal('crypto',webcrypto)
const data=JSON.parse(readFileSync(new URL('../public/data/published.json',import.meta.url),'utf8')) as Published,path=new URL('../.parity/reference4.json.gz',import.meta.url),present=existsSync(path)
if(process.env.PAGES_PARITY==='1'&&!present)throw Error('Generate --experiment4-references first')
const reference=present?JSON.parse(gunzipSync(readFileSync(path)).toString()):null,engine=new BrowserEngine(data)
function same(actual:any,expected:any,path='root'){
 if(typeof expected==='number'){if(Math.abs(actual-expected)>1e-10+1e-10*Math.abs(expected)||!Number.isFinite(actual))throw Error(`${path}: ${actual} != ${expected}`);return}
 if(expected===null||typeof expected!=='object'){if(actual!==expected)throw Error(`${path}: ${JSON.stringify(actual)} != ${JSON.stringify(expected)}`);return}
 if(Array.isArray(expected)){if(actual.length!==expected.length)throw Error(`${path}: length ${actual.length} != ${expected.length}`);expected.forEach((v,i)=>same(actual[i],v,`${path}[${i}]`));return}
 for(const key of Object.keys(expected))if(!['structure_id'].includes(key))same(actual[key],expected[key],path+'.'+key)
}
let run:Wire
it.skipIf(!present)('matches all 48 E4 scenarios, 182 transitions and 69888 plan comparisons with Python',async()=>{
 run=await engine.experiment4({version_id:data.dataset.id,mode:'protocol'})
 same(run.structures,reference.protocol.structures);same(run.scenarios,reference.protocol.scenarios)
 expect(run.structure_count).toBe(2184);expect(run.comparison_count).toBe(69888)
 for(const c of reference.cases){const pair=await engine.experiment4(c.parameters);same(pair.structures,c.payload.structures)}
},180000)
it.skipIf(!present)('matches adversarial level, tie, empty, transitively shared and mastered-prerequisite cases',()=>{
 for(const u of reference.units){const p=u.input,requirements=[...Object.entries(p.source).map(([skill_id,required_level])=>({profile_id:'s',skill_id,group_id:null,required_level})),...Object.entries(p.target).map(([skill_id,required_level])=>({profile_id:'t',skill_id,group_id:null,required_level}))],edges=p.edges.map(([from_skill,to_skill]:string[])=>({from_skill,to_skill})),synthetic={dataset:{id:'test'},model_summation:data.model_summation,profiles:[{id:'s',role:'s'},{id:'t',role:'t'}],graph:{nodes:p.skills.map((id:string)=>({id})),edges:p.edges.map(([source,target]:string[])=>({source,target}))},configurations:{G1:{name:'G1',edges}},requirements,weights:Object.entries(p.weights).map(([skill_id,weight])=>({source:'skill_weights_by_role_final_v2.csv',role:'t',skill_id,weight}))} as Published
 const actual=sequenceTransition(synthetic,synthetic.configurations.G1,'s','t',p.tau,p.lambda_,p.weight_source??'skill_weights_by_role_final_v2.csv',p.unknown_source_level)
 for(const key of Object.keys(u.result))same(actual[key],u.result[key])
 }
})
it('does not assign zero to a method name when a needed upgrade is absent',()=>{
 const tasks=[{skill_id:'b',initial_level:0,final_level:2,delta:2,direct_deficit:2,additional_deficit:0,weight:1}],initial={a:0,b:0},edges=[['a','b']]
 const order=orderTasks(tasks,edges,initial,2,'M3'),plan=evaluatePlan(tasks,tasks,edges,initial,{b:2},2,order)
 expect(plan.metrics.prerequisite_violations).toBe(1);expect(plan.metrics.completion_coverage).toBe(0)
})
it.skipIf(!present)('exports every scenario with algorithm, tau/lambda, version and unknown policy',async()=>{
 run??=await engine.experiment4({version_id:data.dataset.id,mode:'protocol'})
 for(const [name,count] of [['comparisons',69888],['summary',384],['similarity',26208]] as const){const file=sequenceExport(run,`experiment4-${name}.csv`);expect(file.body.split('\r\n').length-1).toBe(count);expect(file.body).toContain(run.provenance.run_id);expect(file.body).toContain(data.source_data_hash)}
 expect(JSON.parse(sequenceExport(run,'experiment4-results.json').body).structures.length).toBe(2184)
},120000)

it('uses the same public dispatch and download contract without a server',async()=>{
 const {PublicSession}=await import('../src/publication/session')
 const session=new PublicSession(data),pair=await session.request('/experiments/experiment4',{version_id:data.dataset.id,mode:'pair',source_profile:'backend:junior',target_profile:'fullstack:middle'})
 const file=await session.request(`/experiments/experiment4/${pair.provenance.run_id}/exports/experiment4-comparisons.csv`)
 expect(file.body.split('\r\n').length-1).toBe(8);expect(file.body).toContain(pair.provenance.run_id)
 expect((await session.request('/runs')).some((r:Wire)=>r.kind==='experiment4')).toBe(true)
})
