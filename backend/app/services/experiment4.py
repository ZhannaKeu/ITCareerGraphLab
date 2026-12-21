"""Persist independent sequence experiment; no mutation of earlier runs or inputs."""
import csv
import io
import json
import math
import platform
from sqlalchemy.exc import IntegrityError
from ..api.schemas import ExperimentRequest
from ..models import ExperimentRun
from ..research.sequences import evaluate_problem,scale_metrics
from .experiments import run_experiment
from .experiment3 import temporary_snapshot
from .relation_graphs import digest,graph_configuration

PROTOCOL='experiment4-sequences-1.0.0'
RULES={
 'task':'One skill-level upgrade initial→final, direct+additional merged; tasks and unique skills coincide by definition, increment units reported separately.',
 'closure':'Unchanged M3 closure, including ancestors through initially mastered intermediate skills; no new pruning.',
 'ordering':'B1 descending target weight then skill ID; B2 ID; B3 level-applicable task-DAG Kahn/ID; M3 new weighted-ready Kahn/ID over same DAG, not legacy M3 learning_order.',
 'simulation':'Each task attempted once; unmet incoming parent level<tau blocks upgrade; no automatic retry. Violation count is unsatisfied edge conditions, not a hardcoded method label.',
 'coverage':'completion=feasible final individual target coverage; planned=coverage ignoring blocked execution; known_target excludes null targets. Groups excluded/retained, null target=4 assumption.',
 'missing':'Closed tasks with additional deficit whose required final level is not provided by planned upgrades (including insufficient upgrade of a present skill).',
 'load':'Unchanged dimensionless M3=M2+lambda*B, not time or efficacy. Lambda changes only load, never task sets/order.',
 'similarity':'Only identical initial/final task definitions. Position Spearman/Kendall tau-b; null for n<2, not applied to different task sets.',
 'normalization':'Protocol stores lambda-invariant structures once per graph/tau/pair; all 48 scenario rows are projected from those structures without changing them.',
}
EXPORTS=('experiment4-comparisons.csv','experiment4-summary.csv','experiment4-tasks.csv','experiment4-similarity.csv','experiment4-results.json')


def evaluate_transition(snapshot,config,source,target,tau,lambda_,weight_source,unknown_source_level):
    req={p.id:{} for p in snapshot.profiles};groups=[]
    for r in snapshot.requirements:
        if r.skill_id is not None: req[r.profile_id][r.skill_id]=r.required_level
        elif r.profile_id==target: groups.append({'group_id':r.group_id,'required_level':r.required_level,'reason':'ambiguous group semantics; excluded'})
    role=next(p.role for p in snapshot.profiles if p.id==target)
    weights={w.skill_id:w.weight for w in snapshot.weights if w.source==weight_source and w.role==role}
    request=ExperimentRequest(version_id=snapshot.version.id,source_profile=source,target_profile=target,graph_configuration=config['name'],
        minimum_prerequisite_level=tau,lambda_=lambda_,weight_source=weight_source,algorithm='kahn',verification_scope='all')
    transient=temporary_snapshot(snapshot,source,unknown_source_level)
    model=run_experiment(transient,request)
    problem=evaluate_problem([s.id for s in snapshot.skills],[(e['from_skill'],e['to_skill']) for e in config['edges']],
        req[source],req[target],weights,tau,lambda_,unknown_source_level,groups,model)
    return {'source_profile':source,'target_profile':target,'graph':config['name'],'tau':tau,'structure_lambda':lambda_,
            'configuration_hash':config['configuration_hash'],**problem}


def normalized_parameters(request):
    p=request.model_dump(mode='json',by_alias=True)
    if request.mode!='pair':
        p.pop('source_profile');p.pop('target_profile')
    if request.mode=='protocol':
        for k in ('graph_configuration','tau','lambda'): p.pop(k)
        p.update(graphs=['G1','G2','G3'],taus=[1,2,3,4],lambdas=[0,.5,1,2],main_lambda=1)
    return p


def comparison_rows(payload):
    for scenario in payload['scenarios']:
        for s in payload['structures']:
            if s['graph']!=scenario['graph'] or s['tau']!=scenario['tau']: continue
            for comparison,value in s['comparisons'].items():
                for method,plan in value['plans'].items():
                    yield {'source_profile':s['source_profile'],'target_profile':s['target_profile'],'structure_id':s['structure_id'],
                        'graph':s['graph'],'configuration_hash':s['configuration_hash'],'tau':s['tau'],'lambda':scenario['lambda'],
                        'comparison':comparison,'method':method,**scale_metrics(plan['metrics'],scenario['lambda'])}


def summarize_rows(rows):
    rows=list(rows);output=[]
    for comparison in ('A','B'):
        for method in ('B1','B2','B3','M3'):
            cells=[r for r in rows if r['comparison']==comparison and r['method']==method]
            values=lambda key:[r[key] for r in cells if r[key] is not None]
            avg=lambda key:math.fsum(values(key))/len(values(key)) if values(key) else None
            output.append({'comparison':comparison,'method':method,'transitions':len(cells),
                **{f'mean_{k}':avg(k) for k in ('prerequisite_violations','missing_prerequisites','completion_coverage','planned_completion_coverage','sequence_length','unique_skills','level_increment_units','additional_learning_burden','weighted_load','additional_prerequisite_tasks')},
                'total_violations':sum(r['prerequisite_violations'] for r in cells),'plans_with_violations':sum(r['prerequisite_violations']>0 for r in cells),
                'undefined_coverage_count':sum(r['completion_coverage'] is None for r in cells)})
    return output


def execute_experiment4(db,snapshot,request):
    profiles=sorted(p.id for p in snapshot.profiles)
    if len(profiles)!=14: raise ValueError('Experiment 4 requires 14 profiles / 182 directed transitions')
    if request.mode=='pair' and (request.source_profile not in profiles or request.target_profile not in profiles): raise ValueError('Unknown profile')
    configs={g:graph_configuration(snapshot,g) for g in ('G1','G2','G3')}
    parameters=normalized_parameters(request)
    canonical={'dataset':snapshot.version.id,'record_hash':snapshot.metadata['record_hash'],'source_data_hash':digest(snapshot.version.manifest),
        'classification_hash':snapshot.classification['classification_hash'],'configuration_hashes':{g:c['configuration_hash'] for g,c in configs.items()},
        'parameters':parameters,'implementation':'1.1.0','sequence_implementation':'experiment4-weighted-ready-1.0.0','analysis_version':PROTOCOL,'experiment_kind':'experiment4'}
    run_id=digest(canonical);saved=db.get(ExperimentRun,run_id)
    if saved: return saved.payload
    pairs=[(request.source_profile,request.target_profile)] if request.mode=='pair' else [(a,b) for a in profiles for b in profiles if a!=b]
    graphs=list(configs) if request.mode=='protocol' else [request.graph_configuration]
    taus=[1,2,3,4] if request.mode=='protocol' else [request.tau]
    lambdas=[0,.5,1,2] if request.mode=='protocol' else [request.lambda_]
    structures=[]
    for graph in graphs:
        for tau in taus:
            for source,target in pairs:
                row=evaluate_transition(snapshot,configs[graph],source,target,tau,1 if request.mode=='protocol' else request.lambda_,request.weight_source,request.unknown_source_level)
                structures.append({'structure_id':digest({'run_id':run_id,'graph':graph,'tau':tau,'source':source,'target':target}),**row})
    scenarios=[{'graph':g,'configuration_hash':configs[g]['configuration_hash'],'tau':t,'lambda':l} for g in graphs for t in taus for l in lambdas]
    payload={'provenance':{**canonical,'run_id':run_id,'rules':RULES,'runtime':{'python':platform.python_version()},'input_manifest':snapshot.version.manifest,
        'data_provenance':snapshot.metadata,'unknown_policy':{'source':request.unknown_source_level,'target':4,'group_requirements':'excluded, retained'},
        'warning':'Unverified research assumptions. New M3 sequence component, not legacy M3 learning_order. Formal prerequisite compliance does not establish faster/effective human learning.'},
        'configurations':configs,'structure_count':len(structures),'scenario_count':len(scenarios),'structures':structures,'scenarios':scenarios}
    rows=list(comparison_rows(payload))
    for scenario in scenarios:
        selected=[r for r in rows if r['graph']==scenario['graph'] and r['tau']==scenario['tau'] and r['lambda']==scenario['lambda']]
        scenario['summary']=summarize_rows(selected)
    payload['comparison_count']=len(rows)
    try:
        with db.begin_nested():
            db.add(ExperimentRun(id=run_id,version_id=snapshot.version.id,kind='experiment4',parameters=parameters,payload=payload));db.flush()
    except IntegrityError:
        saved=db.get(ExperimentRun,run_id)
        if saved is None: raise
        return saved.payload
    db.commit();return payload


def export_rows(payload,table):
    p=payload['provenance'];meta={k:p[k] for k in ('run_id','dataset','record_hash','source_data_hash','classification_hash','implementation','analysis_version')}
    meta.update(weight_source=p['parameters']['weight_source'],unknown_source_level=p['unknown_policy']['source'],unknown_target_level=4,algorithm='Experiment4-B1/B2/B3/M3',verification_scope='All including Unverified',weight_rule='MAX Final v2' if p['parameters']['weight_source'].startswith('skill_weights') else 'imported role weight',interpretation='Formal model compliance, not human learning efficacy')
    if table=='comparisons': return ({**meta,**r} for r in comparison_rows(payload))
    if table=='summary': return ({**meta,**{k:v for k,v in s.items() if k!='summary'},**r} for s in payload['scenarios'] for r in s['summary'])
    if table=='tasks': return ({**meta,**{k:s[k] for k in ('source_profile','target_profile','graph','tau','configuration_hash','structure_lambda')},'lambda':s['structure_lambda'],'lambda_invariant':True,'task_set':kind,**task} for s in payload['structures'] for kind in ('direct','closed') for task in s[f'{kind}_tasks'])
    if table=='similarity': return ({**meta,**{k:s[k] for k in ('source_profile','target_profile','graph','tau','configuration_hash','structure_lambda')},'lambda':s['structure_lambda'],'lambda_invariant':True,'comparison':c,**row} for s in payload['structures'] for c,v in s['comparisons'].items() for row in v['similarities'])
    raise ValueError('Unknown Experiment 4 table')


def export_file(payload,filename):
    if filename not in EXPORTS: raise ValueError('Unknown Experiment 4 export')
    if filename.endswith('.json'): return json.dumps(payload,ensure_ascii=False,sort_keys=True,allow_nan=False),'application/json'
    rows=iter(export_rows(payload,filename.removeprefix('experiment4-').removesuffix('.csv')));first=next(rows,None)
    if first is None: raise ValueError('No rows for this export')
    stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=list(first));writer.writeheader()
    def write(row):writer.writerow({k:json.dumps(v,ensure_ascii=False,allow_nan=False) if isinstance(v,(list,dict)) else v for k,v in row.items()})
    write(first)
    for row in rows: write(row)
    return stream.getvalue(),'text/csv; charset=utf-8'
