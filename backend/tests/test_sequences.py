import copy
import pytest
from app.research.sequences import evaluate_problem,evaluate_plan,order_tasks,sequence_similarity

def problem(source=None,target=None,weights=None,tau=2,lambda_=1,edges=None):
    return evaluate_problem(['a','b','c','d'],edges if edges is not None else [('a','b'),('b','c')],source or {},target if target is not None else {'c':2},weights or {'a':.1,'b':.2,'c':1,'d':1},tau,lambda_)

def test_direction_transitive_and_baseline_violations():
    p=problem();assert [t['skill_id'] for t in p['closed_tasks']]==['a','b','c']
    assert p['comparisons']['A']['plans']['B1']['sequence']==['c','b','a']
    assert p['comparisons']['A']['plans']['B1']['metrics']['prerequisite_violations']>0
    for m in ['B3','M3']:
        plan=p['comparisons']['A']['plans'][m];assert plan['sequence']==['a','b','c'];assert plan['metrics']['prerequisite_violations']==0;assert plan['metrics']['completion_coverage']==1
    assert p['comparisons']['B']['plans']['B1']['metrics']['missing_prerequisites']==2

def test_multiple_and_shared_prerequisite_deduplicated():
    p=problem(target={'c':2,'d':2},edges=[('a','c'),('b','c'),('a','d')])
    assert len(p['closed_tasks'])==4
    assert sum(t['skill_id']=='a' for t in p['closed_tasks'])==1
    for m in ['B3','M3']: assert p['comparisons']['A']['plans'][m]['metrics']['prerequisite_violations']==0
    assert p['comparisons']['B']['plans']['B2']['metrics']['missing_prerequisites']==2

def test_weight_ties_id_and_weighted_ready_priority():
    p=problem(target={'c':2,'d':2},weights={'a':1,'b':1,'c':1,'d':2},edges=[('a','c'),('b','c')])
    assert p['comparisons']['A']['plans']['M3']['sequence'][0]=='d'
    assert p['comparisons']['A']['plans']['B3']['sequence'][0]=='a'
    assert p['comparisons']['A']['plans']['B1']['sequence']==['d','a','b','c']
    assert problem(target={'c':2,'d':2},weights={'a':1,'b':1,'c':1,'d':2},edges=[('a','c'),('b','c')])==p

def test_mastered_prerequisite_does_not_require_an_unnecessary_order():
    p=problem(source={'a':2},target={'a':4,'b':2},weights={'a':.1,'b':1},edges=[('a','b')])
    plan=p['comparisons']['A']['plans']['M3'];assert plan['sequence']==['b','a'];assert plan['metrics']['prerequisite_violations']==0
    assert p['comparisons']['A']['plans']['B3']['metrics']['prerequisite_violations']==0

def test_level_extensions_not_from_zero_no_double_count():
    p=problem(source={'a':1},target={'a':2,'b':2},tau=3,edges=[('a','b')],weights={'a':1,'b':1})
    a=next(t for t in p['closed_tasks'] if t['skill_id']=='a')
    assert (a['initial_level'],a['required_level'],a['final_level'],a['direct_deficit'],a['additional_deficit'])==(1,2,3,1,1)
    assert p['model_scores']['M2']==.75 and p['model_scores']['prerequisite_burden']==.25
    missing=p['comparisons']['B']['plans']['B2']['missing_prerequisite_tasks'];assert missing[0]['missing_increment']==1
    assert p['comparisons']['B']['plans']['M3']['metrics']['sequence_length']==2
    assert p['comparisons']['B']['plans']['M3']['metrics']['extended_target_tasks']==1
    ids=p['direct_tasks'];order=order_tasks(ids,[('a','b')],p['initial_levels'],3,'M3')
    check=evaluate_plan(ids,p['closed_tasks'],[('a','b')],p['initial_levels'],p['target_levels'],3,order)
    assert check['metrics']['prerequisite_violations']==1 # parent present, but 1→2 does not meet tau=3
    assert p['comparisons']['B']['similarities'][1]['applicable'] is False # same skill IDs, different final levels

@pytest.mark.parametrize('level',[0,1,2])
def test_explicit_unknowns_and_known_zero(level):
    p=evaluate_problem(['a','b'],[('a','b')],{'a':0,'b':None},{'b':None},{'a':1,'b':1},3,1,level,groups=[{'id':'ambiguous'}])
    assert p['initial_levels']['a']==0 and p['initial_levels']['b']==level
    assert p['unknown_target_skills']==['b'] and p['target_levels']['b']==4
    m=p['comparisons']['A']['plans']['M3']['metrics'];assert m['excluded_group_requirement_count']==1 and m['unknown_target_requirement_count']==1

def test_cycle_and_invalid_values_fail_even_for_empty_task_set():
    with pytest.raises(ValueError): problem(target={},edges=[('a','b'),('b','a')])
    with pytest.raises(ValueError): problem(source={'a':5})
    with pytest.raises(ValueError): problem(target={'unknown':2})

def test_zero_violations_are_evaluated_not_assigned_to_algorithm():
    p=problem();bad_tasks=p['direct_tasks'];initial=p['initial_levels'];order=order_tasks(bad_tasks,[('a','b'),('b','c')],initial,2,'M3')
    plan=evaluate_plan(bad_tasks,p['closed_tasks'],[('a','b'),('b','c')],initial,p['target_levels'],2,order)
    assert plan['metrics']['prerequisite_violations']==1 and plan['metrics']['completion_coverage']==0

def test_lambda_changes_load_only_and_equal_closed_composition():
    outputs=[problem(lambda_=l) for l in [0,.5,1,2]]
    for p,l in zip(outputs,[0,.5,1,2]):
        assert p['closed_tasks']==outputs[0]['closed_tasks']
        for c in ('A','B'):
            for m in ('B1','B2','B3','M3'):
                plan=p['comparisons'][c]['plans'][m]
                assert plan['sequence']==outputs[0]['comparisons'][c]['plans'][m]['sequence']
                assert plan['metrics']['additional_learning_burden']==l*plan['metrics']['prerequisite_burden']
        a=p['comparisons']['B']['plans']['B3']['metrics'];b=p['comparisons']['B']['plans']['M3']['metrics']
        assert a==b

def test_empty_and_singleton_similarity_and_coverage():
    p=problem(source={'c':4},target={'c':2})
    assert p['closed_tasks']==[] and p['comparisons']['A']['plans']['M3']['metrics']['completion_coverage']==1
    assert problem(target={})['comparisons']['A']['plans']['M3']['metrics']['completion_coverage'] is None
    p=problem(edges=[])
    sim=p['comparisons']['A']['similarities'][0];assert sim['applicable'] and sim['spearman'] is None and sim['normalized_inversion_distance'] is None
