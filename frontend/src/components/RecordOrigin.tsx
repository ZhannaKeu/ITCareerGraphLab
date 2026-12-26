import { tr, useLang } from '../i18n'
import { localizeDisclosure } from './ProvenanceCard'

// Readable view of one record's stored origin (display only; the stored object is unchanged).
// Known fields get a plain-language form; anything else is still shown under "Details".
const KIND:Record<string,[string,string]> = {imported:['Импорт из CSV','Imported from CSV'],manual:['Ручная правка','Manual revision'],derived:['Вычислено','Derived']}
const TRANSFORMATION:Record<string,[string,string]> = {
 'MAX(weight_0_1) after skill_mapping':['максимум weight_0_1 после сопоставления через skill_mapping','maximum of weight_0_1 after skill_mapping'],
 'weight, Python/Colab computation as declared by owner':['weight, расчёт на Python/Colab по заявлению владельца','weight, Python/Colab computation as declared by the owner'],
}
const SHOWN=['kind','declared_origin','course_name_origin','file','rows','transformation','raw_claims']
const MAX_ROWS=6

function rowsText(rows:unknown):string{
 if(!Array.isArray(rows)||!rows.length)return ''
 const head=rows.slice(0,MAX_ROWS).join(', ')
 return rows.length>MAX_ROWS?`${head} ${tr('и ещё','and')} ${rows.length-MAX_ROWS}${tr('',' more')}`:head
}
const asText=(value:unknown)=>typeof value==='string'?value:JSON.stringify(value)

export default function RecordOrigin({origin}:{origin:Record<string,unknown>}){
 useLang()
 const kind=typeof origin.kind==='string'?origin.kind:undefined
 const rows=rowsText(origin.rows)
 const transformation=typeof origin.transformation==='string'?origin.transformation:undefined
 const claims=origin.raw_claims&&typeof origin.raw_claims==='object'?Object.entries(origin.raw_claims as Record<string,unknown>):[]
 const details=Object.entries(origin).filter(([key])=>!SHOWN.includes(key))
 return <div className="record-origin">
  {typeof origin.declared_origin==='string'&&<p>{localizeDisclosure(origin.declared_origin)}</p>}
  {typeof origin.course_name_origin==='string'&&<p>{localizeDisclosure(origin.course_name_origin)}</p>}
  <p className="record-origin-meta">
   {kind&&<span className="pill blue">{KIND[kind]?tr(...KIND[kind]):kind}</span>}
   {typeof origin.file==='string'&&<span>{tr('Файл','File')}: <code>{origin.file}</code></span>}
   {rows&&<span>{Array.isArray(origin.rows)&&origin.rows.length===1?tr('строка','row'):tr('строки','rows')}: {rows}</span>}
  </p>
  {transformation&&<p className="record-origin-meta">{tr('Преобразование','Transformation')}: {TRANSFORMATION[transformation]?tr(...TRANSFORMATION[transformation]):transformation}</p>}
  {claims.length>0&&<p className="record-origin-meta">{tr('Метки в CSV (заявления, не проверка)','CSV labels (claims, not verification)')}: {claims.map(([key,value])=><code key={key}>{key} = {asText(value)}</code>)}</p>}
  {details.length>0&&<details><summary>{tr('Подробнее','Details')}</summary><dl>{details.map(([key,value])=><div key={key}><dt>{key}</dt><dd><code>{asText(value)}</code></dd></div>)}</dl></details>}
 </div>
}
