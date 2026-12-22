import type { GraphAvailability, GraphName } from '../types'
import { tr } from '../i18n'
export default function GraphConfigurationSelect({value,onChange,availability}:{value?:GraphName|null;onChange:(name:GraphName|null)=>void;availability?:GraphAvailability}){
 return <label className="configuration-select">{tr('Конфигурация графа','Graph configuration')}<select aria-label={tr('Конфигурация графа пререквизитов','Prerequisite graph configuration')} value={value??''} onChange={e=>onChange((e.target.value||null) as GraphName|null)}><option value="">{tr('Legacy · текущий граф версии','Legacy · current graph of the version')}</option>{(['G1','G2','G3'] as const).map((g,i)=><option key={g} value={g} disabled={!availability?.available}>{g} · {[tr('Original · все 51','Original · all 51'),'Strict · Required 14','Extended · Required + Recommended 50'][i]}</option>)}</select>{availability?.available===false&&<small>{availability.reason}</small>}</label>
}
