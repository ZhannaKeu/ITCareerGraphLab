import type { DataProvenance } from '../types'
import { tr, useLang } from '../i18n'

// Display-only wording for the dataset owner's disclosure (backend/app/services/origins.py).
// The stored text is part of every record's provenance and of record_hash, so it is never
// rewritten; it is only shown in a readable, single-language form. A localized wording is used
// only while the stored text still matches `source`; otherwise the stored text is shown as is.
type Wording = {source:string;ru:string;en:string}
export const WORDING:Record<string,Wording> = {
 statement:{source:'Большая часть датасетов подготовлена с помощью ИИ и пока не прошла экспертную верификацию.',
  ru:'Большая часть датасетов подготовлена с помощью ИИ и пока не прошла экспертную верификацию.',
  en:'Most of the datasets were prepared with the help of AI and have not yet passed expert verification.'},
 weights:{source:'Role skill weights вычислены Python в Google Colab. Некоторые веса ML-библиотек основаны на источниках, найденных ИИ; точные ссылки и перечень затронутых строк пока не предоставлены.',
  ru:'Веса навыков для ролей вычислены на Python в Google Colab. Некоторые веса ML-библиотек основаны на источниках, найденных ИИ; точные ссылки и перечень затронутых строк пока не предоставлены.',
  en:'Role skill weights were computed with Python in Google Colab. Some weights for ML libraries are based on sources found by AI; exact references and the list of affected rows have not been provided yet.'},
 curriculum:{source:'Названия дисциплин перенесены из реального учебного плана по сообщению владельца. Сам документ и реквизиты источника пока не представлены; это не подтверждает course-skill mappings.',
  ru:'Названия дисциплин перенесены из реального учебного плана по сообщению владельца. Сам документ и реквизиты источника пока не представлены; это не подтверждает связи дисциплин с навыками.',
  en:'Course names were taken from a real curriculum, as reported by the owner. The document itself and its source details have not been provided yet; this does not confirm the course–skill links.'},
 requirements:{source:'Junior/Middle requirements предварительно сформированы ИИ.',
  ru:'Требования к навыкам для уровней Junior и Middle предварительно сформированы ИИ.',
  en:'Skill requirements for the Junior and Middle levels were drafted by AI.'},
 prerequisites:{source:'Prerequisite relationships предварительно сформированы ИИ.',
  ru:'Связи-пререквизиты между навыками предварительно сформированы ИИ.',
  en:'Prerequisite links between skills were drafted by AI.'},
 course_mappings:{source:'Course-skill mappings предварительно сформированы ИИ.',
  ru:'Связи дисциплин с навыками предварительно сформированы ИИ.',
  en:'Course–skill links were drafted by AI.'},
 other:{source:'Происхождение остальных записей на уровне строки не установлено.',
  ru:'Происхождение остальных записей на уровне строки не установлено.',
  en:'The origin of the remaining records has not been established at row level.'},
 interpretation:{source:'Показатели — результаты модели на выбранных данных и допущениях, не фактическая сложность, время обучения или доказательство качества рекомендаций.',
  ru:'Показатели — результаты модели на выбранных данных и допущениях, а не фактическая сложность, время обучения или доказательство качества рекомендаций.',
  en:'Scores are model outputs on the chosen data and assumptions, not actual difficulty, learning time or proof of recommendation quality.'},
 verification_policy:{source:'Каждая исходная запись Unverified. Expert Verified / Source Verified — явные заявления рецензента с сохранёнными именем и основанием; автоматической проверки полномочий или достоверности нет.',
  ru:'Каждая исходная запись имеет статус Unverified. Статусы Expert Verified и Source Verified — явные заявления рецензента с сохранёнными именем и основанием; полномочия и достоверность автоматически не проверяются.',
  en:'Every source record is Unverified. Expert Verified and Source Verified are explicit reviewer statements stored with the reviewer’s name and evidence; credentials and accuracy are not checked automatically.'},
}
const ORIGIN_KEYS=['weights','curriculum','requirements','prerequisites','course_mappings','other']
const READING_KEYS=['interpretation','verification_policy']
const SERVICE_KEYS=['statement','protocol','declared_by','independently_verified']
const ENTITY_LABELS:Record<string,[string,string]> = {
 requirement:['Требования','Requirements'],prerequisite:['Пререквизиты','Prerequisites'],weight:['Веса навыков','Skill weights'],
 skill:['Навыки','Skills'],group:['Группы','Groups'],membership:['Состав групп','Group membership'],level:['Уровни','Levels'],
 profile:['Профили','Profiles'],course_skill:['Дисциплины ↔ навыки','Course–skill links'],dependency_count:['Число зависимостей','Dependency counts'],
 survey_mapping:['Соответствия опроса','Survey mappings'],source_row:['Исходные строки CSV','Source CSV rows'],
}

// Localized wording of a stored disclosure text, wherever it appears (card or record origin).
export function localizeDisclosure(text:string):string{
 const wording=Object.values(WORDING).find(w=>w.source===text)
 return wording?tr(wording.ru,wording.en):text
}

export function disclosureText(key:string,value:unknown):string{
 const text=typeof value==='string'?value:JSON.stringify(value)
 const wording=WORDING[key]
 return wording&&wording.source===text?tr(wording.ru,wording.en):text
}

export default function ProvenanceCard({provenance}:{provenance:DataProvenance}){
 useLang()
 const disclosure=provenance.disclosure??{}
 const present=(keys:string[])=>keys.filter(k=>k in disclosure)
 const extra=Object.keys(disclosure).filter(k=>![...ORIGIN_KEYS,...READING_KEYS,...SERVICE_KEYS].includes(k))
 const counts=Object.entries(provenance.verification_counts??{}).map(([entity,byStatus])=>{
  const total=Object.values(byStatus).reduce((s,n)=>s+(n??0),0)
  return {entity,total,verified:total-(byStatus.Unverified??0)}
 })
 const total=counts.reduce((s,c)=>s+c.total,0),verified=counts.reduce((s,c)=>s+c.verified,0)
 const label=(entity:string)=>ENTITY_LABELS[entity]?tr(...ENTITY_LABELS[entity]):entity
 return <div className="provenance-card">
  <div className="provenance-lead">
   <div className="provenance-badges">
    {disclosure.independently_verified===false&&<span className="pill amber">{tr('Независимо не проверено','Not independently verified')}</span>}
    <span className="pill blue">{provenance.kind==='corrected'?tr('Скорректированный снимок','Revised snapshot'):tr('Исходный снимок','Original snapshot')}</span>
   </div>
   {'statement' in disclosure&&<p className="provenance-statement">{disclosureText('statement',disclosure.statement)}</p>}
   {disclosure.declared_by!==undefined&&<p className="muted">{tr('Сведения заявлены владельцем набора данных; заявление само по себе не является проверкой.','Declared by the dataset owner; the declaration by itself is not verification.')}</p>}
  </div>
  <div className="provenance-columns">
   <div><h4>{tr('Как получены данные','How the data were obtained')}</h4><ul>{[...present(ORIGIN_KEYS),...extra].map(k=><li key={k}>{disclosureText(k,disclosure[k])}</li>)}</ul></div>
   <div><h4>{tr('Как читать результаты','How to read the results')}</h4><ul>{present(READING_KEYS).map(k=><li key={k}>{disclosureText(k,disclosure[k])}</li>)}</ul></div>
  </div>
  {counts.length>0&&<div className="provenance-counts">
   <h4>{tr('Проверено записей','Records verified')}: <b>{verified}</b> {tr('из','of')} {total}</h4>
   <div className="provenance-count-grid">{counts.map(c=><div key={c.entity}><span>{label(c.entity)}</span><strong>{c.verified} / {c.total}</strong></div>)}</div>
  </div>}
  <details className="provenance-details"><summary>{tr('Технические подробности','Technical details')}</summary>
   <dl>
    {[['protocol',disclosure.protocol],['declared_by',disclosure.declared_by],['independently_verified',disclosure.independently_verified],['author',provenance.author],['reason',provenance.reason],['kind',provenance.kind],['parent_id',provenance.parent_id],['root_id',provenance.root_id],['record_hash',provenance.record_hash]].filter(([,v])=>v!==undefined).map(([k,v])=><div key={String(k)}><dt>{String(k)}</dt><dd><code>{String(v)}</code></dd></div>)}
   </dl>
   <p className="muted">{tr('Полная исходная запись, без изменений и переводов, — в файле «JSON provenance».','The full original record, unchanged and untranslated, is in the “JSON provenance” file.')}</p>
  </details>
 </div>
}
