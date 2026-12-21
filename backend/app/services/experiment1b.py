"""Experiment 1b: double counting of skill deficits under a prerequisite graph.

Offline research protocol over the unchanged core (run_experiment -> compare). It
persists nothing, changes no input and no earlier experiment. B1/B2 are derived from
the same per-skill rows the core returns (see app.research.overlap).
"""
import csv
import io
import json
import math
import platform
import xml.etree.ElementTree as ET
from importlib.metadata import version
from ..api.schemas import ExperimentRequest
from ..research.overlap import TOLERANCE, decompose
from .experiments import run_experiment
from .relation_graphs import digest, graph_configuration
from .relation_impact import compare_rankings

PROTOCOL = 'experiment1b-overlap-1.0.0'
TITLE = 'Experiment 1b — Double Counting of Skill Deficits under Prerequisite Graphs'
GRAPHS = ('G1', 'G2', 'G3')
TAUS = (1., 2., 3., 4.)
LAMBDAS = (.5, 1., 2.)
MAIN_LAMBDA = 1.
WEIGHT_SOURCE = 'skill_weights_by_role_final_v2.csv'
METHODS = ('B0', 'B1', 'B2', 'M3')
FILES = ('experiment1b-summary.csv', 'experiment1b-transitions.csv', 'experiment1b-manifest.json', 'experiment1b-report.md')
DEFINITIONS = {
    'B0': 'Existing M2: sum w*direct/4.',
    'B1': 'Naive: M2 + lambda * sum over transitive closure of w*unmet/4, unmet=max(0, tau-known); overlap with direct deficit not excluded.',
    'B2': 'Union: sum over direct U closure of w*max(direct, unmet)/4; independent of lambda.',
    'M3': 'Existing M3: M2 + lambda * sum w*max(0, unmet-direct)/4 (residual prerequisite burden).',
}
RULES = {
    'core': 'Every transition calls the unchanged run_experiment/compare; reconstructed M2/M3 must equal the core within 1e-12, otherwise the run stops.',
    'unknown_levels': 'Unchanged core: unknown source=0, unknown target=4, missing target-role weight=1; groups excluded.',
    'graphs': 'Pinned V2 classification: G1 Original (51), G2 Strict Required (14), G3 Extended Required+Recommended (50); edge prerequisite->skill; transitive closure.',
    'lambda': 'lambda=1 is the main comparison (B2=M3 there). For lambda=0.5 and 2, M3 is not a union of level needs and B1-B2 is not an overcount; reported descriptively.',
    'overcount': 'Overcount = B1-B2, computed and summarized only at lambda=1; equals the weighted sum of min(direct, unmet) over overlapping skills.',
    'ranking': 'Per source over 13 targets; ascending score; Spearman on average ranks (null if a vector is constant); Top-K ties broken by target ID.',
    'verification_scope': 'All records including Unverified; no edge overrides; lexicographic Kahn.',
}


def _mean(values):
    values = [v for v in values if v is not None]
    return math.fsum(values) / len(values) if values else None


def transition_row(snapshot, graph, source, target, tau, lambda_):
    request = ExperimentRequest(source_profile=source, target_profile=target, version_id=snapshot.version.id,
        graph_configuration=graph, minimum_prerequisite_level=tau, lambda_=lambda_, algorithm='kahn',
        weight_source=WEIGHT_SOURCE, verification_scope='all')
    result = run_experiment(snapshot, request)
    parts = decompose(result, tau, lambda_)
    return {'graph': graph, 'tau': tau, 'lambda': lambda_, 'source_profile': source, 'target_profile': target,
            'M1': result['M1'], **parts, 'direct_skill_count': len(result['missing_skills']),
            'closure_skill_count': len(result['prerequisite_skills']),
            'unknown_source_count': len(result['unknown_source_skills']),
            'unknown_target_count': len(result['unknown_target_skills']),
            'fallback_weight_count': len(result['fallback_weight_skills'])}


def invariant_checks(rows):
    """Count violations; discrepancies are reported, never corrected in the model."""
    checks = {'B1_ge_M3': 0, 'B2_eq_M3_at_lambda_1': 0, 'B1_eq_B2_without_overlap_at_lambda_1': 0,
              'B1_minus_M3_eq_lambda_times_overlap': 0, 'M3_ge_B0': 0, 'zero_direct_gives_zero_scores': 0}
    tol = lambda *values: TOLERANCE * max(1.0, *map(abs, values))
    for r in rows:
        checks['B1_ge_M3'] += r['B1'] < r['M3'] - tol(r['B1'], r['M3'])
        checks['M3_ge_B0'] += r['M3'] < r['B0'] - tol(r['M3'], r['B0'])
        checks['B1_minus_M3_eq_lambda_times_overlap'] += abs(r['B1_minus_M3'] - r['lambda'] * r['weighted_overlap']) > tol(r['B1'], r['M3'])
        if r['lambda'] == MAIN_LAMBDA:
            checks['B2_eq_M3_at_lambda_1'] += abs(r['B2'] - r['M3']) > tol(r['B2'], r['M3'])
            if r['overlap_skill_count'] == 0:
                checks['B1_eq_B2_without_overlap_at_lambda_1'] += abs(r['B1'] - r['B2']) > tol(r['B1'], r['B2'])
        if r['direct_skill_count'] == 0:
            checks['zero_direct_gives_zero_scores'] += any(r[m] != 0 for m in METHODS)
    return {'rows_checked': len(rows), 'tolerance': TOLERANCE, 'violations': checks,
            'all_passed': not any(checks.values())}


def scenario_summary(rows, graph, tau, lambda_, configuration_hash):
    main = lambda_ == MAIN_LAMBDA
    overcount = [r['B1_minus_B2'] for r in rows]
    b1 = compare_rankings(rows, rows, 'B1', 'M3')
    b0 = compare_rankings(rows, rows, 'B0', 'M3')
    s, c = b1['summary'], b0['summary']
    return {'graph': graph, 'tau': tau, 'lambda': lambda_, 'configuration_hash': configuration_hash,
        'transitions': len(rows), **{f'mean_{m}': _mean([r[m] for r in rows]) for m in METHODS},
        'mean_overcount_B1_minus_B2': _mean(overcount) if main else None,
        'max_overcount_B1_minus_B2': max(overcount) if main else None,
        'positive_overcount_transitions': sum(v > TOLERANCE for v in overcount) if main else None,
        'mean_B1_minus_M3': _mean([r['B1_minus_M3'] for r in rows]),
        'transitions_with_overlap': sum(r['overlap_skill_count'] > 0 for r in rows),
        'mean_spearman_B1_M3': s['mean_spearman'], 'undefined_spearman_B1_M3_sources': s['undefined_spearman_sources'],
        'mean_top3_overlap_B1_M3': s['mean_top3_overlap'], 'mean_top5_overlap_B1_M3': s['mean_top5_overlap'],
        'top3_membership_changed_sources_B1_M3': s['top3_membership_changed_sources'],
        'top5_membership_changed_sources_B1_M3': s['top5_membership_changed_sources'],
        'mean_spearman_B0_M3': c['mean_spearman'], 'mean_top3_overlap_B0_M3': c['mean_top3_overlap'],
        'mean_top5_overlap_B0_M3': c['mean_top5_overlap'],
        'm3_interpretation': 'union of level needs (B2=M3)' if main else 'weighted residual burden; not a union of level needs'}, b1['sources']


def execute_experiment1b(snapshot, graphs=GRAPHS, taus=TAUS, lambdas=LAMBDAS):
    profiles = sorted(p.id for p in snapshot.profiles)
    if len(profiles) != 14:
        raise ValueError('Experiment 1b requires 14 profiles / 182 directed transitions')
    pairs = [(a, b) for a in profiles for b in profiles if a != b]
    configs = {g: graph_configuration(snapshot, g) for g in graphs}
    parameters = {'graphs': list(graphs), 'taus': list(taus), 'lambdas': list(lambdas), 'main_lambda': MAIN_LAMBDA,
                  'weight_source': WEIGHT_SOURCE, 'weight_rule': 'MAX(weight_0_1) after canonical skill mapping; explicit unit fallback unchanged',
                  'algorithm': 'kahn', 'verification_scope': 'all', 'profile_ids': profiles, 'top_k': [3, 5]}
    canonical = {'dataset': snapshot.version.id, 'record_hash': snapshot.metadata['record_hash'],
        'source_data_hash': digest(snapshot.version.manifest), 'classification_hash': snapshot.classification['classification_hash'],
        'configuration_hashes': {g: c['configuration_hash'] for g, c in configs.items()},
        'parameters': parameters, 'implementation': '1.1.0', 'analysis_version': PROTOCOL, 'experiment_kind': 'experiment1b'}
    rows, scenarios, rankings = [], [], []
    for graph in graphs:
        for tau in taus:
            for lambda_ in lambdas:
                cell = [transition_row(snapshot, graph, a, b, tau, lambda_) for a, b in pairs]
                summary, sources = scenario_summary(cell, graph, tau, lambda_, configs[graph]['configuration_hash'])
                scenarios.append(summary)
                rankings.extend({'graph': graph, 'tau': tau, 'lambda': lambda_, **s} for s in sources)
                rows.extend(cell)
    provenance = {**canonical, 'run_id': digest(canonical), 'title': TITLE, 'definitions': DEFINITIONS, 'rules': RULES,
        'input_manifest': snapshot.version.manifest, 'data_provenance': snapshot.metadata,
        'graph_summary': {g: {'edges': c['edge_count'], 'nodes': c['node_count'], 'relation_counts': c['relation_counts']} for g, c in configs.items()},
        'runtime': {'python': platform.python_version(), 'networkx': version('networkx'), 'numpy': version('numpy')},
        'warning': 'All inputs are preliminary/Unverified. Scores are model outputs, not factual transition difficulty; no claim about real career recommendation quality without independent validation.'}
    return {'provenance': provenance, 'scenario_count': len(scenarios), 'transition_count': len(rows),
            'scenarios': scenarios, 'transitions': rows, 'rankings': rankings, 'invariants': invariant_checks(rows)}


# ---------- exports ----------

def _csv(rows):
    fields = list(dict.fromkeys(k for r in rows for k in r))
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    writer.writerows({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v for k, v in r.items()} for r in rows)
    return stream.getvalue()


def _common(payload):
    p = payload['provenance']
    return {'run_id': p['run_id'], 'dataset_version': p['dataset'], 'record_hash': p['record_hash'],
            'source_data_hash': p['source_data_hash'], 'classification_hash': p['classification_hash'],
            'analysis_version': p['analysis_version'], 'input_status': 'Unverified'}


def summary_csv(payload):
    return _csv([{**_common(payload), **s} for s in payload['scenarios']])


def transitions_csv(payload):
    hashes = payload['provenance']['configuration_hashes']
    return _csv([{**_common(payload), 'configuration_hash': hashes[r['graph']], **r} for r in payload['transitions']])


def read_junit(path):
    """Summarize a pytest --junitxml file for the report; None when not supplied."""
    if path is None:
        return None
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == 'testsuite' else list(root.iter('testsuite'))
    total = {k: sum(int(s.get(k, 0)) for s in suites) for k in ('tests', 'failures', 'errors', 'skipped')}
    cases = []
    for case in root.iter('testcase'):
        status = next((child.tag for child in case if child.tag in ('failure', 'error', 'skipped')), 'passed')
        cases.append({'name': case.get('name'), 'status': status})
    return {**total, 'cases': cases}


def _fmt(value, digits=4):
    if value is None:
        return '—'
    if isinstance(value, float):
        return f'{value:.{digits}f}'
    return str(value)


def report_markdown(payload, input_sha256, output_sha256, junit=None):
    p, inv = payload['provenance'], payload['invariants']
    lines = [f"# {p['title']}", '',
        '> Входные данные предварительные (Unverified). Оценки — свойства модели, а не измерение фактической сложности перехода; '
        'выводы о превосходстве метода в реальных карьерных рекомендациях не делаются без независимой проверки.', '',
        '## Параметры', '',
        f"- Протокол: `{p['analysis_version']}`; реализация ядра: `{p['implementation']}`; run ID: `{p['run_id']}`",
        '- Графы: ' + ', '.join('%s (%d рёбер)' % (g, s['edges']) for g, s in p['graph_summary'].items()),
        f"- τ: {p['parameters']['taus']}; λ: {p['parameters']['lambdas']} (основное сравнение λ = 1)",
        f"- Профили: {len(p['parameters']['profile_ids'])}; переходов в сценарии: 182; сценариев: {payload['scenario_count']}; строк: {payload['transition_count']}",
        f"- Веса: `{p['parameters']['weight_source']}`, {p['parameters']['weight_rule']}; Kahn (лексикографический); scope: all", '',
        '## Определения методов', '']
    lines += [f'- **{k}** — {v}' for k, v in p['definitions'].items()]
    lines += ['', '## Версии входных данных и контрольные суммы', '',
        f"- Версия набора данных: `{p['dataset']}`", f"- record_hash: `{p['record_hash']}`",
        f"- source_data_hash: `{p['source_data_hash']}`", f"- classification_hash: `{p['classification_hash']}`"]
    lines += [f'- {g}: `{h}`' for g, h in p['configuration_hashes'].items()]
    lines += [f"- Среда: Python {p['runtime']['python']}, networkx {p['runtime']['networkx']}, numpy {p['runtime']['numpy']}", '',
        '| Входной файл | SHA-256 |', '|---|---|']
    lines += [f'| `{name}` | `{digest_}` |' for name, digest_ in sorted(input_sha256.items())]
    lines += ['', 'Входные файлы до и после расчёта совпали побайтно.', '', '| Выходной файл | SHA-256 |', '|---|---|']
    lines += [f'| `{name}` | `{digest_}` |' for name, digest_ in sorted(output_sha256.items())]
    lines += ['', 'Хеш самого отчёта и полный перечень приведены в `experiment1b-manifest.json`.', '',
        '## Результаты тестирования', '', f"### Проверки инвариантов на всех {inv['rows_checked']} строках (допуск {inv['tolerance']})", '',
        '| Инвариант | Нарушений |', '|---|---|']
    lines += [f'| `{k}` | {v} |' for k, v in inv['violations'].items()]
    lines += ['', 'Все инварианты выполнены.' if inv['all_passed'] else
              '**Обнаружены расхождения с математическими инвариантами. Модель не исправлялась; требуется отдельное согласование.**', '']
    if junit:
        lines += [f"### Автотесты pytest: {junit['tests']} тестов, ошибок {junit['failures'] + junit['errors']}, пропущено {junit['skipped']}", '',
                  '| Тест | Статус |', '|---|---|'] + [f"| `{c['name']}` | {c['status']} |" for c in junit['cases']] + ['']
    else:
        lines += ['### Автотесты pytest', '', 'Результаты не переданы (`--junit` не указан).', '']
    lines += ['## Итоговая сравнительная таблица (λ = 1)', '',
        '| G | τ | B0 | B1 | B2 | M3 | ср. B1−B2 | макс. B1−B2 | переходов B1−B2>0 | Spearman B1–M3 | Top-3 | Top-5 | ΔTop-3 | ΔTop-5 |',
        '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    main = [s for s in payload['scenarios'] if s['lambda'] == MAIN_LAMBDA]
    for s in main:
        lines.append('| ' + ' | '.join([s['graph'], _fmt(s['tau'], 0)] + [_fmt(s[f'mean_{m}']) for m in METHODS] + [
            _fmt(s['mean_overcount_B1_minus_B2']), _fmt(s['max_overcount_B1_minus_B2']), _fmt(s['positive_overcount_transitions']),
            _fmt(s['mean_spearman_B1_M3']), _fmt(s['mean_top3_overlap_B1_M3'], 3), _fmt(s['mean_top5_overlap_B1_M3'], 3),
            _fmt(s['top3_membership_changed_sources_B1_M3']), _fmt(s['top5_membership_changed_sources_B1_M3'])]) + ' |')
    lines += ['', 'ΔTop-K — число исходных профилей (из 14), у которых меняется состав Top-K при замене B1 на M3. '
              'Top-3/Top-5 — средняя доля совпадения.', '',
              '## Дополнительный анализ: λ = 0,5 и λ = 2', '',
              'При λ ≠ 1 M3 = M2 + λ·(остаточная нагрузка) уже **не** является объединённой потребностью в уровнях навыков, '
              'поэтому равенство B2 = M3 не ожидается, а B1 − B2 не трактуется как избыточное начисление. '
              'Сопоставляется B1 − M3 = λ · Σ w·min(direct, unmet)/4.', '',
              '| G | τ | λ | B0 | B1 | B2 | M3 | ср. B1−M3 | Spearman B1–M3 | Top-3 | Top-5 | ΔTop-3 | ΔTop-5 |',
              '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for s in payload['scenarios']:
        if s['lambda'] == MAIN_LAMBDA:
            continue
        lines.append('| ' + ' | '.join([s['graph'], _fmt(s['tau'], 0), _fmt(s['lambda'], 1)] + [_fmt(s[f'mean_{m}']) for m in METHODS] + [
            _fmt(s['mean_B1_minus_M3']), _fmt(s['mean_spearman_B1_M3']), _fmt(s['mean_top3_overlap_B1_M3'], 3),
            _fmt(s['mean_top5_overlap_B1_M3'], 3), _fmt(s['top3_membership_changed_sources_B1_M3']),
            _fmt(s['top5_membership_changed_sources_B1_M3'])]) + ' |')
    lines += ['', '## Интерпретация', ''] + interpretation(payload) + ['']
    return '\n'.join(lines)


def interpretation(payload):
    main = [s for s in payload['scenarios'] if s['lambda'] == MAIN_LAMBDA]
    inv = payload['invariants']
    if not main:
        return ['Сценарии с λ = 1 не рассчитывались; основное сравнение недоступно.']
    peak = max(s['max_overcount_B1_minus_B2'] for s in main)
    at_peak = ', '.join('%s τ = %s' % (s['graph'], _fmt(s['tau'], 0)) for s in main
                        if abs(s['max_overcount_B1_minus_B2'] - peak) <= TOLERANCE * max(1.0, peak))
    positive = [s['positive_overcount_transitions'] for s in main]
    spearman = [s['mean_spearman_B1_M3'] for s in main if s['mean_spearman_B1_M3'] is not None]
    top3 = [s['top3_membership_changed_sources_B1_M3'] for s in main]
    top5 = [s['top5_membership_changed_sources_B1_M3'] for s in main]
    text = [
        f"1. При λ = 1 равенство B2 = M3 {'выполнено во всех' if not inv['violations']['B2_eq_M3_at_lambda_1'] else 'нарушено в части'} "
        f"переходах: M3 совпадает с объединённой потребностью в уровнях навыков.",
        f"2. Наивный метод B1 начисляет перекрывающиеся единицы дважды. Число переходов с B1 − B2 > 0: {min(positive)}–{max(positive)} из 182 "
        f"в зависимости от конфигурации; максимальная разность {_fmt(peak)} достигается в конфигурациях: {at_peak}.",
        f"3. Средний Spearman между ранжированиями B1 и M3 по исходным профилям — от {_fmt(min(spearman, default=None))} до "
        f"{_fmt(max(spearman, default=None))}; состав Top-3 меняется у {min(top3)}–{max(top3)}, Top-5 — у {min(top5)}–{max(top5)} из 14 исходных профилей.",
        '4. Разница между B1 и M3 — это формальное свойство способа агрегации: B1 − M3 = λ·Σ w·min(direct, unmet)/4. '
        'Она показывает, насколько ранжирование чувствительно к повторному учёту, но не свидетельствует о том, '
        'какой метод лучше предсказывает реальную сложность перехода.',
        '5. Входные требования, веса и prerequisites предварительные (Unverified). Вывод о превосходстве M3 в реальных '
        'карьерных рекомендациях требует независимой экспертной или эмпирической проверки.']
    return text


def manifest(payload, input_sha256, output_files, junit=None):
    p = payload['provenance']
    return {'title': p['title'], 'analysis_version': p['analysis_version'], 'run_id': p['run_id'],
            'dataset': p['dataset'], 'record_hash': p['record_hash'], 'source_data_hash': p['source_data_hash'],
            'classification_hash': p['classification_hash'], 'configuration_hashes': p['configuration_hashes'],
            'parameters': p['parameters'], 'definitions': p['definitions'], 'rules': p['rules'],
            'runtime': p['runtime'], 'graph_summary': p['graph_summary'],
            'counts': {'scenarios': payload['scenario_count'], 'transitions': payload['transition_count'],
                       'source_rankings': len(payload['rankings'])},
            'invariants': payload['invariants'], 'pytest': {k: v for k, v in junit.items() if k != 'cases'} if junit else None,
            'input_manifest': p['input_manifest'], 'input_sha256': input_sha256, 'inputs_unchanged': True,
            'files': output_files, 'warning': p['warning']}
