import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { act, cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import App from '../App'
import { __resetLangForTests, getLang, setLang, tr } from '../i18n'
vi.mock('../publication/mode',async original=>({...await original<typeof import('../publication/mode')>(),PUBLIC_MODE:true}))
vi.mock('../api',()=>({api:vi.fn(),downloadCSV:vi.fn(),downloadExperiment2:vi.fn(),downloadExperiment3:vi.fn()}))
vi.mock('recharts',()=>({ResponsiveContainer:()=>null,BarChart:()=>null,Bar:()=>null,CartesianGrid:()=>null,XAxis:()=>null,YAxis:()=>null,Tooltip:()=>null,Legend:()=>null}))
import { api } from '../api'

const dashboard={version_id:'v',label:'public',is_demo:false,counts:{skills:1,roles:2,profiles:2,edges:0,transitions:2},categories:['Core'],quality:{errors:[],warnings:[],manifest:{}},data_provenance:{verification_counts:{},record_hash:'hash',root_id:'v'}}
const graph={version_id:'v',nodes:[{id:'a',name:'A',category:'Core',description:''}],edges:[]}
function renderApp(){
 vi.mocked(api).mockImplementation(async(path:string)=>path.startsWith('/dashboard')?dashboard:path.startsWith('/datasets')?[{id:'v',kind:'original',label:'public'}]:path.startsWith('/skills/graph')?graph:path.startsWith('/profiles')?[{id:'backend:junior',role:'backend',level:'Junior'},{id:'fullstack:middle',role:'fullstack',level:'Middle'}]:path.includes('/records')?{total:0,records:[]}:path.includes('graph-configurations')?{available:true,configurations:[]}:path.includes('/experiments/compare')?undefined:[])
 return render(<QueryClientProvider client={new QueryClient({defaultOptions:{queries:{retry:false}}})}><App/></QueryClientProvider>)
}
const cyrillic=/[А-Яа-яЁё]/
beforeEach(()=>__resetLangForTests('ru'))
afterEach(()=>{cleanup();window.location.hash='';vi.restoreAllMocks();__resetLangForTests('ru')})

it('defaults to Russian and tr() follows the selected language',()=>{
 expect(getLang()).toBe('ru')
 expect(document.documentElement.lang).toBe('ru')
 expect(tr('Граф','Graph')).toBe('Граф')
 act(()=>setLang('en'))
 expect(tr('Граф','Graph')).toBe('Graph')
 expect(window.localStorage.getItem('itcgl.language')).toBe('en')
 expect(document.documentElement.lang).toBe('en')
})

it('switches the whole interface between Russian and English without losing the page',async()=>{
 window.location.hash='#/versions'
 const view=renderApp()
 expect(await view.findByText('Публичный набор — только для чтения')).toBeTruthy()
 expect(view.getByRole('button',{name:'RU'}).getAttribute('aria-pressed')).toBe('true')
 fireEvent.click(view.getByRole('button',{name:'EN'}))
 expect(await view.findByRole('button',{name:'Data and quality'})).toBeTruthy()
 expect(view.queryByRole('button',{name:'Данные и качество'})).toBeNull()
 expect(window.location.hash).toBe('#/versions')
 expect(view.getByRole('button',{name:'EN'}).getAttribute('aria-pressed')).toBe('true')
 fireEvent.click(view.getByRole('button',{name:'RU'}))
 expect(await view.findByRole('button',{name:'Данные и качество'})).toBeTruthy()
})

it.each(['#/dashboard','#/data','#/skills','#/career','#/experiments','#/results','#/versions'])('renders %s in English without Cyrillic interface text',async hash=>{
 act(()=>setLang('en'))
 window.location.hash=hash
 const view=renderApp()
 await waitFor(()=>expect(vi.mocked(api)).toHaveBeenCalled())
 await act(async()=>{await new Promise(resolve=>setTimeout(resolve,50))})
 const text=view.container.textContent??''
 const attrs=[...view.container.querySelectorAll('[aria-label],[title],[placeholder]')].flatMap(el=>['aria-label','title','placeholder'].map(name=>el.getAttribute(name)??''))
 const offending=[text,...attrs].filter(value=>cyrillic.test(value)).map(value=>value.match(/.{0,30}[А-Яа-яЁё].{0,30}/)?.[0])
 expect(offending).toEqual([])
})
