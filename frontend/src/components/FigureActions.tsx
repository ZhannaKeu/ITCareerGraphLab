import { useEffect, useState } from 'react'
import type { RefObject } from 'react'
import { figureSVG, saveSVG } from '../lib/export'
import type { ExportMeta } from '../lib/export'
import { tr } from '../i18n'
export default function FigureActions({target,name,meta}:{target:RefObject<HTMLDivElement|null>;name:string;meta:ExportMeta}){
 const [error,setError]=useState('');const [busy,setBusy]=useState(false);const [available,setAvailable]=useState(false)
 useEffect(()=>{const element=target.current;if(!element)return;const update=()=>{const svg=element.querySelector('svg.recharts-surface, svg[data-export-figure]');setAvailable(!!svg&&svg.getAttribute('data-export-empty')!=='true')};update();const observer=new MutationObserver(update);observer.observe(element,{childList:true,subtree:true,attributes:true,attributeFilter:['data-export-empty']});return ()=>observer.disconnect()},[target])
 async function save(format:'svg'|'png'){setError('');setBusy(true);try{if(!target.current)throw new Error(tr('График недоступен','Chart unavailable'));await saveSVG(figureSVG(target.current,{...meta,figure_title:meta.figure_title??name}),name,format)}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 return <div className="figure-actions"><button disabled={busy||!available} title={available?tr('Экспорт рассчитанных значений','Export computed values'):tr('Нет рассчитанного графика для экспорта','No computed chart to export')} onClick={()=>save('svg')} aria-label={`${tr('Экспорт','Export')} ${name} SVG`}>SVG ↓</button><button disabled={busy||!available} title={available?tr('Экспорт рассчитанных значений','Export computed values'):tr('Нет рассчитанного графика для экспорта','No computed chart to export')} onClick={()=>save('png')} aria-label={`${tr('Экспорт','Export')} ${name} PNG`}>PNG ↓</button>{error&&<span role="alert">{error}</span>}</div>
}
