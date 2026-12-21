"""Manual offline run of Experiment 1b. No app, HTTP, browser or persistent DB.

Usage (from the repository root):
  .venv/bin/python scripts/run_experiment1b.py --output reports/experiment1b [--junit e1b-junit.xml]

Imports ./datasets into an isolated in-memory SQLite database, runs the full protocol
(3 graphs x 4 tau x 3 lambda x 182 transitions), writes four files into a NEW directory,
and verifies that input files are byte-identical before and after the run.
Exit code 1 when a mathematical invariant is violated (files are still written for review).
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

INPUT_FOLDERS = ('datasets', 'backend/app/research')


def input_hashes():
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for folder in INPUT_FOLDERS for p in sorted((ROOT / folder).rglob('*'))
            if p.is_file() and p.suffix in ('.csv', '.json')}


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
        payload = e1b.execute_experiment1b(load_snapshot(db))
    engine.dispose()
    elapsed = time.perf_counter() - start
    if input_hashes() != before:
        raise RuntimeError('Input integrity check failed: source files changed during the run')
    args.output.mkdir(parents=True, exist_ok=False)
    files = {}

    def write(name, text):
        raw = text.encode('utf-8')
        with (args.output / name).open('xb') as f:
            f.write(raw)
        files[name] = {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}

    write('experiment1b-summary.csv', e1b.summary_csv(payload))
    write('experiment1b-transitions.csv', e1b.transitions_csv(payload))
    write('experiment1b-report.md', e1b.report_markdown(payload, before, {k: v['sha256'] for k, v in files.items()}, junit))
    manifest = e1b.manifest(payload, before, files, junit) | {'compute_seconds': elapsed}
    write('experiment1b-manifest.json', json.dumps(manifest, ensure_ascii=False, indent=2, allow_nan=False))
    print(json.dumps({'run_id': payload['provenance']['run_id'], 'counts': manifest['counts'],
                      'invariants': payload['invariants'], 'compute_seconds': round(elapsed, 1)}, indent=2))
    print(f'Experiment 1b files: {args.output.resolve()}')
    return 0 if payload['invariants']['all_passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
