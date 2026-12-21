"""Experiment 1b: control methods derived from an unchanged compare() result.

No threshold, weight, closure or unknown-level rule is re-implemented here: every
quantity is read from compare()'s per-skill ``details`` rows. The only derived value
is the prerequisite need ``unmet(s) = max(0, tau - known(s))`` for closure skills,
which compare() computes internally; ``verify_against_core`` proves the derivation
matches the core (additional == max(0, unmet - direct) for every row, and the
reconstructed M2/M3 equal the core's values).

B0 = M2 (core)
B1 = M2 + lambda * sum_{s in closure} w(s) * unmet(s) / 4          (naive, no overlap exclusion)
B2 = sum_{s in direct U closure} w(s) * max(direct(s), unmet(s)) / 4  (union; lambda-free)
M3 = core M3 = M2 + lambda * sum w(s) * max(0, unmet(s) - direct(s)) / 4
"""
import math
from .models import MAX_LEVEL

TOLERANCE = 1e-12


class CoreMismatch(ValueError):
    """The derivation disagrees with the unchanged core; never 'fixed' silently."""


def prerequisite_need(row, tau):
    if not row['is_prerequisite']:
        return 0.0
    known = row['known_level']
    # Same rule as compare(): an unknown source level is the explicit lower bound 0.
    return max(0.0, tau - (0.0 if known is None else known))


def _close(a, b):
    return math.isclose(a, b, rel_tol=TOLERANCE, abs_tol=TOLERANCE)


def verify_against_core(result, tau, lambda_):
    for row in result['details']:
        expected = max(0.0, prerequisite_need(row, tau) - row['direct_deficit'])
        if not _close(row['additional_deficit'], expected):
            raise CoreMismatch(f"additional deficit of {row['skill_id']} differs from max(0, unmet - direct)")
    m2 = math.fsum(r['weight'] * r['direct_deficit'] for r in result['details']) / MAX_LEVEL
    burden = math.fsum(r['weight'] * r['additional_deficit'] for r in result['details']) / MAX_LEVEL
    if not _close(m2, result['M2']) or not _close(m2 + lambda_ * burden, result['M3']):
        raise CoreMismatch('Reconstructed M2/M3 differ from the core result')


def decompose(result, tau, lambda_):
    """Return B0/B1/B2/M3 and overlap diagnostics for one compare() result."""
    verify_against_core(result, tau, lambda_)
    rows = result['details']
    need = {r['skill_id']: prerequisite_need(r, tau) for r in rows}
    full_burden = math.fsum(r['weight'] * need[r['skill_id']] for r in rows) / MAX_LEVEL
    union = math.fsum(r['weight'] * max(r['direct_deficit'], need[r['skill_id']]) for r in rows) / MAX_LEVEL
    overlap = sorted(r['skill_id'] for r in rows if r['direct_deficit'] > 0 and need[r['skill_id']] > 0)
    overlap_units = math.fsum(r['weight'] * min(r['direct_deficit'], need[r['skill_id']])
                              for r in rows if r['skill_id'] in set(overlap)) / MAX_LEVEL
    b1 = result['M2'] + lambda_ * full_burden
    return {'B0': result['M2'], 'B1': b1, 'B2': union, 'M3': result['M3'],
            'full_prerequisite_burden': full_burden, 'residual_prerequisite_burden': result['prerequisite_burden'],
            'B1_minus_B2': b1 - union, 'B1_minus_M3': b1 - result['M3'], 'B2_minus_M3': union - result['M3'],
            'weighted_overlap': overlap_units, 'overlap_skills': overlap, 'overlap_skill_count': len(overlap)}
