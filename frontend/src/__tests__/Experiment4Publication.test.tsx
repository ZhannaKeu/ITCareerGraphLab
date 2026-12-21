import { afterEach, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import Experiment4Publication from '../components/Experiment4Publication'
import { figureSVG } from '../lib/export'
import { ExperimentStateProvider } from '../experiments/state'
import type { Wire } from '../publication/model'
vi.mock('../api',()=>({api:vi.fn(),downloadExperiment4Publication:vi.fn()}))
import { api, downloadExperiment4Publication } from '../api'
const main={run_id:'source-e4',dataset:'v',record_hash:'hash',parameters:{lambda:1},report_id:'report',source_provenance:{},metric_definitions:{coverage:'actual, not planned'}}
const summary=['all','positive_required_burden'].flatMap(subset=>['A','B'].flatMap(comparison=>['G1','G2','G3'].flatMap(graph=>[1,2,3,4].flatMap(tau=>['B1','B2','B3','M3'].map(method=>({subset,comparison,graph,tau,method,transitions:subset==='all'?182:0,mean_prerequisite_violations:subset==='all'?1:null,fraction_zero_violations:subset==='all'?.5:null,mean_completion_coverage:subset==='all'?.75:null,mean_planned_completion_coverage:1,mean_sequence_length:2,mean_missing_prerequisites:1,mean_blocked_task_count:1,mean_additional_learning_burden:1,fraction_requiring_prerequisite_tasks:1,fraction_plans_with_prerequisite_tasks:1,identical_a_b_plans_count:12}))))))
const similarity=['all','positive_required_burden'].flatMap(subset=>['A','B'].flatMap(comparison=>['G1','G2','G3'].flatMap(graph=>[1,2,3,4].map(tau=>({subset,comparison,graph,tau,transitions:182,applicable_count:182,fraction_identical_sequences:subset==='all'?1:null,fraction_different_sequences:subset==='all'?0:null,mean_spearman:null,defined_spearman:0,mean_normalized_inversion_distance:null,defined_normalized_inversion_distance:0,mean_violation_difference:0,mean_coverage_difference:0})))))
const report={provenance:main,counts:{positive_burden_structures:0},invariants:{passed:true,execution_plans_checked:17472,failure_count:0},summary,b3_m3:similarity,global_summary:summary.filter(r=>r.graph==='G1'&&r.tau===1),global_b3_m3:similarity.filter(r=>r.graph==='G1'&&r.tau===1)}
const run={provenance:main,structure_count:2184}
afterEach(()=>{cleanup();vi.clearAllMocks()})
it('renders actual data, null strata, charts, downloads and cached remount without recalculation',async()=>{
 vi.mocked(api).mockResolvedValue(report)
 const client=new QueryClient({defaultOptions:{queries:{retry:false}}}),wrap=(node:React.ReactNode)=><QueryClientProvider client={client}><ExperimentStateProvider>{node}</ExperimentStateProvider></QueryClientProvider>
 let view=render(wrap(<Experiment4Publication run={run}/>))
 await view.findByText('Experiment 4 — Итоговые результаты для статьи')
 expect(view.container.querySelector('svg [data-value="0.75"]')).toBeTruthy()
 const xml=figureSVG(view.container.querySelector('.scientific-chart') as HTMLElement,{...report.provenance,visualization:{comparison:'A',subset:'all',lambda:1}})
 const exported=new DOMParser().parseFromString(xml,'image/svg+xml')
 expect(exported.querySelector('parsererror')).toBeNull()
 const metadata=JSON.parse(exported.querySelector('metadata')!.textContent!)
 expect(metadata).toMatchObject({run_id:'source-e4',report_id:'report',record_hash:'hash',parameters:{lambda:1},metric_definitions:{coverage:'actual, not planned'}})
 expect(xml).toContain('source-e4')
 expect(view.getByRole('button',{name:'Экспорт e4-publication-b3-m3-similarity SVG'})).toBeTruthy()
 expect(view.getByRole('button',{name:'Экспорт e4-publication-graph-tau PNG'})).toBeTruthy()
 fireEvent.click(view.getByRole('button',{name:'e4-publication-transitions.csv ↓'}))
 await waitFor(()=>expect(downloadExperiment4Publication).toHaveBeenCalledWith('source-e4','e4-publication-transitions.csv'))
 fireEvent.change(view.getByLabelText('Comparison итогового E4'),{target:{value:'B'}})
 fireEvent.change(view.getByLabelText('Подмножество итогового E4'),{target:{value:'positive_required_burden'}})
 expect(view.container.querySelectorAll('[data-export-empty="true"]').length).toBeGreaterThan(0)
 expect(view.getAllByText(/не определено/).length).toBeGreaterThan(0)
 view.unmount();view=render(wrap(<Experiment4Publication run={run}/>))
 await view.findByText('Experiment 4 — Итоговые результаты для статьи')
 expect(api).toHaveBeenCalledTimes(1)
 expect(vi.mocked(api).mock.calls[0]).toEqual(['/experiments/experiment4/source-e4/publication'])
 client.clear()
})
it('explains incomplete saved runs without triggering protocol calculation',()=>{
 const view=render(<QueryClientProvider client={new QueryClient()}><Experiment4Publication run={{...run,structure_count:182} as Wire}/></QueryClientProvider>)
 expect(view.getByText(/Финальная сводка статьи требует полного E4/)).toBeTruthy();expect(api).not.toHaveBeenCalled()
})
