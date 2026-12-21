import { afterEach, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
const mode=vi.hoisted(()=>({public:false}))
vi.mock('../publication/mode',async original=>({...await original<typeof import('../publication/mode')>(),get PUBLIC_MODE(){return mode.public}}))
import App from '../App'
import { ExperimentStateProvider, useExperimentState } from '../experiments/state'
import type { Wire } from '../publication/model'
vi.mock('@xyflow/react',async original=>({...await original<typeof import('@xyflow/react')>(),ReactFlow:()=> <div>Interactive Flow</div>,Background:()=>null,Controls:()=>null,MiniMap:()=>null}))
vi.mock('recharts',()=>({ResponsiveContainer:()=>null,BarChart:()=>null,Bar:()=>null,CartesianGrid:()=>null,XAxis:()=>null,YAxis:()=>null,Tooltip:()=>null,Legend:()=>null}))
vi.mock('../api',()=>({api:vi.fn(),downloadCSV:vi.fn(),downloadExperiment2:vi.fn(),downloadExperiment3:vi.fn(),downloadExperiment4:vi.fn()}))
import { api, downloadExperiment4 } from '../api'
const params={version_id:'v',source_profile:'backend:junior',target_profile:'fullstack:middle',minimum_prerequisite_level:1,lambda:.5,algorithm:'kahn',weight_source:'skill_weights_by_role_final_v2.csv',verification_scope:'all',included_edges:[],excluded_edges:[]}
const profiles=[{id:'backend:junior',role:'backend',level:'Junior'},{id:'fullstack:middle',role:'fullstack',level:'Middle'}]
const graph={version_id:'v',nodes:[{id:'a',name:'Skill A',category:'Core',description:''}],edges:[]}
const model={source_profile:profiles[0].id,target_profile:profiles[1].id,M1:1,M2:1,M3:1,direct_score:1,prerequisite_burden:0,weighted_prerequisite_burden:0,details:[],missing_skills:['a'],prerequisite_skills:[],learning_order:['a'],unknown_source_skills:[],unknown_target_skills:[],fallback_weight_skills:[],scenario:'conservative'}
const rank={mean_spearman:1,mean_kendall_tau_b:1,undefined_spearman_sources:0,undefined_kendall_tau_b_sources:0,changed_pairs:0,mean_score_change:0,max_absolute_score_change:0,mean_top3_overlap:1,mean_top5_overlap:1,top3_membership_changed_sources:0,top5_membership_changed_sources:0,top3_order_changed_sources:0,top5_order_changed_sources:0}
const stats={...rank,configuration_hash:'c'.repeat(64),pairs:1,nodes:1,edges:0,prerequisite_deficit_pairs:0,weighted_extra_pairs:0,mean_burden:0,max_burden:0,mean_extra:0,max_extra:0,mean_M2:1,mean_M3:1,top3_replaced_targets:0,top5_replaced_targets:0}
const configs=Object.fromEntries(['G1','G2','G3'].map(name=>[name,{name,edges:[],node_count:1,edge_count:0,configuration_hash:'c'.repeat(64)}]))
const provenance=(n:number)=>({dataset:'v',record_hash:'h'.repeat(64),source_data_hash:'s'.repeat(64),classification_hash:'c'.repeat(64),run_id:`shared-e${n}`,implementation:'1.1.0',is_demo:false,parameters:n===1?{experiment:params,taus:[1],lambdas:[.5]}:{taus:[1],lambdas:[1]},warning:'Unverified',analysis_version:'test'})
const e1={provenance:provenance(1),configurations:configs,runs:Object.fromEntries(['G1','G2','G3'].map(g=>[g,{results:[model],provenance:{...provenance(1),parameters:params}}])),summary:['G1','G2','G3'].map(graph=>({graph,...stats})),transitions:[{source_profile:profiles[0].id,target_profile:profiles[1].id,M2:1,M3_G1:1,M3_G2:1,M3_G3:1,extra_G1:0,extra_G2:0,extra_G3:0,delta_G2_G1:0,delta_G3_G1:0}],comparisons:Object.fromEntries(['G1_G2','G1_G3','G2_G3'].map(k=>[k,{summary:rank,sources:[]}])),against_M2:Object.fromEntries(['G1','G2','G3'].map(k=>[k,{summary:rank,sources:[]}])),distributions:Object.fromEntries(['G1','G2','G3'].map(g=>[g,[{label:'= 0',lower:0,upper:0,count:1}]])),sensitivity:[],sensitivity_comparisons:[]}
const e2={provenance:provenance(2),scenario_count:1,scenarios:[{graph:'G1',tau:1,lambda:1,scenario_run_id:'batch',configuration_hash:'c'.repeat(64),metrics:stats,results:[model]}],configurations:configs,graph_comparisons:[]}
const e3={provenance:{...provenance(3),parameters:{controls:[{tau:1,lambda:1,stress:false}],algorithm:'kahn'}},scenario_count:1,scenarios:[{...e2.scenarios[0],id:'scenario',study:'A',variant:'A0',metrics:{...stats,M2:{...rank,mean:1,baseline_mean:1,mean_difference:0,mean_absolute_difference:0,max_absolute_difference:0,top3_replaced_targets:0,top5_replaced_targets:0},M3:{...rank,mean:1,baseline_mean:1,mean_difference:0,mean_absolute_difference:0,max_absolute_difference:0,top3_replaced_targets:0,top5_replaced_targets:0}}}],configurations:configs,edge_configurations:{},edge_influence:[],weight_diagnostics:[]}
const task={skill_id:'a',source_level:0,initial_level:0,required_level:1,final_level:1,delta:1,direct_deficit:1,additional_deficit:0,weight:1}
const metrics={prerequisite_violations:0,missing_prerequisites:0,completion_coverage:1,planned_completion_coverage:1,sequence_length:1,unique_skills:1,level_increment_units:1,additional_prerequisite_tasks:0,new_prerequisite_skills:0,extended_target_tasks:0,prerequisite_burden:0,additional_learning_burden:0,weighted_load:1,unknown_target_requirement_count:0,excluded_group_requirement_count:0}
const plans=Object.fromEntries(['B1','B2','B3','M3'].map(m=>[m,{task_set:'closed',sequence:['a'],blocked_task_ids:[],violations:[],missing_prerequisite_tasks:[],unachieved_requirements:[],metrics}]))
const e4={provenance:{...provenance(4),parameters:{mode:'pair',source_profile:profiles[0].id,target_profile:profiles[1].id,graph_configuration:'G1',tau:3,lambda:1,unknown_source_level:0,weight_source:params.weight_source}},configurations:configs,structures:[{source_profile:profiles[0].id,target_profile:profiles[1].id,graph:'G1',tau:3,structure_lambda:1,initial_levels:{a:0},closed_tasks:[task],direct_tasks:[task],unknown_source_skills:[],comparisons:{A:{plans,similarities:[]},B:{plans,similarities:[]}}}]}
const runs=[e1,e2,e3,e4]
const routes=['/experiments/relation-impact','/experiments/experiment2','/experiments/experiment3','/experiments/experiment4']
afterEach(()=>{cleanup();vi.resetAllMocks();mode.public=false;window.location.hash=''})
function mount(deferE4?:Promise<Wire>){
 vi.mocked(api).mockImplementation(async(path:string,body?:unknown)=>{
  if(path.startsWith('/dashboard'))return {version_id:'v',label:'test',is_demo:false,counts:{skills:1,edges:0,profiles:2,roles:2,transitions:2},categories:['Core'],quality:{errors:[],warnings:[],manifest:{}}}
  if(path==='/datasets')return [{id:'v',kind:'original',label:'test'}]
  if(path.startsWith('/skills/graph'))return graph
  if(path.startsWith('/graph-configurations'))return {available:true,configurations:Object.values(configs)}
  if(path.startsWith('/profiles'))return profiles
  if(path.startsWith('/runs'))return []
  if(path==='/experiments/compare')return {result:model,provenance:{...provenance(1),parameters:params}}
  const i=routes.indexOf(path);if(i>=0&&body)return i===3&&deferE4?deferE4:runs[i]
  throw Error('Unexpected mock route '+path)
 })
 return render(<QueryClientProvider client={new QueryClient({defaultOptions:{queries:{retry:false,staleTime:Infinity},mutations:{retry:false}}})}><App/></QueryClientProvider>)
}
function posts(route:string){return vi.mocked(api).mock.calls.filter(([p,b])=>p===route&&b!==undefined).length}
it.each([false,true])('shares every run across both sections without a new POST (Pages=%s)',async(publicMode)=>{
 mode.public=publicMode
 const view=mount();await view.findByText('Исследовательские данные · 1 навыков')
 fireEvent.click(view.getByRole('button',{name:'Эксперименты'}))
 const startNames=['Рассчитать G1/G2/G3 · 182 перехода','Рассчитать Experiment 2 · 60 сценариев','Рассчитать Experiment 3 · 345 сценариев','Рассчитать пару · Experiment 4']
 const runLabels=['RELATION RUN shared-e1','EXPERIMENT 2 RUN shared-e2','EXPERIMENT 3 RUN shared-e3','EXPERIMENT 4 RUN shared-e4']
 for(let i=0;i<4;i++){
  fireEvent.click(view.getByRole('tab',{name:`Experiment ${i+1}`}))
  if(i===0){fireEvent.change(view.getByLabelText('Tau сравнения графов'),{target:{value:'1'}});fireEvent.change(view.getByLabelText('Lambda сравнения графов'),{target:{value:'.5'}})}
  const button=view.getByRole('button',{name:startNames[i]});await waitFor(()=>expect((button as HTMLButtonElement).disabled).toBe(false));fireEvent.click(button)
  expect(await view.findByText(runLabels[i])).toBeTruthy()
  fireEvent.click(view.getByRole('button',{name:`Перейти к результатам E${i+1}`}))
  expect(view.getByRole('tab',{name:`Experiment ${i+1}`}).getAttribute('aria-selected')).toBe('true')
  expect(view.getByText(runLabels[i])).toBeTruthy();expect(posts(routes[i])).toBe(1)
  if(publicMode)expect(window.location.hash).toBe('#/results')
  expect(view.getAllByRole('tab').length).toBe(4)
  if(i===3){
   fireEvent.change(view.getByLabelText('Сравнение Experiment 4'),{target:{value:'B'}})
   fireEvent.change(view.getByLabelText('Метод Experiment 4'),{target:{value:'B1'}})
   fireEvent.click(view.getByRole('button',{name:'experiment4-comparisons.csv ↓'}))
   await waitFor(()=>expect(downloadExperiment4).toHaveBeenCalledWith('shared-e4','experiment4-comparisons.csv'))
   fireEvent.click(view.getByRole('button',{name:'experiment4-results.json ↓'}))
   await waitFor(()=>expect(downloadExperiment4).toHaveBeenCalledWith('shared-e4','experiment4-results.json'))
   expect(view.getByRole('button',{name:'Экспорт experiment4-prerequisite_violations SVG'})).toBeTruthy()
   expect(view.getByRole('button',{name:'Экспорт experiment4-completion_coverage PNG'})).toBeTruthy()
  }
  fireEvent.click(view.getByRole('button',{name:`Настроить E${i+1}`}))
  expect(view.getByText(runLabels[i])).toBeTruthy();expect(posts(routes[i])).toBe(1)
 }
 fireEvent.click(view.getByRole('tab',{name:'Experiment 2'}));fireEvent.click(view.getByRole('tab',{name:'Experiment 4'}))
 expect((view.getByLabelText('Сравнение Experiment 4') as HTMLSelectElement).value).toBe('B')
 expect((view.getByLabelText('Метод Experiment 4') as HTMLSelectElement).value).toBe('B1')
 expect(posts(routes[3])).toBe(1)
 fireEvent.keyDown(view.getByRole('tab',{name:'Experiment 4'}),{key:'Home'})
 expect(view.getByRole('tab',{name:'Experiment 1'}).getAttribute('aria-selected')).toBe('true')
 fireEvent.keyDown(view.getByRole('tab',{name:'Experiment 1'}),{key:'End'})
 expect(view.getByRole('tab',{name:'Experiment 4'}).getAttribute('aria-selected')).toBe('true')
})
it.each([false,true])('retains pending requests and blocks duplicate execution across pages (Pages=%s)',async(publicMode)=>{
 mode.public=publicMode
 let resolve!:(r:Wire)=>void;const pending=new Promise<Wire>(r=>{resolve=r}),view=mount(pending)
 await view.findByText('Исследовательские данные · 1 навыков');fireEvent.click(view.getByRole('button',{name:'Эксперименты'}));fireEvent.click(view.getByRole('tab',{name:'Experiment 4'}))
 const button=view.getByRole('button',{name:'Рассчитать пару · Experiment 4'});await waitFor(()=>expect((button as HTMLButtonElement).disabled).toBe(false));fireEvent.click(button)
 await waitFor(()=>expect(posts(routes[3])).toBe(1))
 fireEvent.click(view.getByRole('button',{name:'Результаты исследования'}));fireEvent.click(view.getByRole('button',{name:'Настроить E4'}))
 expect((view.getByRole('button',{name:'Рассчитать пару · Experiment 4'}) as HTMLButtonElement).disabled).toBe(true)
 resolve(e4)
 expect(await view.findByText('EXPERIMENT 4 RUN shared-e4')).toBeTruthy()
 expect(posts(routes[3])).toBe(1)
})
it('isolates selected results by dataset version and retains them when returning',()=>{
 function Probe({version}:{version:string}){const [value,setValue]=useExperimentState<string>('e4:'+version,'run');return <><span>{value??'empty'}</span><button onClick={()=>setValue('run-'+version)}>save</button></>}
 const view=render(<ExperimentStateProvider><Probe version="A"/></ExperimentStateProvider>);fireEvent.click(view.getByText('save'));expect(view.getByText('run-A')).toBeTruthy()
 view.rerender(<ExperimentStateProvider><Probe version="B"/></ExperimentStateProvider>);expect(view.getByText('empty')).toBeTruthy();fireEvent.click(view.getByText('save'))
 view.rerender(<ExperimentStateProvider><Probe version="A"/></ExperimentStateProvider>);expect(view.getByText('run-A')).toBeTruthy()
})
