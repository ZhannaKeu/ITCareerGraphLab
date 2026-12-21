import type { ComponentProps, KeyboardEvent } from 'react'
import type { Params } from '../types'
import Experiments from '../pages/Experiments'
import ResearchResults from '../pages/ResearchResults'
import RelationImpact from '../pages/RelationImpact'
import Experiment2 from '../pages/Experiment2'
import Experiment3 from '../pages/Experiment3'
import Experiment4 from '../pages/Experiment4'
import { useExperimentState } from './state'
const catalog=[
 {id:'e1',number:1,title:'Prerequisite Relation Types',description:'G1/G2/G3, модели M1/M2/M3 и влияние типов prerequisite-связей.'},
 {id:'e2',number:2,title:'Parameter Sensitivity Analysis',description:'Чувствительность M3 и ранжирования к τ и λ.'},
 {id:'e3',number:3,title:'Data Robustness',description:'Независимые исследования неизвестных уровней, весов и отдельных связей.'},
 {id:'e4',number:4,title:'Learning Sequence Evaluation',description:'Comparison A/B, B1/B2/B3/M3 и формальная проверка задач повышения навыков.'},
] as const
type Props=ComponentProps<typeof Experiments>&{view:'setup'|'results';onNavigate:(page:string)=>void;onPair:(source:string,target:string,experiment?:Params)=>void}
export default function ExperimentWorkspace({view,onNavigate,onPair,...base}:Props){
 const [active,setActive]=useExperimentState('workspace','active','e1')
 const item=catalog.find(item=>item.id===active)??catalog[0]
 function keyboard(event:KeyboardEvent<HTMLButtonElement>,index:number){
  const next=event.key==='ArrowRight'?(index+1)%4:event.key==='ArrowLeft'?(index+3)%4:event.key==='Home'?0:event.key==='End'?3:null
  if(next===null)return;event.preventDefault();setActive(catalog[next].id)
  const tabs=event.currentTarget.parentElement?.querySelectorAll<HTMLButtonElement>('[role="tab"]');tabs?.[next].focus()
 }
 return <section className="experiment-workspace" aria-label="Общая рабочая область экспериментов">
  <div className="experiment-tabs" role="tablist" aria-label="Эксперименты E1–E4">{catalog.map((entry,i)=><button key={entry.id} id={`experiment-tab-${entry.id}`} role="tab" aria-label={`Experiment ${entry.number}`} aria-selected={item.id===entry.id} aria-controls="experiment-active-panel" tabIndex={item.id===entry.id?0:-1} onClick={()=>setActive(entry.id)} onKeyDown={event=>keyboard(event,i)}><strong>E{entry.number}</strong><span>{entry.title}</span></button>)}</div>
  <header className="experiment-workspace-heading"><div><p>{view==='setup'?'Настройка и запуск':'Результаты и экспорт'}</p><h2>Experiment {item.number} — {item.title}</h2><p>{item.description}</p></div><button className="secondary-button" onClick={()=>onNavigate(view==='setup'?'results':'experiments')}>{view==='setup'?`Перейти к результатам E${item.number}`:`Настроить E${item.number}`}</button></header>
  <p className="experiment-shared-note">Один запуск для обеих страниц. Навигация не пересчитывает эксперимент. Параметры и результаты разделены по версии данных и остаются в памяти текущей вкладки.</p>
  <div id="experiment-active-panel" role="tabpanel" aria-labelledby={`experiment-tab-${item.id}`}>
   {item.id==='e1'&&<>
    <RelationImpact params={base.params} profiles={base.profiles} view={view}/>
    <details className="experiment-controls" open={view==='setup'}><summary>Базовые модели и ручные интервенции M1/M2/M3</summary><Experiments {...base} onResults={()=>onNavigate('results')}/></details>
    <details className="experiment-controls" open={view==='results'}><summary>Дополнительный массовый протокол M1/M2/M3</summary><ResearchResults params={base.params} profiles={base.profiles} onPair={onPair} view={view}/></details>
   </>}
   {item.id==='e2'&&<Experiment2 versionId={base.params.version_id} view={view}/>}
   {item.id==='e3'&&<Experiment3 versionId={base.params.version_id} view={view}/>}
   {item.id==='e4'&&<Experiment4 versionId={base.params.version_id} profiles={base.profiles} view={view}/>}
  </div>
 </section>
}
