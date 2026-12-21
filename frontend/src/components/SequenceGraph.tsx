import { useEffect, useMemo, useState } from 'react'
import { ReactFlow, Background, Controls, MarkerType, Position, useNodesState } from '@xyflow/react'
import type { Node, Edge } from '@xyflow/react'
import type { Wire } from '../publication/model'
import { graphSVG, saveSVG } from '../lib/export'
export default function SequenceGraph({structure,plan,config,tau,meta}:{structure:Wire;plan:Wire;config:Wire;tau:number;meta:Wire}){
 const [error,setError]=useState('')
 const tasks=plan.task_set==='closed'?structure.closed_tasks:structure.direct_tasks
 const initial=useMemo(()=>{
  const out:Node[]=plan.sequence.map((id:string,i:number)=>{const t=tasks.find((t:Wire)=>t.skill_id===id)!,blocked=plan.blocked_task_ids.includes(id);return {id,position:{x:i%4*250,y:Math.floor(i/4)*120},sourcePosition:Position.Right,targetPosition:Position.Left,data:{exportLabel:`${i+1}. ${id} ${t.initial_level} → ${t.final_level}`,label:<div><strong>{i+1}. {id}</strong><br/>{t.initial_level} → {t.final_level}<br/><small>{blocked?'Заблокирована':'Условия выполнены'}</small></div>,exportStroke:blocked?'#ce5d69':'#249e96'},style:{width:224,height:84,background:blocked?'#fff0f1':'#f0faf8',border:`1px solid ${blocked?'#ce5d69':'#249e96'}`,borderRadius:8,fontSize:11,padding:8}}})
  for(const id of [...new Set<string>(plan.violations.map((v:Wire)=>v.prerequisite))].filter(id=>!plan.sequence.includes(id)))out.push({id,position:{x:1020,y:out.filter(n=>!plan.sequence.includes(n.id)).length*110},data:{exportLabel:`${id} отсутствует в плане`,exportStroke:'#ce5d69',label:<div>{id}<br/>Нет задачи в плане<br/>Исходный: {structure.initial_levels[id]}</div>},sourcePosition:Position.Left,style:{width:224,height:84,background:'#fff6ee',border:'1px dashed #ce5d69',fontSize:11,padding:8}})
  return out
 },[plan,structure,tasks])
 const [nodes,setNodes,onNodesChange]=useNodesState(initial);useEffect(()=>setNodes(initial),[initial,setNodes])
 const edges:Edge[]=config.edges.filter((e:Wire)=>nodes.some(n=>n.id===e.from_skill)&&plan.sequence.includes(e.to_skill)).map((e:Wire)=>{const violated=plan.violations.some((v:Wire)=>v.prerequisite===e.from_skill&&v.dependent===e.to_skill);const color=violated?'#cf5364':'#80aaa7';return {id:e.edge_id,source:e.from_skill,target:e.to_skill,label:`level ≥ ${tau}`,markerEnd:{type:MarkerType.ArrowClosed,color},style:{stroke:color,strokeWidth:violated?3:1.5},labelStyle:{fill:color,fontSize:11},ariaLabel:`${e.from_skill} → ${e.to_skill}: ${violated?'нарушение':'условие выполнено'}`}})
 async function save(format:'svg'|'png'){try{setError('');await saveSVG(graphSVG(nodes,edges,{...meta,layout:`${meta.visualization?.method} sequence · Comparison ${meta.visualization?.comparison}`,figure_title:'Experiment 4 · задачи повышения навыков',task_definitions:tasks,violations:plan.violations}),`experiment4-sequence-${meta.visualization?.method}-${meta.visualization?.comparison}`,format)}catch(e){setError((e as Error).message)}}
 if(!nodes.length)return <p className="p-5" role="status">Повышения навыков не требуются в выбранном сценарии; последовательность пуста.</p>
 return <div className="sequence-graph"><div className="graph-actions"><span>Номера — порядок; красные рёбра — реально неудовлетворённые уровни</span><button onClick={()=>save('svg')}>SVG ↓</button><button onClick={()=>save('png')}>PNG ↓</button></div><ReactFlow key={plan.sequence.join('|')+plan.task_set} nodes={nodes} edges={edges} onNodesChange={onNodesChange} nodesConnectable={false} fitView fitViewOptions={{padding:.15,maxZoom:1}} minZoom={.15} deleteKeyCode={null}><Background/><Controls showInteractive={false}/></ReactFlow>{error&&<span role="alert">{error}</span>}</div>
}
