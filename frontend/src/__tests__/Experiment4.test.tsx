import { afterEach, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import Experiment4 from '../pages/Experiment4'
import { evaluatePlan } from '../publication/experiment4'
import type { Wire } from '../publication/model'
vi.mock('@xyflow/react',async original=>({...await original<typeof import('@xyflow/react')>(),ReactFlow:({edges}:{edges:Wire[]})=><div>{edges.map(e=><span key={e.id} aria-label={e.ariaLabel}>{e.ariaLabel}</span>)}</div>,Background:()=>null,Controls:()=>null}))
vi.mock('../api',()=>({api:vi.fn(),downloadExperiment4:vi.fn()}))
import { api, downloadExperiment4 } from '../api'
const tasks=[{skill_id:'a',source_level:1,initial_level:1,required_level:null,final_level:3,delta:2,direct_deficit:0,additional_deficit:2,weight:1},{skill_id:'b',source_level:0,initial_level:0,required_level:2,final_level:2,delta:2,direct_deficit:2,additional_deficit:0,weight:2}]
const plan=(method:string)=>{const result=evaluatePlan(tasks,tasks,[['a','b']],{a:1,b:0},{b:2},3,method==='B1'?['b','a']:['a','b']);return {task_set:'closed',...result,metrics:{...result.metrics,prerequisite_burden:.5,direct_weighted_gap:1,additional_learning_burden:.5,weighted_load:1.5,known_target_completion_coverage:1,unknown_target_requirement_count:0,excluded_group_requirement_count:0}}}
const structure={source_profile:'s',target_profile:'t',graph:'G1',tau:3,structure_lambda:1,initial_levels:{a:1,b:0},closed_tasks:tasks,direct_tasks:tasks.slice(1),unknown_source_skills:[],comparisons:Object.fromEntries(['A','B'].map(c=>[c,{plans:Object.fromEntries(['B1','B2','B3','M3'].map(m=>[m,plan(m)])),similarities:[]}]))}
const run={provenance:{run_id:'e4-test',dataset:'v',record_hash:'h',source_data_hash:'s',implementation:'1.1.0',parameters:{mode:'pair',source_profile:'s',target_profile:'t',graph_configuration:'G1',tau:3,lambda:1,unknown_source_level:0,weight_source:'skill_weights_by_role_final_v2.csv'}},structures:[structure],configurations:{G1:{name:'G1',edges:[{from_skill:'a',to_skill:'b',edge_id:'edge'}]}},scenario_count:1}
afterEach(()=>{cleanup();vi.clearAllMocks()})
it('uses pinned controls, renders four methods and highlights genuinely violated edges',async()=>{
 vi.mocked(api).mockImplementation(async(path:string,body?:unknown)=>body?run:path.includes('graph-configurations')?{available:true}:[])
 const view=render(<QueryClientProvider client={new QueryClient({defaultOptions:{queries:{retry:false}}})}><Experiment4 versionId="v" profiles={[{id:'s',role:'S',level:'Junior'},{id:'t',role:'T',level:'Middle'}]}/></QueryClientProvider>)
 fireEvent.change(view.getByLabelText('Tau Experiment 4'),{target:{value:'3'}})
 const button=view.getByRole('button',{name:'Рассчитать пару · Experiment 4'})
 await waitFor(()=>expect((button as HTMLButtonElement).disabled).toBe(false));fireEvent.click(button)
 expect(await view.findByText('EXPERIMENT 4 RUN e4-test')).toBeTruthy()
 expect(view.container.querySelectorAll('tbody')[0].querySelectorAll('tr').length).toBe(4)
 fireEvent.change(view.getByLabelText('Метод Experiment 4'),{target:{value:'B1'}})
 expect(view.getByLabelText('a → b: нарушение')).toBeTruthy()
 expect(view.getAllByText('Заблокирована').length).toBeGreaterThan(0)
 const post=vi.mocked(api).mock.calls.find(([,body])=>body)![1] as Wire
 expect(post).toMatchObject({version_id:'v',mode:'pair',tau:3,lambda:1,unknown_source_level:0})
 fireEvent.click(view.getByRole('button',{name:'experiment4-comparisons.csv ↓'}))
 await waitFor(()=>expect(downloadExperiment4).toHaveBeenCalledWith('e4-test','experiment4-comparisons.csv'))
})
