import { afterEach, beforeEach, expect, it } from 'vitest'
import { act, cleanup, render } from '@testing-library/react'
import RecordOrigin from '../components/RecordOrigin'
import { WORDING } from '../components/ProvenanceCard'
import { __resetLangForTests, setLang } from '../i18n'

// Origin shapes as stored by backend/app/services/versions.py (ensure_original_provenance).
const base={kind:'imported',source_version:'v'.repeat(64),declaration_is_evidence:false,csv_labels_are_claims:true}
const weight={...base,file:'role_skill_weights.csv',rows:[32],declared_origin:WORDING.weights.source,transformation:'weight, Python/Colab computation as declared by owner'}
const course={...base,file:'course_skills.csv',rows:[33],declared_origin:WORDING.course_mappings.source,course_name_origin:WORDING.curriculum.source}
const profile={...base,file:'role_requirements.csv',rows:[2,4,6,8,10,12,16,18,20],declared_origin:WORDING.requirements.source}
const sourceRow={...base,file:'course_skills.csv',rows:[10],declared_origin:WORDING.other.source,raw_claims:{weight_source:'expert'}}
const cyrillic=/[А-Яа-яЁё]/
beforeEach(()=>__resetLangForTests('ru'))
afterEach(()=>{cleanup();__resetLangForTests('ru')})

it('shows a record origin in plain Russian without raw JSON',()=>{
 const view=render(<RecordOrigin origin={course}/>)
 expect(view.getByText('Связи дисциплин с навыками предварительно сформированы ИИ.')).toBeTruthy()
 expect(view.getByText(/не подтверждает связи дисциплин с навыками/)).toBeTruthy()
 expect(view.getByText('Импорт из CSV')).toBeTruthy()
 expect(view.getByText('course_skills.csv')).toBeTruthy()
 expect(view.container.querySelector('pre')).toBeNull()
})

it.each([['weight',weight],['course',course],['profile',profile],['source row',sourceRow]])('shows the %s origin in English without Cyrillic',(_name,origin)=>{
 act(()=>setLang('en'))
 const view=render(<RecordOrigin origin={origin}/>)
 expect(view.container.textContent).not.toMatch(cyrillic)
})

it('summarizes long row lists, transformations and CSV claims',()=>{
 const view=render(<><RecordOrigin origin={profile}/><RecordOrigin origin={weight}/><RecordOrigin origin={sourceRow}/></>)
 expect(view.getByText('строки: 2, 4, 6, 8, 10, 12 и ещё 3')).toBeTruthy()
 expect(view.getByText(/расчёт на Python\/Colab по заявлению владельца/)).toBeTruthy()
 expect(view.getByText('weight_source = expert')).toBeTruthy()
 act(()=>setLang('en'))
 expect(view.getByText('rows: 2, 4, 6, 8, 10, 12 and 3 more')).toBeTruthy()
})

it('keeps changed texts and unknown fields as stored',()=>{
 const view=render(<RecordOrigin origin={{...base,kind:'manual',declared_origin:'Новое заявление.',last_editor:'Reviewer A',change_reason:'исправление'}}/>)
 expect(view.getByText('Новое заявление.')).toBeTruthy()
 expect(view.getByText('Ручная правка')).toBeTruthy()
 expect(view.getByText('Reviewer A')).toBeTruthy()
 expect(view.getByText('исправление')).toBeTruthy()
})
