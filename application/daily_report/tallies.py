"""Aggregate retained scorecards without scoring missing observations."""
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from .report import SAST


def summarize(snapshots, current):
    grouped = {key: defaultdict(list) for key in ('tier', 'share', 'time_of_day')}
    seen = set()
    for report in [*snapshots, current]:
        for row in report.get('scorecard', []):
            key = (row.get('id'), row.get('instrument'), row.get('observed_at'))
            if key in seen:
                continue
            seen.add(key)
            try:
                observed = datetime.fromisoformat(row['observed_at'].replace('Z', '+00:00'))
                if observed.utcoffset() is None:
                    raise ValueError('unknown time zone')
                hour = observed.astimezone(SAST).strftime('%H:00')
            except (ValueError, KeyError, TypeError, AttributeError):
                hour = 'unknown'
            for group, value in (('tier', row.get('tier') or 'UNKNOWN'),
                                 ('share', row.get('instrument') or 'UNKNOWN'), ('time_of_day', hour)):
                grouped[group][value].append(row)
    result = {}
    for kind, groups in grouped.items():
        result[kind] = {}
        for label, rows in sorted(groups.items()):
            counts = {name: 0 for name in ('RAN', 'STOPPED', 'FIZZLED', 'NO DATA')}
            ambiguous = 0
            best, worst, best_rand, worst_rand = [], [], [], []
            for row in rows:
                outcome = row.get('outcome')
                if outcome == 'AMBIGUOUS':
                    ambiguous += 1
                    outcome = 'STOPPED'
                if outcome not in counts:
                    outcome = 'NO DATA'
                counts[outcome] += 1
                if outcome == 'NO DATA':
                    continue
                try:
                    b, w = Decimal(str(row['best_r'])), Decimal(str(row['worst_r']))
                    if b.is_finite() and w.is_finite():
                        best.append(b); worst.append(w)
                except (InvalidOperation, TypeError, KeyError):
                    pass
                try:
                    b, w = Decimal(str(row['best_rand'])), Decimal(str(row['worst_rand']))
                    if b.is_finite() and w.is_finite():
                        best_rand.append(b); worst_rand.append(w)
                except (InvalidOperation, TypeError, KeyError):
                    pass
            scored = len(rows) - counts['NO DATA']
            result[kind][label] = {'count': len(rows), 'scored': scored, 'outcomes': counts,
                                  'ambiguous_in_stopped': ambiguous,
                                  'average_best_r': str(sum(best)/len(best)) if best else None,
                                  'average_worst_r': str(sum(worst)/len(worst)) if worst else None,
                                  'average_best_rand': str(sum(best_rand)/len(best_rand)) if best_rand else None,
                                  'average_worst_rand': str(sum(worst_rand)/len(worst_rand)) if worst_rand else None,
                                  'qualification': 'too few to judge' if scored < 30 else 'descriptive only'}
    return result
