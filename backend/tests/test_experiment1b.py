"""Experiment 1b invariants. Synthetic graphs use the unchanged compare(); the real-data
test runs one reduced scenario only (G1, tau=1, lambda=1), never the full protocol."""
import csv
import io
import random
import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from app.db import Base
from app.models import ExperimentRun
from app.research.models import Parameters, compare
from app.research.overlap import CoreMismatch, decompose
from app.services import experiment1b as e1b
from app.services.experiments import load_snapshot
from app.services.importer import import_dataset
from app.services.relation_impact import compare_rankings
from conftest import DATASETS

LAMBDAS = (0., .5, 1., 2., 10.)
TOL = 1e-12


def run(skills, edges, source, target, weights, tau=1., lambda_=1.):
    return decompose(compare(skills, edges, source, target, weights, Parameters(tau, lambda_)), tau, lambda_)


# Overlap fixture: X->Y, both directly deficient; X is also a prerequisite of Y.
OVERLAP = dict(skills=['X', 'Y', 'P'], edges=[('X', 'Y'), ('P', 'Y')],
               source={'X': 0, 'Y': 0, 'P': 0}, target={'X': 2, 'Y': 3}, weights={'X': .8, 'Y': .6, 'P': .5})


@pytest.mark.parametrize('lambda_', LAMBDAS)
@pytest.mark.parametrize('tau', (1., 2., 3., 4.))
def test_b1_never_below_m3(tau, lambda_):
    r = run(**OVERLAP, tau=tau, lambda_=lambda_)
    assert r['B1'] >= r['M3'] - TOL
    assert r['M3'] >= r['B0'] - TOL
    assert r['B1'] - r['M3'] == pytest.approx(lambda_ * r['weighted_overlap'], abs=TOL)


@pytest.mark.parametrize('tau', (1., 2., 3., 4.))
def test_b2_equals_m3_at_lambda_one(tau):
    r = run(**OVERLAP, tau=tau, lambda_=1.)
    assert r['B2'] == pytest.approx(r['M3'], abs=TOL)


def test_overlap_counted_twice_only_by_b1():
    # tau=1: X direct=2, unmet=1 -> min=1 unit counted again by B1 only; P unmet=1 counted by all.
    r = run(**OVERLAP, tau=1., lambda_=1.)
    assert r['overlap_skills'] == ['X']
    assert r['B0'] == pytest.approx((.8 * 2 + .6 * 3) / 4)
    assert r['M3'] == pytest.approx(r['B0'] + .5 / 4)
    assert r['B1'] == pytest.approx(r['B0'] + (.8 + .5) / 4)
    assert r['B1_minus_B2'] == pytest.approx(.8 / 4)


@pytest.mark.parametrize('lambda_', LAMBDAS)
def test_b1_equals_b2_without_overlap(lambda_):
    # Prerequisite P has no direct deficit; Y has no prerequisite role.
    r = run(['P', 'Y'], [('P', 'Y')], {'P': 0, 'Y': 0}, {'Y': 2}, {'P': .4, 'Y': .9}, tau=2., lambda_=lambda_)
    assert r['overlap_skill_count'] == 0
    assert r['B1'] == pytest.approx(r['M3'], abs=TOL)
    if lambda_ == 1.:
        assert r['B1'] == pytest.approx(r['B2'], abs=TOL)


def test_shared_transitive_prerequisite_counted_once():
    # A -> B -> D and A -> C -> E: A is a shared transitive prerequisite of D and E.
    skills = ['A', 'B', 'C', 'D', 'E']
    edges = [('A', 'B'), ('B', 'D'), ('A', 'C'), ('C', 'E')]
    weights = {'A': .7, 'B': .5, 'C': .3, 'D': 1., 'E': 1.}
    r = run(skills, edges, {s: 0 for s in skills}, {'D': 1, 'E': 1}, weights, tau=1., lambda_=1.)
    assert r['full_prerequisite_burden'] == pytest.approx((.7 + .5 + .3) / 4)
    assert r['B1'] == pytest.approx(r['B2']) == pytest.approx(r['M3'])
    assert r['B1'] == pytest.approx((2 + .7 + .5 + .3) / 4)


def test_unknown_source_level_uses_core_lower_bound():
    # P absent from source -> known=0 (core rule), unmet = tau.
    r = run(['P', 'Y'], [('P', 'Y')], {'Y': 0}, {'Y': 1}, {'P': 1., 'Y': 1.}, tau=3., lambda_=1.)
    assert r['full_prerequisite_burden'] == pytest.approx(3 / 4)


@pytest.mark.parametrize('lambda_', LAMBDAS)
def test_zero_deficits_give_zero_scores(lambda_):
    skills = ['X', 'Y']
    r = run(skills, [('X', 'Y')], {'X': 4, 'Y': 3}, {'X': 2, 'Y': 3}, {'X': 1., 'Y': 1.}, tau=4., lambda_=lambda_)
    assert (r['B0'], r['B1'], r['B2'], r['M3'], r['B1_minus_B2']) == (0, 0, 0, 0, 0)
    assert r['overlap_skill_count'] == 0


def test_core_mismatch_is_reported_not_corrected():
    result = compare(**{k: OVERLAP[k] for k in ('skills', 'edges', 'source', 'target', 'weights')}, params=Parameters(1., 1.))
    tampered = {**result, 'M3': result['M3'] + 1e-6}
    with pytest.raises(CoreMismatch):
        decompose(tampered, 1., 1.)


def test_ranking_deterministic_with_equal_scores():
    rows = [{'source_profile': s, 'target_profile': t, 'B1': 1. if t in 'bcd' else 2., 'M3': 1.}
            for s in 'az' for t in 'bcdefg' if s != t]
    expected = compare_rankings(rows, rows, 'B1', 'M3')
    for seed in range(5):
        shuffled = rows[:]
        random.Random(seed).shuffle(shuffled)
        assert compare_rankings(shuffled, shuffled, 'B1', 'M3') == expected
    first = expected['sources'][0]
    assert first['top3_left'] == ['b', 'c', 'd'] and first['top3_right'] == ['b', 'c', 'd']
    assert first['spearman'] is None  # constant M3 vector: undefined, not imputed


@pytest.fixture(scope='module')
def reduced():
    engine = create_engine('sqlite://')
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as db:
        import_dataset(db, DATASETS)
        snapshot = load_snapshot(db)
        runs_before = db.scalar(select(func.count()).select_from(ExperimentRun))
        payload = e1b.execute_experiment1b(snapshot, graphs=('G1',), taus=(1.,), lambdas=(1.,))
        yield db, payload, runs_before
    engine.dispose()


def test_reduced_real_scenario_invariants(reduced):
    db, payload, runs_before = reduced
    assert db.scalar(select(func.count()).select_from(ExperimentRun)) == runs_before  # nothing persisted
    assert payload['scenario_count'] == 1 and payload['transition_count'] == 182
    assert len({(r['source_profile'], r['target_profile']) for r in payload['transitions']}) == 182
    assert payload['invariants']['all_passed'], payload['invariants']
    s = payload['scenarios'][0]
    assert s['mean_B2'] == pytest.approx(s['mean_M3'], abs=1e-12)
    assert s['mean_B1'] >= s['mean_M3'] >= s['mean_B0']
    assert s['positive_overcount_transitions'] == sum(r['overlap_skill_count'] > 0 for r in payload['transitions'])
    assert len(payload['rankings']) == 14


def test_reduced_exports(reduced):
    _, payload, _ = reduced
    summary = list(csv.DictReader(io.StringIO(e1b.summary_csv(payload))))
    transitions = list(csv.DictReader(io.StringIO(e1b.transitions_csv(payload))))
    assert len(summary) == 1 and len(transitions) == 182
    assert {'mean_B0', 'mean_B1', 'mean_B2', 'mean_M3', 'max_overcount_B1_minus_B2', 'mean_spearman_B1_M3',
            'top3_membership_changed_sources_B1_M3', 'top5_membership_changed_sources_B1_M3'} <= summary[0].keys()
    report = e1b.report_markdown(payload, {'datasets/x.csv': '0' * 64}, {'experiment1b-summary.csv': '1' * 64})
    for heading in ('## Параметры', '## Версии входных данных', '## Результаты тестирования',
                    '## Итоговая сравнительная таблица', '## Интерпретация'):
        assert heading in report
    manifest = e1b.manifest(payload, {}, {})
    assert manifest['counts'] == {'scenarios': 1, 'transitions': 182, 'source_rankings': 14}
