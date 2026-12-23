import { afterEach, beforeEach, expect, it } from 'vitest'
import { act, cleanup, render } from '@testing-library/react'
import ProvenanceCard, { WORDING, disclosureText } from '../components/ProvenanceCard'
import { __resetLangForTests, setLang } from '../i18n'
import type { DataProvenance } from '../types'

// Owner disclosure as stored; backend/tests/test_provenance_card_wording.py checks that these
// sources match backend/app/services/origins.py exactly.
const disclosure:Record<string,unknown>={protocol:'provenance-v1',declared_by:'dataset owner',independently_verified:false,...Object.fromEntries(Object.entries(WORDING).map(([key,w])=>[key,w.source]))}
const provenance:DataProvenance={parent_id:null,root_id:'r'.repeat(64),kind:'original',author:'dataset owner disclosure',reason:'Initial import with explicitly unverified origins',record_hash:'h'.repeat(64),disclosure,verification_counts:{requirement:{Unverified:200,'Expert Verified':4},weight:{Unverified:404}}}
const cyrillic=/[А-Яа-яЁё]/
beforeEach(()=>__resetLangForTests('ru'))
afterEach(()=>{cleanup();__resetLangForTests('ru')})

it('has a display wording for every text of the real disclosure',()=>{
 const texts=Object.entries(disclosure).filter(([key,value])=>typeof value==='string'&&!['protocol','declared_by'].includes(key))
 expect(texts.length).toBe(9)
 act(()=>setLang('en'))
 for(const [key,value] of texts)expect(disclosureText(key,value),key).not.toMatch(cyrillic)
})

it('shows the disclosure as a readable card in Russian and in English',()=>{
 const view=render(<ProvenanceCard provenance={provenance}/>)
 expect(view.getByText('Большая часть датасетов подготовлена с помощью ИИ и пока не прошла экспертную верификацию.')).toBeTruthy()
 expect(view.getByText('Связи дисциплин с навыками предварительно сформированы ИИ.')).toBeTruthy()
 expect(view.getByText('Независимо не проверено')).toBeTruthy()
 expect(view.container.querySelector('.provenance-counts h4')?.textContent).toBe('Проверено записей: 4 из 608')
 expect(view.container.querySelector('pre')).toBeNull()
 act(()=>setLang('en'))
 expect(view.getByText('Course–skill links were drafted by AI.')).toBeTruthy()
 expect(view.container.querySelector('.provenance-counts h4')?.textContent).toBe('Records verified: 4 of 608')
 expect(view.container.textContent).not.toMatch(cyrillic)
 expect(view.getByText(provenance.record_hash)).toBeTruthy()
})

it('shows changed or unknown disclosure text exactly as stored',()=>{
 const changed={...provenance,disclosure:{...disclosure,weights:'Новый текст владельца.',extra_note:'Дополнительное заявление.'}}
 act(()=>setLang('en'))
 const view=render(<ProvenanceCard provenance={changed}/>)
 expect(view.getByText('Новый текст владельца.')).toBeTruthy()
 expect(view.getByText('Дополнительное заявление.')).toBeTruthy()
})
