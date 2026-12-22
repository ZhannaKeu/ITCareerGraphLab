"""E1b sensitivity to unknown source levels. Reduced real-data scenario (G1, tau=2, A0/A1/A2);
the full 36-configuration protocol is run only by the manual script."""
import csv
import io
from types import SimpleNamespace
import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from app.db import Base
from app.models import ExperimentRun
from app.services import experiment1b as e1b
from app.services import experiment1b_sensitivity as sens
from app.services.experiment3 import temporary_snapshot
from app.services.experiments import Snapshot, load_snapshot
from app.services.importer import import_dataset
from conftest import DATASETS

KEY = ('source_profile', 'target_profile')


def test_unknown_rule_reused_from_experiment3_keeps_known_levels():
    req = lambda skill, level: SimpleNamespace(profile_id='p', skill_id=skill, group_id=None, required_level=level)
    snap = Snapshot(version=None, skills=[SimpleNamespace(id=s) for s in ('known0', 'known2', 'null', 'absent')],
                    profiles=[], edges=[], requirements=[req('known0', 0), req('known2', 2), req('null', None)],
                    weights=[], record_provenance={}, metadata={}, classification=None)
    for level in (1, 2):
        levels = {r.skill_id: r.required_level for r in temporary_snapshot(snap, 'p', level).requirements}
        assert levels == {'known0': 0, 'known2': 2, 'null': level, 'absent': level}
    assert temporary_snapshot(snap, 'p', 0).requirements == snap.requirements  # A0: no substitution
    assert len(snap.requirements) == 3  # original snapshot never mutated


@pytest.fixture(scope='module')
def reduced():
    engine = create_engine('sqlite://')
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as db:
        import_dataset(db, DATASETS)
        snapshot = load_snapshot(db)
        before = db.scalar(select(func.count()).select_from(ExperimentRun))
        payload = sens.execute_sensitivity(snapshot, graphs=('G1',), taus=(2.,))
        base = e1b.execute_experiment1b(snapshot, graphs=('G1',), taus=(2.,), lambdas=(1.,))
        yield db, payload, base, before
    engine.dispose()


def by_level(payload, level):
    return {tuple(r[k] for k in KEY): r for r in payload['transitions'] if r['unknown_source_level'] == level}


def test_shape_invariants_and_nothing_persisted(reduced):
    db, payload, _, before = reduced
    assert db.scalar(select(func.count()).select_from(ExperimentRun)) == before
    assert payload['scenario_count'] == 3 and payload['transition_count'] == 546
    assert payload['invariants']['all_passed'], payload['invariants']
    for s in payload['scenarios']:
        assert s['transitions'] == 182 and s['invariant_violations'] == 0
        assert s['mean_B2'] == pytest.approx(s['mean_M3'], abs=1e-12)
        assert s['mean_B1'] >= s['mean_M3'] >= s['mean_B0']


def test_a0_reproduces_original_e1b(reduced):
    _, payload, base, _ = reduced
    a0 = by_level(payload, 0)
    for r in base['transitions']:
        s = a0[tuple(r[k] for k in KEY)]
        assert all(s[f] == r[f] for f in ('B0', 'B1', 'B2', 'M3', 'B1_minus_B2', 'overlap_skill_count'))
    check = sens.compare_with_baseline(payload, e1b.transitions_csv(base))
    assert check['identical'] and check['a0_rows'] == 182


def test_higher_assumed_level_never_increases_scores(reduced):
    _, payload, _, _ = reduced
    levels = [by_level(payload, level) for level in (0, 1, 2)]
    for pair in levels[0]:
        for lower, higher in zip(levels, levels[1:]):
            for m in ('B0', 'B1', 'M3'):
                assert higher[pair][m] <= lower[pair][m] + 1e-12, (pair, m)


def test_substitution_applied_and_reported(reduced):
    _, payload, _, _ = reduced
    for level in (1, 2):
        rows = by_level(payload, level).values()
        assert all(r['unknown_source_count'] == 0 for r in rows)  # every unknown now has an assumed level
        assert any(r['original_unknown_consulted'] > 0 for r in rows)
    assert any(r['unknown_source_count'] > 0 for r in by_level(payload, 0).values())


def test_deltas_relative_to_a0(reduced):
    _, payload, _, _ = reduced
    a0 = next(s for s in payload['scenarios'] if s['unknown_source_level'] == 0)
    for s in payload['scenarios']:
        for m in sens.METRICS:
            expected = s[m] - a0[m] if s[m] is not None and a0[m] is not None else None
            assert s[f'delta_{m}'] == (pytest.approx(expected) if expected is not None else None)
    assert all(a0[f'delta_{m}'] in (0, 0.) for m in sens.METRICS if a0[m] is not None)


def test_exports(reduced):
    _, payload, base, _ = reduced
    summary = list(csv.DictReader(io.StringIO(sens.summary_csv(payload))))
    transitions = list(csv.DictReader(io.StringIO(sens.transitions_csv(payload))))
    assert len(summary) == 3 and len(transitions) == 546
    assert {'assumption', 'mean_B1_minus_M3', 'max_B1_minus_M3', 'pct_positive_double_count', 'mean_relative_inflation_pct',
            'mean_spearman_B1_M3', 'mean_top3_overlap_B1_M3', 'top5_membership_changed_sources_B1_M3',
            'delta_mean_B1_minus_M3', 'B1_ge_M3_violations', 'B2_eq_M3_violations'} <= summary[0].keys()
    baseline = sens.compare_with_baseline(payload, e1b.transitions_csv(base))
    report = sens.report_markdown(payload, {'datasets/x.csv': '0' * 64}, {'a.csv': '1' * 64}, baseline)
    for heading in ('## Параметры', '## Версии входных данных', '## Проверки', '## Сводка по допущениям',
                    '## Изменение относительно A0', '## Ограничения'):
        assert heading in report
    assert [r['assumption'] for r in sens.pooled(payload)] == ['A0', 'A1', 'A2']
    assert sens.manifest(payload, {}, {}, baseline)['counts'] == {'scenarios': 3, 'transitions': 546}
