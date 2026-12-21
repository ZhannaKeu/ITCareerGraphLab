"""Offline derived publication report; algorithms and saved payload remain untouched."""
import copy
import csv
import io
import json
import hashlib
from unittest.mock import patch
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db import Base
from app.api.schemas import Experiment4Request
from app.services.importer import import_dataset
from app.services.experiments import load_snapshot
from app.services import experiment4
from app.services.experiment4_publication import (build_publication_report,validate_population,transition_rows,b3_m3_rows,aggregate,aggregate_similarity,audit_structures,publication_export)
from conftest import DATASETS

@pytest.fixture(scope='module')
def publication():
    engine=create_engine('sqlite://');Base.metadata.create_all(engine)
    with Session(engine,expire_on_commit=False) as db:
        import_dataset(db,DATASETS);snapshot=load_snapshot(db)
        with patch.object(experiment4,'evaluate_transition',wraps=experiment4.evaluate_transition) as counter:
            payload=experiment4.execute_experiment4(db,snapshot,Experiment4Request(version_id=snapshot.version.id,mode='protocol'))
            keys=[(c.args[1]['name'],*c.args[2:5]) for c in counter.call_args_list]
            assert len(keys)==len(set(keys))==2184
        before=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()
        with patch.object(experiment4,'evaluate_transition',side_effect=AssertionError('Report regenerated a structure')):
            report=build_publication_report(payload)
        assert hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()==before
        yield payload,report,db
    engine.dispose()

def test_population_counts_and_replay(publication):
    payload,report,_=publication
    assert report['counts']['structures']==2184 and report['counts']['main_plan_evaluations']==17472
    assert report['counts']['all_lambda_cells']==48 and report['counts']['supplementary_only_lambda_cells']==36
    assert report['invariants']=={'passed':True,'execution_plans_checked':17472,'failure_count':0,'errors':[],'error_list_truncated':False}
    assert len(report['summary'])==192 and len(report['b3_m3'])==48
    assert len(list(transition_rows(payload)))==17472 and len(list(b3_m3_rows(payload)))==4368
    assert all(r['transitions']==182 for r in report['summary'] if r['subset']=='all')

def test_aggregation_positive_subset_not_filtered_by_selected_plan(publication):
    payload,report,_=publication
    expected=sum(s['model_scores']['prerequisite_burden']>0 for s in payload['structures'])
    assert expected>0
    for method in ('B1','B2','B3','M3'):
        row=next(r for r in report['global_summary'] if r['subset']=='positive_required_burden' and r['comparison']=='B' and r['method']==method)
        assert row['transitions']==expected
        assert row['fraction_positive_required_burden']==1
        if method in ('B1','B2'):
            assert row['mean_additional_learning_burden']==0
            assert row['fraction_plans_with_prerequisite_tasks']==0
    raw=[r for r in transition_rows(payload) if r['comparison']=='A' and r['method']=='B1']
    row=next(r for r in report['global_summary'] if r['subset']=='all' and r['comparison']=='A' and r['method']=='B1')
    assert row['fraction_zero_violations']==sum(r['prerequisite_violations']==0 for r in raw)/2184
    assert row['mean_prerequisite_violations']==pytest.approx(sum(r['prerequisite_violations'] for r in raw)/2184)
    assert row['mean_completion_coverage']<row['mean_planned_completion_coverage']

def test_b3_m3_defined_counts_and_real_differences(publication):
    _,report,_=publication
    row=next(r for r in report['global_b3_m3'] if r['subset']=='all' and r['comparison']=='A')
    assert row['applicable_count']==2184
    assert 0<row['fraction_different_sequences']<1
    assert row['fraction_identical_sequences']+row['fraction_different_sequences']==1
    assert row['mean_violation_difference']==0 and row['mean_coverage_difference']==0
    assert 0<row['mean_normalized_inversion_distance']<1
    assert aggregate([])['mean_completion_coverage'] is None
    assert aggregate([])['fraction_zero_violations'] is None
    singleton=aggregate_similarity([{'applicable':True,'identical_sequence':True,'different_sequence':False,'spearman':None,'normalized_inversion_distance':None,'violation_difference':0,'coverage_difference':None}])
    assert singleton['fraction_identical_sequences']==1 and singleton['defined_spearman']==0
    assert singleton['mean_spearman'] is None and singleton['mean_coverage_difference'] is None

@pytest.mark.parametrize('name,count',[('summary',192),('transitions',17472),('b3-m3',48),('b3-m3-transitions',4368)])
def test_exports_complete_metadata(publication,name,count):
    payload,report,_=publication;body,_=publication_export(payload,f'e4-publication-{name}.csv',report)
    rows=list(csv.DictReader(io.StringIO(body)))
    assert len(rows)==count
    assert all(r['lambda']=='1' and r['source_run_id']==payload['provenance']['run_id'] and len(r['configuration_hash'])==64 for r in rows)
    assert rows[0]['metric_definitions'] and rows[-1]['metric_definitions']==''
    assert all(r['source_data_hash']==payload['provenance']['source_data_hash'] and r['report_id']==report['provenance']['report_id'] for r in rows)

def test_json_reproducibility_and_old_exports_unchanged(publication):
    payload,report,_=publication
    assert json.loads(publication_export(payload,'experiment4-results.json',report)[0])==payload
    assert json.loads(publication_export(payload,'e4-publication-report.json',report)[0])==report
    assert build_publication_report(payload)==report
    assert len(list(csv.DictReader(io.StringIO(experiment4.export_file(payload,'experiment4-summary.csv')[0]))))==384

@pytest.mark.parametrize('kind',['duplicate','partial','bad_hash'])
def test_incomplete_or_duplicated_protocol_rejected(publication,kind):
    payload,_,_=publication;p={**payload,'structures':list(payload['structures'])}
    if kind=='duplicate':p['structures'][-1]=p['structures'][-2]
    elif kind=='partial':p['structures']=p['structures'][:182]
    else:p['structures'][0]={**p['structures'][0],'configuration_hash':'wrong'}
    with pytest.raises(ValueError):validate_population(p)

def test_audit_detects_contradiction_instead_of_fixing_it(publication):
    s=copy.deepcopy(publication[0]['structures'][0]);s['comparisons']['A']['plans']['B1']['metrics']['completion_coverage']=-1
    p={**publication[0],'structures':[s]};result=audit_structures(p)
    assert not result['passed'] and result['failure_count']>0
    assert s['comparisons']['A']['plans']['B1']['metrics']['completion_coverage']==-1

def test_direct_route_calls_no_server(publication):
    from app.main import experiment4_publication,experiment4_publication_export
    payload,report,db=publication
    assert experiment4_publication(payload['provenance']['run_id'],db)==report
    response=experiment4_publication_export(payload['provenance']['run_id'],'e4-publication-summary.csv',db)
    assert response.headers['x-run-id']==payload['provenance']['run_id']

def test_protected_pre_finalisation_snapshot_unchanged():
    from pathlib import Path
    root=DATASETS.parent
    for line in (root/'docs/experiment4-integrity.sha256').read_text().splitlines():
        expected,name=line.split('  ',1)
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==expected,name
