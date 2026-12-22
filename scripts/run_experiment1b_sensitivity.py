"""Manual offline run of the Experiment 1b sensitivity extension (A0/A1/A2 unknown source levels).

Usage (from the repository root):
  .venv/bin/python scripts/run_experiment1b_sensitivity.py --output reports/experiment1b-sensitivity [--junit e1bs-junit.xml]

Imports ./datasets into an isolated in-memory SQLite database, runs 3 assumptions x 3 graphs x
4 tau x 182 transitions at lambda=1, writes four files into a NEW directory, checks that A0
reproduces the original E1b exactly and that inputs (datasets, graph JSON, original E1b
reports) are byte-identical before and after. No app, server, Docker or persistent DB.
Exit code 1 when an invariant fails or A0 does not reproduce E1b (files are still written).
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from app.services import experiment1b as e1b
from app.services import experiment1b_sensitivity as sens

BASELINE = ROOT / 'reports/experiment1b/experiment1b-transitions.csv'


def input_hashes():
    files = [p for folder in ('datasets', 'backend/app/research') for p in sorted((ROOT / folder).rglob('*'))
             if p.is_file() and p.suffix in ('.csv', '.json')]
    files += sorted((ROOT / 'reports/experiment1b').glob('*'))
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--output', type=Path, required=True, help='new directory; never overwritten')
    parser.add_argument('--junit', type=Path, help='pytest --junitxml file to include in the report')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Refusing to overwrite an existing directory')
    junit = e1b.read_junit(args.junit) if args.junit else None
    before = input_hashes()
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.db import Base
    from app.services.importer import import_dataset
    from app.services.experiments import load_snapshot
    start = time.perf_counter()
    engine = create_engine('sqlite://')
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as db:
        import_dataset(db, ROOT / 'datasets')
        payload = sens.execute_sensitivity(load_snapshot(db))
    engine.dispose()
    elapsed = time.perf_counter() - start
    baseline = sens.compare_with_baseline(payload, BASELINE.read_text(encoding='utf-8'))
    if input_hashes() != before:
        raise RuntimeError('Input integrity check failed: source files changed during the run')
    args.output.mkdir(parents=True, exist_ok=False)
    files = {}

    def write(name, text):
        raw = text.encode('utf-8')
        with (args.output / name).open('xb') as f:
            f.write(raw)
        files[name] = {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}

    write('experiment1b-sensitivity-summary.csv', sens.summary_csv(payload))
    write('experiment1b-sensitivity-transitions.csv', sens.transitions_csv(payload))
    write('experiment1b-sensitivity-report.md',
          sens.report_markdown(payload, before, {k: v['sha256'] for k, v in files.items()}, baseline, junit))
    manifest = sens.manifest(payload, before, files, baseline, junit) | {'compute_seconds': elapsed}
    write('experiment1b-sensitivity-manifest.json', json.dumps(manifest, ensure_ascii=False, indent=2, allow_nan=False))
    print(json.dumps({'run_id': payload['provenance']['run_id'], 'counts': manifest['counts'],
                      'invariants_passed': payload['invariants']['all_passed'], 'a0_reproduces_e1b': baseline,
                      'compute_seconds': round(elapsed, 1)}, indent=2))
    print(f'Experiment 1b sensitivity files: {args.output.resolve()}')
    return 0 if payload['invariants']['all_passed'] and baseline['identical'] else 1


if __name__ == '__main__':
    sys.exit(main())
