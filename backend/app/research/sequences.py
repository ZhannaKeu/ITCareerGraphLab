"""Experiment 4 task-level evaluation OVER unchanged M3; not the legacy learning_order."""
import heapq
import math
from .graph import build_graph
from .models import compare, Parameters
from ..services.relation_impact import correlations

METHODS=('B1','B2','B3','M3')

def sequence_similarity(a,b,tasks_a,tasks_b):
    signature=lambda tasks:{t['skill_id']:(t['initial_level'],t['final_level']) for t in tasks}
    if signature(tasks_a)!=signature(tasks_b):
        return {'applicable':False,'reason':'different_task_definitions','spearman':None,'kendall_tau_b':None,'normalized_inversion_distance':None}
    index={s:i for i,s in enumerate(b)}
    x=list(range(len(a)));y=[index[s] for s in a]
    spearman,kendall=correlations(x,y)
    return {'applicable':True,'reason':None,'identical_order':a==b,'spearman':spearman,'kendall_tau_b':kendall,
            'normalized_inversion_distance':(1-kendall)/2 if kendall is not None else None}


def order_tasks(tasks,edges,initial,tau,method):
    ids={t['skill_id'] for t in tasks};weights={t['skill_id']:t['weight'] for t in tasks}
    if method=='B1': return sorted(ids,key=lambda s:(-weights[s],s))
    if method=='B2': return sorted(ids)
    if method not in ('B3','M3'): raise ValueError('Unknown sequence method')
    nexts={s:[] for s in ids};degree={s:0 for s in ids}
    # Edges with an already achieved prerequisite do not constrain a further upgrade.
    for a,b in sorted(set(map(tuple,edges))):
        if b in ids and initial[a]<tau and a in ids:
            nexts[a].append(b);degree[b]+=1
    priority=lambda s:(-weights[s] if method=='M3' else 0,s)
    ready=[priority(s) for s in ids if degree[s]==0];heapq.heapify(ready);out=[]
    while ready:
        _,s=heapq.heappop(ready);out.append(s)
        for child in nexts[s]:
            degree[child]-=1
            if degree[child]==0: heapq.heappush(ready,priority(child))
    if len(out)!=len(ids): raise ValueError('Task prerequisite cycle')
    return out


def evaluate_plan(tasks,full_tasks,edges,initial,required,tau,order):
    mapping={t['skill_id']:t for t in tasks}
    if len(order)!=len(mapping) or set(order)!=set(mapping): raise ValueError('Sequence must contain every task exactly once')
    achieved=dict(initial);violations=[];executed=[];blocked=[]
    for i,s in enumerate(order):
        unmet=[{'position':i+1,'prerequisite':a,'dependent':b,'required_level':tau,'achieved_level':achieved[a]}
               for a,b in sorted(set(map(tuple,edges))) if b==s and achieved[a]<tau]
        violations.extend(unmet)
        if unmet: blocked.append(s)
        else: achieved[s]=max(achieved[s],mapping[s]['final_level']);executed.append(s)
    planned=dict(initial)
    for t in tasks: planned[t['skill_id']]=max(planned[t['skill_id']],t['final_level'])
    missing=[{'skill_id':t['skill_id'],'required_final_level':t['final_level'],'planned_final_level':planned[t['skill_id']],
              'missing_increment':t['final_level']-planned[t['skill_id']]}
             for t in full_tasks if t['additional_deficit']>0 and planned[t['skill_id']]<t['final_level']]
    coverage=lambda levels,keys:sum(levels[s]>=required[s] for s in keys)/len(keys) if keys else None
    keys=sorted(required)
    return {'sequence':order,'violations':violations,'missing_prerequisite_tasks':missing,'executed_task_ids':executed,'blocked_task_ids':blocked,
        'unachieved_requirements':[{'skill_id':s,'required_level':required[s],'achieved_level':achieved[s],'reason':'not achieved in the single-pass plan'} for s in keys if achieved[s]<required[s]],
        'metrics':{'prerequisite_violations':len(violations),'violating_task_count':len(blocked),'missing_prerequisites':len(missing),
            'completion_coverage':coverage(achieved,keys),'planned_completion_coverage':coverage(planned,keys),
            'unachieved_target_count':sum(achieved[s]<required[s] for s in keys),'target_requirement_count':len(keys),
            'sequence_length':len(order),'unique_skills':len(set(order)),'level_increment_units':sum(t['delta'] for t in tasks),
            'additional_prerequisite_tasks':sum(t['additional_deficit']>0 for t in tasks),
            'new_prerequisite_skills':sum(t['direct_deficit']==0 and t['additional_deficit']>0 for t in tasks),
            'extended_target_tasks':sum(t['direct_deficit']>0 and t['additional_deficit']>0 for t in tasks),
            'executed_task_count':len(executed),'blocked_task_count':len(blocked)},'achieved_levels':achieved}


def evaluate_problem(skills,edges,source,target,weights,tau=1,lambda_=1,unknown_source_level=0,groups=None,model_result=None):
    if unknown_source_level not in (0,1,2): raise ValueError('Unknown source scenario must be 0, 1 or 2')
    for mapping in (source,target):
        if set(mapping)-set(skills): raise ValueError('Unknown skill in requirements')
        if any(v is not None and (not isinstance(v,(int,float)) or not 0<=v<=4) for v in mapping.values()): raise ValueError('Requirement levels must be in 0..4 or null')
    if any(not isinstance(w,(int,float)) or not math.isfinite(w) or w<0 for w in weights.values()): raise ValueError('Weights must be finite and nonnegative')
    build_graph(skills,edges) # validate the FULL graph, even when no task is necessary
    initial={s:source.get(s) if source.get(s) is not None else unknown_source_level for s in sorted(skills)}
    effective_source=source if unknown_source_level==0 else initial
    model=model_result if model_result is not None else compare(skills,edges,effective_source,target,weights,Parameters(tau,lambda_))
    required={s:4 if v is None else v for s,v in sorted(target.items())}
    full=[];direct=[]
    for row in sorted(model['details'],key=lambda r:r['skill_id']):
        s=row['skill_id'];d=row['direct_deficit'];a=row['additional_deficit']
        task={'skill_id':s,'source_level':source.get(s),'initial_level':initial[s],'required_level':required.get(s),
              'final_level':initial[s]+d+a,'delta':d+a,'direct_deficit':d,'additional_deficit':a,'weight':row['weight'],
              'is_prerequisite':s in model['prerequisite_skills'],'unknown_source':source.get(s) is None,'unknown_target':s in target and target[s] is None}
        full.append(task)
        if d>0: direct.append({**task,'final_level':initial[s]+d,'delta':d,'additional_deficit':0})
    comparisons={}
    for comparison in ('A','B'):
        plans={}
        for method in METHODS:
            closed=comparison=='A' or method in ('B3','M3');tasks=full if closed else direct
            order=order_tasks(tasks,edges,initial,tau,method)
            plan=evaluate_plan(tasks,full,edges,initial,required,tau,order)
            achieved=plan.pop('achieved_levels');known_targets=[s for s in required if target[s] is not None]
            plan['metrics'].update(known_target_completion_coverage=sum(achieved[s]>=required[s] for s in known_targets)/len(known_targets) if known_targets else None,
                unknown_target_requirement_count=sum(v is None for v in target.values()),excluded_group_requirement_count=len(groups or []),
                prerequisite_burden=model['prerequisite_burden'] if closed else 0.,direct_weighted_gap=model['M2'])
            plan['metrics']=scale_metrics(plan['metrics'],lambda_)
            plans[method]={'task_set':'closed' if closed else 'direct',**plan}
        similarities=[]
        for i,a in enumerate(METHODS):
            for b in METHODS[i+1:]:
                ta=full if plans[a]['task_set']=='closed' else direct;tb=full if plans[b]['task_set']=='closed' else direct
                similarities.append({'left':a,'right':b,**sequence_similarity(plans[a]['sequence'],plans[b]['sequence'],ta,tb)})
        comparisons[comparison]={'plans':plans,'similarities':similarities}
    return {'initial_levels':initial,'target_levels':required,'direct_tasks':direct,'closed_tasks':full,'comparisons':comparisons,
        'legacy_learning_order':model['learning_order'],'model_scores':{k:model[k] for k in ('M1','M2','M3','prerequisite_burden')},
        'unknown_source_skills':sorted(s for s in set(required)|set(model['prerequisite_skills']) if source.get(s) is None),
        'unknown_target_skills':sorted(s for s,v in target.items() if v is None),'fallback_weight_skills':model['fallback_weight_skills'],
        'excluded_group_requirements':groups or []}


def scale_metrics(metrics,lambda_):
    """Reporting projection of unchanged M3=M2+lambda*B; task structure is invariant."""
    return {**metrics,'additional_learning_burden':lambda_*metrics['prerequisite_burden'],
            'weighted_load':metrics['direct_weighted_gap']+lambda_*metrics['prerequisite_burden']}
