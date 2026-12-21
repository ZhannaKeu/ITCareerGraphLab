import csv
import io
import json
import hashlib
from pathlib import Path
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db import Base
from app.models import ExperimentRun
from app.api.schemas import Experiment4Request,ExperimentRequest
from app.services.importer import import_dataset
from app.services.experiments import load_snapshot,execute_run,run_experiment
from app.services.experiment4 import execute_experiment4,comparison_rows,export_file
from app.research.sequences import scale_metrics
from conftest import DATASETS

@pytest.fixture(scope='module')
def study():
    engine=create_engine('sqlite://');Base.metadata.create_all(engine)
    with Session(engine,expire_on_commit=False) as db:
        import_dataset(db,DATASETS);s=load_snapshot(db)
        old=execute_run(db,s,ExperimentRequest(source_profile='backend:junior',target_profile='fullstack:middle'),'pair')
        old_json=json.dumps(old,sort_keys=True)
        request=Experiment4Request(version_id=s.version.id,mode='protocol')
        payload=execute_experiment4(db,s,request)
        yield db,s,request,payload,old,old_json
    engine.dispose()

def test_full_protocol_182_pairs_same_closed_tasks_and_all_lambda(study):
    _,snapshot,_,run,*_=study
    assert run['scenario_count']==48 and run['structure_count']==2184 and run['comparison_count']==69888
    assert [run['configurations'][g]['edge_count'] for g in ('G1','G2','G3')]==[51,14,50]
    assert len({s['structure_id'] for s in run['structures']})==2184
    for scenario in run['scenarios']:
        assert len(scenario['summary'])==8 and all(r['transitions']==182 for r in scenario['summary'])
    positive=0
    for s in run['structures']:
        for c in ('A','B'):
            a,b=s['comparisons'][c]['plans']['B3'],s['comparisons'][c]['plans']['M3']
            assert a['metrics']==b['metrics']
            assert a['metrics']['prerequisite_violations']==b['metrics']['prerequisite_violations']==0
            assert a['metrics']['completion_coverage']==1
            positive+=s['comparisons'][c]['plans']['B1']['metrics']['prerequisite_violations']>0
        for lambda_ in [0,.5,1,2]:
            p=ExperimentRequest(source_profile=s['source_profile'],target_profile=s['target_profile'],graph_configuration=s['graph'],minimum_prerequisite_level=s['tau'],lambda_=lambda_)
            baseline=run_experiment(snapshot,p)
            metrics=scale_metrics(s['comparisons']['A']['plans']['M3']['metrics'],lambda_)
            assert metrics['weighted_load']==baseline['M3']
            assert metrics['prerequisite_burden']==baseline['prerequisite_burden']
    assert positive>0 # observed data, not a preset zero for named algorithms

def test_replay_pair_batch_and_old_run_immutable(study):
    db,s,request,run,old,old_json=study
    assert execute_experiment4(db,s,request)==run
    p=Experiment4Request(version_id=s.version.id,source_profile='backend:junior',target_profile='fullstack:middle',tau=3,lambda_=2)
    pair=execute_experiment4(db,s,p)
    assert pair['structure_count']==1 and pair['comparison_count']==8
    batch=execute_experiment4(db,s,p.model_copy(update={'mode':'batch'}))
    assert batch['structure_count']==182 and batch['comparison_count']==1456
    expected=next(r for r in batch['structures'] if r['source_profile']==p.source_profile and r['target_profile']==p.target_profile)
    assert pair['structures'][0]['comparisons']==expected['comparisons']
    assert json.dumps(db.get(ExperimentRun,old['provenance']['run_id']).payload,sort_keys=True)==old_json

@pytest.mark.parametrize('name,count',[('summary',384),('comparisons',69888),('similarity',26208)])
def test_full_csv_and_provenance(study,name,count):
    run=study[3];body,_=export_file(run,f'experiment4-{name}.csv');rows=list(csv.DictReader(io.StringIO(body)))
    assert len(rows)==count
    assert all(r['run_id']==run['provenance']['run_id'] and len(r['configuration_hash'])==64 and r['unknown_source_level']=='0' for r in rows)
    assert all(r['source_data_hash']==run['provenance']['source_data_hash'] and r['analysis_version']=='experiment4-sequences-1.0.0' for r in rows)
    if name=='comparisons': assert len({(r['graph'],r['tau'],r['lambda']) for r in rows})==48

def test_json_tasks_and_endpoints_without_server(study):
    import asyncio
    from app.main import experiment4,experiment4_export
    db,s,request,run,*_=study
    assert experiment4(request,db)==run
    body,_=export_file(run,'experiment4-results.json');assert json.loads(body)==run
    body,_=export_file(run,'experiment4-tasks.csv');rows=list(csv.DictReader(io.StringIO(body)))
    assert rows and all(float(r['delta'])>0 and float(r['final_level'])<=4 for r in rows)
    response=experiment4_export(run['provenance']['run_id'],'experiment4-summary.csv',db)
    async def consume(): return ''.join([chunk async for chunk in response.body_iterator])
    assert len(list(csv.DictReader(io.StringIO(asyncio.run(consume())))))==384
