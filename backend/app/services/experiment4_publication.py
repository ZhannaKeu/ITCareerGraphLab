"""Read-only final E4 analysis. No ordering/closure recalculation or new experiment."""
import csv
import io
import json
import math
from ..research.sequences import evaluate_plan,scale_metrics
from .relation_graphs import digest

REPORT_VERSION='experiment4-publication-1.0.0'
DEFINITIONS={
 'population':'Finite enumeration: 14 profiles, 182 ordered pairs, 3 graphs, 4 tau values; repeated configurations are NOT an independent random sample. No inferential p-values or iid confidence intervals.',
 'main_lambda':'1; supplementary lambda values do not create new task structures or sequences.',
 'all':'Every directed transition in each graph/tau cell.',
 'positive_required_burden':'Select transitions by original closed M3 prerequisite_burden > 0 BEFORE selecting method or comparison; direct B1/B2 plans remain in this subset even if their supplied burden is zero.',
 'means':'Arithmetic mean of defined values only; null if denominator=0. Every mean has an explicit defined count.',
 'zero_violation_fraction':'Plans with recorded AND re-simulated prerequisite_violations=0 divided by all plans in the cell/subset.',
 'completion_coverage':'Existing single-pass feasible execution coverage of resolved individual target requirements, including explicit unknown target=4; not planned coverage and not human learning effectiveness.',
 'requires_prerequisite_tasks':'Closed task set contains additional_deficit>0, including extensions of a direct task. This is intrinsic need, not the amount supplied by an incomplete direct plan.',
 'plan_with_prerequisite_tasks':'Selected plan metrics.additional_prerequisite_tasks>0. Distinct from intrinsic need.',
 'load':'Existing dimensionless B and lambda*B; weighted_load=M2+lambda*B. Lower load of an incomplete/blocked plan is not an advantage.',
 'b3_m3':'Use existing stored similarity only for identical task definitions. Fractions over applicable comparisons; null correlations/distances excluded with defined counts. Empty/singleton orders can be identical while correlation is undefined.',
 'a_b':'Report task definitions, sequence equality and execution metrics separately; never mix composition and order in one score.',
 'validation':'Full original graph for level checks; applicable task edges for topological checks. Invalid saved metrics are reported as contradictions, never repaired.',
 'interpretation':'Unverified data and scenario assumptions; formal constraint compliance is not empirical learning efficacy. E4 is the final experiment; this is a derived report, not E5.',
}
MEANS=('prerequisite_violations','missing_prerequisites','completion_coverage','planned_completion_coverage','sequence_length','unique_skills','blocked_task_count','prerequisite_burden','additional_learning_burden','additional_prerequisite_tasks','weighted_load')
FILES=('e4-publication-summary.csv','e4-publication-transitions.csv','e4-publication-b3-m3.csv','e4-publication-b3-m3-transitions.csv','e4-publication-report.json','experiment4-results.json')


def validate_population(payload):
    rows=payload.get('structures',[])
    if payload.get('provenance',{}).get('experiment_kind')!='experiment4' or len(rows)!=2184:
        raise ValueError('Publication requires the complete E4 protocol: 2184 unique structures, not a pair or one-cell batch')
    profiles=sorted({r['source_profile'] for r in rows}|{r['target_profile'] for r in rows})
    if len(profiles)!=14: raise ValueError('Publication requires exactly 14 profiles')
    pairs={(a,b) for a in profiles for b in profiles if a!=b}
    seen=set()
    for g in ('G1','G2','G3'):
        c=payload['configurations'][g]
        if c['edge_count']!={'G1':51,'G2':14,'G3':50}[g]: raise ValueError('Unexpected graph population')
        for tau in (1,2,3,4):
            cells=[r for r in rows if r['graph']==g and r['tau']==tau]
            if len(cells)!=182 or {(r['source_profile'],r['target_profile']) for r in cells}!=pairs: raise ValueError('Incomplete/duplicate directed population')
            if sum(s['graph']==g and s['tau']==tau and s['lambda']==1 for s in payload['scenarios'])!=1: raise ValueError('Missing or duplicate main lambda=1 scenario')
            for r in cells:
                if r['configuration_hash']!=c['configuration_hash']: raise ValueError('Structure configuration hash differs from source graph')
                key=(g,tau,r['source_profile'],r['target_profile'])
                if key in seen: raise ValueError('Duplicate structural scenario')
                seen.add(key)
    if len(seen)!=2184: raise ValueError('Unexpected extra structural scenarios')
    return profiles


def tasks_for(s,plan): return s['closed_tasks'] if plan['task_set']=='closed' else s['direct_tasks']
def signature(tasks): return {t['skill_id']:(t['initial_level'],t['final_level']) for t in tasks}
def close(a,b): return a==b if a is None or b is None else abs(a-b)<=1e-10+1e-10*abs(b)


def transition_rows(payload):
    for s in payload['structures']:
        need=any(t['additional_deficit']>0 for t in s['closed_tasks']);positive=s['model_scores']['prerequisite_burden']>0
        for comparison in ('A','B'):
            for method in ('B1','B2','B3','M3'):
                plan=s['comparisons'][comparison]['plans'][method]
                a=s['comparisons']['A']['plans'][method];b=s['comparisons']['B']['plans'][method]
                same_tasks=signature(tasks_for(s,a))==signature(tasks_for(s,b))
                same_order=a['sequence']==b['sequence']
                yield {k:s[k] for k in ('source_profile','target_profile','graph','tau','configuration_hash','structure_id')} | {
                    'lambda':1,'comparison':comparison,'method':method,'positive_required_burden':positive,
                    'requires_prerequisite_tasks':need,'required_prerequisite_burden':s['model_scores']['prerequisite_burden'],
                    'a_b_same_task_definitions':same_tasks,'a_b_same_skill_order':same_order,'a_b_identical_plans':same_tasks and same_order,
                    'a_b_same_execution_metrics':all(a['metrics'][k]==b['metrics'][k] for k in ('prerequisite_violations','missing_prerequisites','completion_coverage','blocked_task_count')),
                    **scale_metrics(plan['metrics'],1)}


def b3_m3_rows(payload):
    for s in payload['structures']:
        for comparison in ('A','B'):
            value=s['comparisons'][comparison];a=value['plans']['B3'];b=value['plans']['M3']
            similarity=next((r for r in value['similarities'] if r['left']=='B3' and r['right']=='M3'),None)
            if similarity is None: raise ValueError('Saved B3/M3 similarity missing; do not invent a comparison')
            applicable=signature(tasks_for(s,a))==signature(tasks_for(s,b)) and similarity['applicable']
            identical=a['sequence']==b['sequence'] if applicable else None
            ac=a['metrics']['completion_coverage'];bc=b['metrics']['completion_coverage']
            yield {k:s[k] for k in ('source_profile','target_profile','graph','tau','configuration_hash','structure_id')} | {
                'lambda':1,'comparison':comparison,'positive_required_burden':s['model_scores']['prerequisite_burden']>0,
                'applicable':applicable,'identical_sequence':identical,'different_sequence':not identical if applicable else None,
                'spearman':similarity['spearman'] if applicable else None,'normalized_inversion_distance':similarity['normalized_inversion_distance'] if applicable else None,
                'violation_difference':b['metrics']['prerequisite_violations']-a['metrics']['prerequisite_violations'],
                'coverage_difference':bc-ac if ac is not None and bc is not None else None}


def aggregate(rows):
    n=len(rows);out={'transitions':n}
    for key in MEANS:
        values=[r[key] for r in rows if r[key] is not None]
        out['mean_'+key]=math.fsum(values)/len(values) if values else None
        out['defined_'+key]=len(values)
    out.update(zero_violation_count=sum(r['prerequisite_violations']==0 for r in rows),
        fraction_zero_violations=sum(r['prerequisite_violations']==0 for r in rows)/n if n else None,
        fraction_requiring_prerequisite_tasks=sum(r['requires_prerequisite_tasks'] for r in rows)/n if n else None,
        fraction_plans_with_prerequisite_tasks=sum(r['additional_prerequisite_tasks']>0 for r in rows)/n if n else None,
        positive_required_burden_count=sum(r['positive_required_burden'] for r in rows),
        fraction_positive_required_burden=sum(r['positive_required_burden'] for r in rows)/n if n else None,
        identical_a_b_plans_count=sum(r['a_b_identical_plans'] for r in rows))
    return out


def aggregate_similarity(rows):
    valid=[r for r in rows if r['applicable']];n=len(valid)
    result={'transitions':len(rows),'applicable_count':n,'identical_count':sum(r['identical_sequence'] is True for r in valid),
        'fraction_identical_sequences':sum(r['identical_sequence'] is True for r in valid)/n if n else None,
        'fraction_different_sequences':sum(r['different_sequence'] is True for r in valid)/n if n else None}
    for metric in ('spearman','normalized_inversion_distance','violation_difference','coverage_difference'):
        values=[r[metric] for r in valid if r[metric] is not None]
        result['mean_'+metric]=math.fsum(values)/len(values) if values else None
        result['defined_'+metric]=len(values)
        result['max_absolute_'+metric]=max(map(abs,values)) if values else None
    return result


def audit_structures(payload):
    errors=[];checks=0
    def fail(s,c,m,message):
        if len(errors)<100: errors.append({'graph':s['graph'],'tau':s['tau'],'source':s['source_profile'],'target':s['target_profile'],'comparison':c,'method':m,'message':message})
    failures=0
    for s in payload['structures']:
        edges=[(e['from_skill'],e['to_skill']) for e in payload['configurations'][s['graph']]['edges']]
        base=s['comparisons']['A']['plans']['B1']['metrics']
        for c in ('A','B'):
            for m in ('B1','B2','B3','M3'):
                checks+=1;p=s['comparisons'][c]['plans'][m];tasks=tasks_for(s,p)
                messages=[]
                if c=='A' and signature(tasks)!=signature(s['closed_tasks']): messages.append('Comparison A task definitions differ')
                try:
                    replay=evaluate_plan(tasks,s['closed_tasks'],edges,s['initial_levels'],s['target_levels'],s['tau'],p['sequence'])
                    if replay['violations']!=p['violations']: messages.append('Recorded violation trace differs from level simulation')
                    for k,v in replay['metrics'].items():
                        if not close(p['metrics'][k],v): messages.append('Recorded execution metric differs: '+k)
                    if m in ('B3','M3') and replay['metrics']['prerequisite_violations']!=0: messages.append('Applicable prerequisite conditions are not satisfied')
                except (ValueError,KeyError) as e: messages.append('Cannot validate task execution: '+str(e))
                if c=='A' and any(not close(p['metrics'][k],base[k]) for k in ('direct_weighted_gap','prerequisite_burden','weighted_load')): messages.append('Equal task sets have different model load')
                if m in ('B3','M3'):
                    pos={node:i for i,node in enumerate(p['sequence'])};taskmap={t['skill_id']:t for t in tasks}
                    if any(child in pos and s['initial_levels'][parent]<s['tau'] and (parent not in pos or pos[parent]>=pos[child] or taskmap[parent]['final_level']<s['tau']) for parent,child in edges): messages.append('Applicable task ordering is invalid')
                for message in messages:fail(s,c,m,message);failures+=1
    return {'passed':failures==0,'execution_plans_checked':checks,'failure_count':failures,'errors':errors,'error_list_truncated':failures>len(errors)}


def build_publication_report(payload):
    profiles=validate_population(payload);summary=[];global_summary=[];similarity=[];global_similarity=[]
    # At most 1456 small rows per graph/tau cell; no 17472-row metadata copies retained.
    for g in ('G1','G2','G3'):
        for tau in (1,2,3,4):
            cell={'structures':[s for s in payload['structures'] if s['graph']==g and s['tau']==tau]}
            rows=list(transition_rows(cell));pairs=list(b3_m3_rows(cell))
            for subset in ('all','positive_required_burden'):
                selected=rows if subset=='all' else [r for r in rows if r['positive_required_burden']]
                selected_pairs=pairs if subset=='all' else [r for r in pairs if r['positive_required_burden']]
                for comparison in ('A','B'):
                    for method in ('B1','B2','B3','M3'):
                        summary.append({'graph':g,'configuration_hash':payload['configurations'][g]['configuration_hash'],'tau':tau,'lambda':1,'subset':subset,'comparison':comparison,'method':method,**aggregate([r for r in selected if r['comparison']==comparison and r['method']==method])})
                    similarity.append({'graph':g,'configuration_hash':payload['configurations'][g]['configuration_hash'],'tau':tau,'lambda':1,'subset':subset,'comparison':comparison,**aggregate_similarity([r for r in selected_pairs if r['comparison']==comparison])})
    # Global descriptive means are over configuration/pair combinations, not iid people.
    for subset in ('all','positive_required_burden'):
        for comparison in ('A','B'):
            for method in ('B1','B2','B3','M3'):
                rows=[r for r in transition_rows(payload) if r['comparison']==comparison and r['method']==method and (subset=='all' or r['positive_required_burden'])]
                global_summary.append({'subset':subset,'comparison':comparison,'method':method,**aggregate(rows)})
            rows=[r for r in b3_m3_rows(payload) if r['comparison']==comparison and (subset=='all' or r['positive_required_burden'])]
            global_similarity.append({'subset':subset,'comparison':comparison,**aggregate_similarity(rows)})
    p=payload['provenance'];canonical={'source_run_id':p['run_id'],'dataset':p['dataset'],'record_hash':p['record_hash'],'report_version':REPORT_VERSION,'main_lambda':1}
    return {'provenance':{**p,**canonical,'parameters':{**{k:v for k,v in p['parameters'].items() if k!='lambdas'},'lambda':1},'report_id':digest(canonical),'source_provenance':p,'metric_definitions':DEFINITIONS,
        'warning':DEFINITIONS['population']+' '+DEFINITIONS['interpretation']},
        'counts':{'profiles':len(profiles),'targets_per_source':13,'transitions_per_cell':182,'graph_tau_cells':12,'structures':2184,'main_plan_evaluations':17472,'all_lambda_cells':payload['scenario_count'],'supplementary_only_lambda_cells':payload['scenario_count']-12,'positive_burden_structures':sum(s['model_scores']['prerequisite_burden']>0 for s in payload['structures'])},
        'summary':summary,'global_summary':global_summary,'b3_m3':similarity,'global_b3_m3':global_similarity,'invariants':audit_structures(payload)}


def publication_export(payload,filename,report=None):
    if filename not in FILES: raise ValueError('Unknown E4 publication export')
    if filename=='experiment4-results.json': return json.dumps(payload,ensure_ascii=False,allow_nan=False),'application/json'
    report=report or build_publication_report(payload)
    if filename.endswith('.json'): return json.dumps(report,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2),'application/json'
    p=report['provenance'];source=payload['provenance']
    meta={'report_id':p['report_id'],'source_run_id':p['source_run_id'],'dataset':p['dataset'],'record_hash':p['record_hash'],'source_data_hash':source['source_data_hash'],'classification_hash':source['classification_hash'],'report_version':REPORT_VERSION,'implementation':source['implementation'],'sequence_implementation':source.get('sequence_implementation',source['analysis_version']),'unknown_source_level':source['parameters']['unknown_source_level'],'unknown_target_level':4,'weight_source':source['parameters']['weight_source'],'metric_definitions':json.dumps(DEFINITIONS,ensure_ascii=False,separators=(',',':'))}
    # Definitions are once per file (first row) to avoid multiplying long metadata by 17472.
    if filename=='e4-publication-summary.csv': rows=iter(report['summary'])
    elif filename=='e4-publication-transitions.csv': rows=transition_rows(payload)
    elif filename=='e4-publication-b3-m3.csv': rows=iter(report['b3_m3'])
    else: rows=b3_m3_rows(payload)
    first=next(rows);stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=list(meta)+list(first));writer.writeheader()
    def write(row,first_row=False):
        combined={**meta,**row}
        if not first_row:combined['metric_definitions']=''
        writer.writerow(combined)
    write(first,True)
    for row in rows:write(row)
    return stream.getvalue(),'text/csv; charset=utf-8'
