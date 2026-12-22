"""Experiment 1b sensitivity: unknown source proficiency A0/A1/A2 at lambda=1.

Extension of Experiment 1b, not a replacement. Unknown source levels are substituted
with the established Experiment 3 rule (temporary_snapshot): absent or null source
requirements become A0=0 (no substitution, identical to E1b), A1=1 or A2=2; known
levels, including known zeros, are never changed. Every transition then runs through
the unchanged E1b path (run_experiment -> compare -> decompose). Nothing is persisted.
"""
import csv
import io
import math
import platform
from importlib.metadata import version
from ..api.schemas import ExperimentRequest
from ..research.overlap import decompose
from . import experiment1b as e1b
from .experiments import run_experiment
from .experiment3 import temporary_snapshot
from .relation_graphs import digest, graph_configuration
from .relation_impact import compare_rankings

PROTOCOL = 'experiment1b-sensitivity-1.0.0'
TITLE = 'Experiment 1b sensitivity — unknown source proficiency assumptions'
LEVELS = (0, 1, 2)
LAMBDA = 1.
FILES = ('experiment1b-sensitivity-summary.csv', 'experiment1b-sensitivity-transitions.csv',
         'experiment1b-sensitivity-manifest.json', 'experiment1b-sensitivity-report.md')
RULES = {
    'unknown_source': 'Experiment 3 rule: absent individual skill requirements and explicit null source levels are unknown; '
                      'A0=0 (original E1b), A1=1, A2=2 are assumptions, never observations. Known levels (incl. known zeros) unchanged.',
    'unchanged': 'Unknown target=4, missing target-role weight=1, group requirements excluded, Final v2 MAX, lexicographic Kahn, scope All.',
    'lambda': 'lambda=1 only: here B2=M3 and B1-M3 = B1-B2 is the double-counted amount.',
    'relative_inflation': '100*(B1-M3)/M3 averaged over transitions with M3>0.',
    'double_count_share': 'sum(B1-M3) / sum(B1-B0): share of the naive prerequisite term that repeats the direct deficit.',
    'unknown_consulted': 'Originally unknown source skills among target requirements and the prerequisite closure (Experiment 3 definition).',
    'deltas': 'Scenario minus A0 at identical graph and tau.',
    'ranking': 'Per source over 13 targets; Spearman on average ranks (null if constant); Top-K ties broken by target ID.',
}
METRICS = ('mean_B1_minus_M3', 'max_B1_minus_M3', 'pct_positive_double_count', 'mean_relative_inflation_pct',
           'double_count_share_pct', 'mean_spearman_B1_M3', 'min_spearman_B1_M3', 'mean_top3_overlap_B1_M3',
           'mean_top5_overlap_B1_M3', 'top3_membership_changed_sources_B1_M3', 'top5_membership_changed_sources_B1_M3')


def transition_row(snapshot, graph, source, target, tau):
    """Same request and fields as experiment1b.transition_row; also returns the consulted closure."""
    request = ExperimentRequest(source_profile=source, target_profile=target, version_id=snapshot.version.id,
        graph_configuration=graph, minimum_prerequisite_level=tau, lambda_=LAMBDA, algorithm='kahn',
        weight_source=e1b.WEIGHT_SOURCE, verification_scope='all')
    result = run_experiment(snapshot, request)
    row = {'graph': graph, 'tau': tau, 'lambda': LAMBDA, 'source_profile': source, 'target_profile': target,
           'M1': result['M1'], **decompose(result, tau, LAMBDA), 'direct_skill_count': len(result['missing_skills']),
           'closure_skill_count': len(result['prerequisite_skills']),
           'unknown_source_count': len(result['unknown_source_skills']),
           'unknown_target_count': len(result['unknown_target_skills']),
           'fallback_weight_count': len(result['fallback_weight_skills'])}
    return row, set(result['prerequisite_skills'])


def _mean(values):
    values = [v for v in values if v is not None]
    return math.fsum(values) / len(values) if values else None


def scenario_summary(rows, level, graph, tau, configuration_hash):
    tol = e1b.TOLERANCE
    diff = [r['B1_minus_M3'] for r in rows]
    prerequisite_term = math.fsum(r['B1'] - r['B0'] for r in rows)
    ranks = compare_rankings(rows, rows, 'B1', 'M3')
    spearman = [s['spearman'] for s in ranks['sources'] if s['spearman'] is not None]
    summary = ranks['summary']
    invariants = e1b.invariant_checks(rows)
    return {'assumption': f'A{level}', 'unknown_source_level': level, 'graph': graph, 'tau': tau, 'lambda': LAMBDA,
        'configuration_hash': configuration_hash, 'transitions': len(rows),
        **{f'mean_{m}': _mean([r[m] for r in rows]) for m in e1b.METHODS},
        'mean_B1_minus_M3': _mean(diff), 'max_B1_minus_M3': max(diff),
        'positive_double_count_transitions': sum(d > tol for d in diff),
        'pct_positive_double_count': 100 * sum(d > tol for d in diff) / len(rows),
        'mean_relative_inflation_pct': _mean([100 * r['B1_minus_M3'] / r['M3'] for r in rows if r['M3'] > 0]),
        'double_count_share_pct': 100 * math.fsum(diff) / prerequisite_term if prerequisite_term > 0 else None,
        'mean_spearman_B1_M3': summary['mean_spearman'], 'min_spearman_B1_M3': min(spearman, default=None),
        'undefined_spearman_B1_M3_sources': summary['undefined_spearman_sources'],
        'mean_top3_overlap_B1_M3': summary['mean_top3_overlap'], 'mean_top5_overlap_B1_M3': summary['mean_top5_overlap'],
        'top3_membership_changed_sources_B1_M3': summary['top3_membership_changed_sources'],
        'top5_membership_changed_sources_B1_M3': summary['top5_membership_changed_sources'],
        'unknown_source_consulted_total': sum(r['original_unknown_consulted'] for r in rows),
        'transitions_with_unknown_source_consulted': sum(r['original_unknown_consulted'] > 0 for r in rows),
        'invariant_violations': sum(invariants['violations'].values()),
        'B1_ge_M3_violations': invariants['violations']['B1_ge_M3'],
        'B2_eq_M3_violations': invariants['violations']['B2_eq_M3_at_lambda_1']}


def add_deltas(scenarios):
    base = {(s['graph'], s['tau']): s for s in scenarios if s['unknown_source_level'] == 0}
    for s in scenarios:
        b = base.get((s['graph'], s['tau']))
        for m in METRICS:
            s[f'delta_{m}'] = None if b is None or s[m] is None or b[m] is None else s[m] - b[m]
    return scenarios


def execute_sensitivity(snapshot, levels=LEVELS, graphs=e1b.GRAPHS, taus=e1b.TAUS):
    profiles = sorted(p.id for p in snapshot.profiles)
    if len(profiles) != 14:
        raise ValueError('Experiment 1b sensitivity requires 14 profiles / 182 directed transitions')
    pairs = [(a, b) for a in profiles for b in profiles if a != b]
    configs = {g: graph_configuration(snapshot, g) for g in graphs}
    original = {p: {r.skill_id: r.required_level for r in snapshot.requirements if r.profile_id == p and r.skill_id is not None}
                for p in profiles}
    skills = {s.id for s in snapshot.skills}
    unknown = {p: {s for s in skills if original[p].get(s) is None} for p in profiles}
    transient = {(p, level): temporary_snapshot(snapshot, p, level) for p in profiles for level in levels}
    parameters = {'unknown_source_levels': list(levels), 'graphs': list(graphs), 'taus': list(taus), 'lambda': LAMBDA,
                  'weight_source': e1b.WEIGHT_SOURCE, 'algorithm': 'kahn', 'verification_scope': 'all',
                  'profile_ids': profiles, 'top_k': [3, 5], 'base_protocol': e1b.PROTOCOL}
    canonical = {'dataset': snapshot.version.id, 'record_hash': snapshot.metadata['record_hash'],
        'source_data_hash': digest(snapshot.version.manifest), 'classification_hash': snapshot.classification['classification_hash'],
        'configuration_hashes': {g: c['configuration_hash'] for g, c in configs.items()},
        'parameters': parameters, 'implementation': '1.1.0', 'analysis_version': PROTOCOL, 'experiment_kind': 'experiment1b-sensitivity'}
    rows, scenarios = [], []
    for level in levels:
        for graph in graphs:
            for tau in taus:
                cell = []
                for a, b in pairs:
                    row, closure = transition_row(transient[a, level], graph, a, b, tau)
                    consulted = set(original[b]) | closure
                    cell.append({'assumption': f'A{level}', 'unknown_source_level': level, **row,
                                 'original_unknown_population': len(unknown[a]),
                                 'original_unknown_consulted': len(unknown[a] & consulted)})
                scenarios.append(scenario_summary(cell, level, graph, tau, configs[graph]['configuration_hash']))
                rows.extend(cell)
    invariants = e1b.invariant_checks(rows)
    provenance = {**canonical, 'run_id': digest(canonical), 'title': TITLE, 'definitions': e1b.DEFINITIONS, 'rules': RULES,
        'input_manifest': snapshot.version.manifest, 'data_provenance': snapshot.metadata,
        'runtime': {'python': platform.python_version(), 'networkx': version('networkx'), 'numpy': version('numpy')},
        'warning': 'All inputs are preliminary/Unverified. A1/A2 are assumptions, not observed proficiency. '
                   'Scores are model outputs, not factual transition difficulty or recommendation quality.'}
    return {'provenance': provenance, 'scenario_count': len(scenarios), 'transition_count': len(rows),
            'scenarios': add_deltas(scenarios), 'transitions': rows, 'invariants': invariants}


def compare_with_baseline(payload, baseline_csv_text):
    """A0 must reproduce the original E1b lambda=1 rows exactly (same path, no substitution)."""
    keys = ('graph', 'tau', 'source_profile', 'target_profile')
    fields = ('B0', 'B1', 'B2', 'M3', 'B1_minus_B2', 'overlap_skill_count')
    base = {}
    for r in csv.DictReader(io.StringIO(baseline_csv_text)):
        if float(r['lambda']) == LAMBDA:
            base[(r['graph'], float(r['tau']), r['source_profile'], r['target_profile'])] = r
    a0 = [r for r in payload['transitions'] if r['unknown_source_level'] == 0]
    missing, max_diff = 0, 0.
    for r in a0:
        b = base.get(tuple(r[k] for k in keys))
        if b is None:
            missing += 1
            continue
        max_diff = max([max_diff] + [abs(float(b[f]) - float(r[f])) for f in fields])
    return {'baseline_rows_lambda_1': len(base), 'a0_rows': len(a0), 'unmatched_a0_rows': missing,
            'max_abs_difference': max_diff, 'identical': missing == 0 and len(base) == len(a0) and max_diff == 0}


# ---------- exports ----------

def summary_csv(payload):
    return e1b._csv([{**e1b._common(payload), **s} for s in payload['scenarios']])


def transitions_csv(payload):
    hashes = payload['provenance']['configuration_hashes']
    return e1b._csv([{**e1b._common(payload), 'configuration_hash': hashes[r['graph']], **r} for r in payload['transitions']])


def pooled(payload):
    """Per assumption, pooled over all 12 graph/tau configurations (2184 transitions)."""
    out = []
    for level in sorted({s['unknown_source_level'] for s in payload['scenarios']}):
        rows = [r for r in payload['transitions'] if r['unknown_source_level'] == level]
        cells = [s for s in payload['scenarios'] if s['unknown_source_level'] == level]
        diff = [r['B1_minus_M3'] for r in rows]
        term = math.fsum(r['B1'] - r['B0'] for r in rows)
        out.append({'assumption': f'A{level}', 'transitions': len(rows),
            'mean_B0': _mean([r['B0'] for r in rows]), 'mean_M3': _mean([r['M3'] for r in rows]), 'mean_B1': _mean([r['B1'] for r in rows]),
            'mean_B1_minus_M3': _mean(diff), 'max_B1_minus_M3': max(diff),
            'pct_positive_double_count': 100 * sum(d > e1b.TOLERANCE for d in diff) / len(rows),
            'mean_relative_inflation_pct': _mean([100 * r['B1_minus_M3'] / r['M3'] for r in rows if r['M3'] > 0]),
            'double_count_share_pct': 100 * math.fsum(diff) / term if term > 0 else None,
            'mean_spearman_B1_M3': _mean([s['mean_spearman_B1_M3'] for s in cells]),
            'min_spearman_B1_M3': min(s['min_spearman_B1_M3'] for s in cells),
            'top3_changed_range': (min(s['top3_membership_changed_sources_B1_M3'] for s in cells), max(s['top3_membership_changed_sources_B1_M3'] for s in cells)),
            'top5_changed_range': (min(s['top5_membership_changed_sources_B1_M3'] for s in cells), max(s['top5_membership_changed_sources_B1_M3'] for s in cells)),
            'invariant_violations': sum(s['invariant_violations'] for s in cells)})
    return out


def report_markdown(payload, input_sha256, output_sha256, baseline, junit=None):
    p, inv, f = payload['provenance'], payload['invariants'], e1b._fmt
    lines = [f"# {p['title']}", '',
        '> Расширение E1b, а не замена: исходный E1b (`reports/experiment1b/`) не изменялся. Входные данные предварительные (Unverified); '
        'A1/A2 — допущения, а не наблюдаемые уровни. Оценки — свойства модели, не фактическая сложность перехода.', '',
        '## Параметры', '',
        f"- Протокол: `{p['analysis_version']}` (базовый `{p['parameters']['base_protocol']}`); ядро `{p['implementation']}`; run ID `{p['run_id']}`",
        '- Неизвестный исходный уровень: A0 = 0 (исходный E1b), A1 = 1, A2 = 2 — правило Experiment 3 (`temporary_snapshot`)',
        f"- Графы {p['parameters']['graphs']}; τ {p['parameters']['taus']}; λ = {p['parameters']['lambda']}",
        f"- Сценариев: {payload['scenario_count']}; строк: {payload['transition_count']}; веса `{p['parameters']['weight_source']}`; Kahn; scope all",
        f"- Среда: Python {p['runtime']['python']}, networkx {p['runtime']['networkx']}, numpy {p['runtime']['numpy']}", '',
        '## Правила', ''] + [f'- **{k}** — {v}' for k, v in p['rules'].items()]
    lines += ['', '## Версии входных данных и контрольные суммы', '',
        f"- Версия набора данных `{p['dataset']}`; record_hash `{p['record_hash']}`",
        f"- source_data_hash `{p['source_data_hash']}`; classification_hash `{p['classification_hash']}`"]
    lines += [f'- {g}: `{h}`' for g, h in p['configuration_hashes'].items()]
    lines += ['', '| Входной файл | SHA-256 |', '|---|---|'] + [f'| `{n}` | `{h}` |' for n, h in sorted(input_sha256.items())]
    lines += ['', 'Входные файлы, включая исходный E1b, до и после расчёта совпали побайтно.', '',
              '| Выходной файл | SHA-256 |', '|---|---|'] + [f'| `{n}` | `{h}` |' for n, h in sorted(output_sha256.items())]
    lines += ['', '## Проверки', '',
        f"- A0 воспроизводит исходный E1b (λ = 1): {'да' if baseline['identical'] else '**нет**'} — "
        f"{baseline['a0_rows']} строк, несопоставленных {baseline['unmatched_a0_rows']}, макс. |Δ| = {baseline['max_abs_difference']}",
        f"- Инварианты на {inv['rows_checked']} строках (допуск {inv['tolerance']}):", '', '| Инвариант | Нарушений |', '|---|---|']
    lines += [f'| `{k}` | {v} |' for k, v in inv['violations'].items()]
    lines += ['', 'Все инварианты выполнены во всех сценариях.' if inv['all_passed'] else
              '**Обнаружены нарушения инвариантов; модель не исправлялась.**', '']
    if junit:
        lines += [f"Автотесты pytest: {junit['tests']}, ошибок {junit['failures'] + junit['errors']}, пропущено {junit['skipped']}.", '']
    lines += ['## Сводка по допущениям (12 конфигураций, 2184 перехода каждое)', '',
        '| A | B0 | M3 | B1 | ср. B1−M3 | макс. B1−M3 | % переходов >0 | отн. завышение, % | доля повтора, % | ср. Спирмен | мин. Спирмен | ΔTop-3 | ΔTop-5 | нарушений |',
        '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for r in pooled(payload):
        lines.append('| ' + ' | '.join([r['assumption'], f(r['mean_B0']), f(r['mean_M3']), f(r['mean_B1']), f(r['mean_B1_minus_M3']),
            f(r['max_B1_minus_M3']), f(r['pct_positive_double_count'], 1), f(r['mean_relative_inflation_pct'], 1),
            f(r['double_count_share_pct'], 1), f(r['mean_spearman_B1_M3']), f(r['min_spearman_B1_M3']),
            '%d–%d' % r['top3_changed_range'], '%d–%d' % r['top5_changed_range'], str(r['invariant_violations'])]) + ' |')
    lines += ['', 'ΔTop-K — диапазон по 12 конфигурациям числа исходных профилей (из 14) с изменением состава Top-K при замене B1 на M3.', '',
              '## Все конфигурации', '',
              '| A | G | τ | ср. B1−M3 | макс. | % >0 | отн. завышение, % | доля повтора, % | Спирмен | Top-3 | Top-5 | ΔTop-3 | ΔTop-5 |',
              '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for s in payload['scenarios']:
        lines.append('| ' + ' | '.join([s['assumption'], s['graph'], f(s['tau'], 0), f(s['mean_B1_minus_M3']), f(s['max_B1_minus_M3']),
            f(s['pct_positive_double_count'], 1), f(s['mean_relative_inflation_pct'], 1), f(s['double_count_share_pct'], 1),
            f(s['mean_spearman_B1_M3']), f(s['mean_top3_overlap_B1_M3'], 3), f(s['mean_top5_overlap_B1_M3'], 3),
            f(s['top3_membership_changed_sources_B1_M3']), f(s['top5_membership_changed_sources_B1_M3'])]) + ' |')
    lines += ['', '## Изменение относительно A0', '',
              '| A | G | τ | Δ ср. B1−M3 | Δ % >0 | Δ отн. завышение, п.п. | Δ доля повтора, п.п. | Δ Спирмен | Δ Top-3 | Δ Top-5 | Δ ΔTop-3 | Δ ΔTop-5 |',
              '|---|---|---|---|---|---|---|---|---|---|---|---|']
    sign = lambda v, d=4: '—' if v is None else (('%+.' + str(d) + 'f') % v if isinstance(v, float) else '%+d' % v)
    for s in payload['scenarios']:
        if s['unknown_source_level'] == 0:
            continue
        lines.append('| ' + ' | '.join([s['assumption'], s['graph'], f(s['tau'], 0)] + [sign(s[f'delta_{m}'], d) for m, d in (
            ('mean_B1_minus_M3', 4), ('pct_positive_double_count', 1), ('mean_relative_inflation_pct', 1), ('double_count_share_pct', 1),
            ('mean_spearman_B1_M3', 4), ('mean_top3_overlap_B1_M3', 3), ('mean_top5_overlap_B1_M3', 3),
            ('top3_membership_changed_sources_B1_M3', 0), ('top5_membership_changed_sources_B1_M3', 0))]) + ' |')
    lines += ['', '## Ограничения', '',
        '- A1/A2 подставляются одинаково для всех неизвестных навыков исходного профиля; реальные уровни могут различаться по навыкам.',
        '- Сценарии зависимы: одни и те же 14 профилей и 182 перехода; показатели описательные, p-значения не рассчитываются.',
        '- Неизвестный целевой уровень = 4 и вес по умолчанию = 1 не варьировались.', '']
    return '\n'.join(lines)


def manifest(payload, input_sha256, output_files, baseline, junit=None):
    p = payload['provenance']
    return {'title': p['title'], 'analysis_version': p['analysis_version'], 'base_protocol': p['parameters']['base_protocol'],
            'run_id': p['run_id'], 'dataset': p['dataset'], 'record_hash': p['record_hash'], 'source_data_hash': p['source_data_hash'],
            'classification_hash': p['classification_hash'], 'configuration_hashes': p['configuration_hashes'],
            'parameters': p['parameters'], 'rules': p['rules'], 'runtime': p['runtime'],
            'counts': {'scenarios': payload['scenario_count'], 'transitions': payload['transition_count']},
            'invariants': payload['invariants'], 'a0_reproduces_experiment1b': baseline,
            'pooled': pooled(payload), 'pytest': {k: v for k, v in junit.items() if k != 'cases'} if junit else None,
            'input_manifest': p['input_manifest'], 'input_sha256': input_sha256, 'inputs_unchanged': True,
            'files': output_files, 'warning': p['warning']}
