// @vitest-environment node
import { existsSync, readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { webcrypto } from 'node:crypto'
import { expect, it, vi } from 'vitest'
import { buildPublicationReport, publicationExport, aggregatePublication, auditPublication, validatePopulation } from '../src/publication/experiment4Publication'
import { PublicSession } from '../src/publication/session'
import type { Published, Wire } from '../src/publication/model'
vi.stubGlobal('crypto',webcrypto)
const path=new URL('../.parity/publication-reference.json.gz',import.meta.url),present=existsSync(path)
if(process.env.PAGES_PARITY==='1'&&!present)throw Error('Run python scripts/finalize_experiment4.py --reference-only first')
const load=(name:string)=>JSON.parse(gunzipSync(readFileSync(new URL('../.parity/'+name,import.meta.url))).toString())
const payload=present?load('reference4.json.gz').protocol:null,expected=present?load('publication-reference.json.gz'):null
function same(actual:any,reference:any,path='root'){
 if(typeof reference==='number'){expect(typeof actual,path).toBe('number');expect(Math.abs(actual-reference),path).toBeLessThanOrEqual(1e-10+1e-10*Math.abs(reference));return}
 if(reference===null||typeof reference!=='object'){expect(actual,path).toEqual(reference);return}
 if(Array.isArray(reference)){expect(actual.length,path).toBe(reference.length);reference.forEach((v,i)=>same(actual[i],v,`${path}[${i}]`));return}
 expect(Object.keys(actual).sort(),path).toEqual(Object.keys(reference).sort());for(const key of Object.keys(reference))same(actual[key],reference[key],path+'.'+key)
}
it.skipIf(!present)('matches Python for all 2184 structures, 192 summaries, positive strata, similarities and invariant replay',async()=>{
 const before=JSON.stringify(payload),report=await buildPublicationReport(payload)
 same(report,expected);expect(JSON.stringify(payload)).toBe(before)
 expect(report.invariants.passed).toBe(true);expect(report.invariants.execution_plans_checked).toBe(17472)
 for(const [name,count] of [['summary',192],['transitions',17472],['b3-m3',48],['b3-m3-transitions',4368]] as const){const file=await publicationExport(payload,`e4-publication-${name}.csv`,report);expect(file.body.split('\r\n').length-1).toBe(count);expect(file.body).toContain(payload.provenance.run_id);expect(file.body).toContain(payload.provenance.source_data_hash)}
 expect(JSON.parse((await publicationExport(payload,'experiment4-results.json',report)).body)).toEqual(payload)
 expect(JSON.parse((await publicationExport(payload,'e4-publication-report.json',report)).body)).toEqual(report)
},120000)
it('keeps empty denominators undefined, never zero coverage or invented similarity',()=>{
 const empty=aggregatePublication([]);expect(empty.mean_completion_coverage).toBeNull();expect(empty.defined_completion_coverage).toBe(0);expect(empty.fraction_zero_violations).toBeNull()
})
it.skipIf(!present)('rejects incomplete populations and detects rather than repairs corrupted metrics',()=>{
 expect(()=>validatePopulation({...payload,structures:payload.structures.slice(0,182)})).toThrow()
 const s=structuredClone(payload.structures[0]);s.comparisons.A.plans.B1.metrics.completion_coverage=-1
 const audit=auditPublication({...payload,structures:[s]});expect(audit.passed).toBe(false);expect(s.comparisons.A.plans.B1.metrics.completion_coverage).toBe(-1)
})
it.skipIf(!present)('public transport caches the same derived report without calculating an experiment',async()=>{
 const data=JSON.parse(readFileSync(new URL('../public/data/published.json',import.meta.url),'utf8')) as Published,session=new PublicSession(data),id=payload.provenance.run_id
 session.engine.runs.set(id,payload)
 const calculate=vi.spyOn(session.engine,'experiment4').mockRejectedValue(Error('Must not calculate'))
 const path=`/experiments/experiment4/${id}/publication`,first=await session.request(path),second=await session.request(path)
 expect(second).toBe(first);expect(calculate).not.toHaveBeenCalled()
 const file=await session.request(path+'/exports/e4-publication-summary.csv');expect(file.body.split('\r\n').length-1).toBe(192)
 same(first,expected)
},60000)
