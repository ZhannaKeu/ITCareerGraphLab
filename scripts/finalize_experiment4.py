"""Offline E4 publication packaging. No app, HTTP, browser or persistent DB.

Existing run: --run-json path/to/experiment4-results.json --output NEW_DIRECTORY
Fresh protocol: --output NEW_DIRECTORY (isolated in-memory SQLite only).
CI reference: --reference-only (uses existing private reference4, touches no inputs).
"""
import argparse
import gzip
import hashlib
import json
import platform
import resource
import sys
import time
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from app.services.experiment4_publication import build_publication_report,publication_export,FILES,REPORT_VERSION


def read_run(path):
    with (gzip.open(path,'rt',encoding='utf-8') if path.suffix=='.gz' else path.open(encoding='utf-8')) as f:
        value=json.load(f)
    return value.get('protocol',value)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-json',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--reference-only',action='store_true')
    args=parser.parse_args()
    if args.reference_only:
        if args.output or args.run_json:parser.error('--reference-only does not accept output/run-json')
        path=ROOT/'frontend/.parity/reference4.json.gz'
        report=build_publication_report(read_run(path))
        with gzip.open(path.with_name('publication-reference.json.gz'),'wt',encoding='utf-8') as f:json.dump(report,f,allow_nan=False)
        print('Private derived E4 reference generated; source/public inputs unchanged')
        return
    if args.output is None:parser.error('--output NEW_DIRECTORY is required')
    if args.output.exists():parser.error('Refusing to overwrite an existing directory')
    before={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for folder in ('datasets','frontend/public/data') for p in (ROOT/folder).rglob('*') if p.is_file()}
    start=time.perf_counter();calls=[]
    if args.run_json:payload=read_run(args.run_json)
    else:
        from sqlalchemy import create_engine
        from sqlalchemy.orm import Session
        from app.db import Base
        from app.api.schemas import Experiment4Request
        from app.services.importer import import_dataset
        from app.services.experiments import load_snapshot
        from app.services import experiment4
        engine=create_engine('sqlite://');Base.metadata.create_all(engine)
        original=experiment4.evaluate_transition
        def counted(snapshot,config,source,target,tau,*rest):
            key=(config['name'],tau,source,target)
            if key in calls:raise RuntimeError('Duplicate structural calculation')
            calls.append(key)
            return original(snapshot,config,source,target,tau,*rest)
        with Session(engine,expire_on_commit=False) as db:
            import_dataset(db,ROOT/'datasets');snapshot=load_snapshot(db)
            with patch.object(experiment4,'evaluate_transition',counted):
                payload=experiment4.execute_experiment4(db,snapshot,Experiment4Request(version_id=snapshot.version.id,mode='protocol'))
        engine.dispose()
        if len(calls)!=2184:raise RuntimeError('Unexpected structural calculation count')
    computed=time.perf_counter();report=build_publication_report(payload);analyzed=time.perf_counter()
    args.output.mkdir(parents=True,exist_ok=False)
    hashes={}
    for name in FILES:
        body,_=publication_export(payload,name,report)
        raw=body.encode('utf-8-sig' if name.endswith('.csv') else 'utf-8')
        with (args.output/name).open('xb') as f:f.write(raw)
        hashes[name]={'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
    after={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in before}
    if before!=after:raise RuntimeError('Input integrity check failed')
    # RSS is process lifetime peak, not only report allocations; macOS bytes/Linux KiB.
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    manifest={'report_version':REPORT_VERSION,'report_id':report['provenance']['report_id'],'source_run_id':payload['provenance']['run_id'],
        'dataset':payload['provenance']['dataset'],'record_hash':payload['provenance']['record_hash'],'source_data_hash':payload['provenance']['source_data_hash'],
        'counts':report['counts'],'invariants':report['invariants'],'files':hashes,'input_sha256':before,'inputs_unchanged':True,
        'performance':{'python':platform.python_version(),'platform':platform.platform(),'fresh_structural_evaluations':len(calls),
            'mode':'existing saved run' if args.run_json else 'isolated full protocol',
            'load_or_compute_seconds':computed-start,'report_seconds':analyzed-computed,'export_seconds':time.perf_counter()-analyzed,
            'process_peak_rss_mib':rss/(1024*1024 if sys.platform=='darwin' else 1024)}}
    with (args.output/'manifest.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,ensure_ascii=False,indent=2,allow_nan=False)
    print(json.dumps({k:manifest[k] for k in ('report_id','source_run_id','counts','invariants','performance')},indent=2))
    print(f'Paper data package: {args.output.resolve()}. Figures: use E4 publication SVG/PNG controls; no browser opened.')

if __name__=='__main__':main()
