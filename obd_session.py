"""Decode a timestamped OBD-II replay, track PID coverage, reject invalid frames, and report latest readings and rolling statistics."""
from collections import defaultdict
from obd_codec import decode

def base_run(data):
    metrics = defaultdict(list)
    errors = []
    timeline = []
    for row in sorted(data['frames'], key=lambda r: r['time']):
        try:
            name, value = decode(row['hex'])
            metrics[name].append(value)
            timeline.append({'time': row['time'], 'metric': name, 'value': value})
        except (ValueError, IndexError) as exc:
            errors.append({'time': row['time'], 'reason': str(exc)})
    return {'timeline': timeline, 'metrics': {k: {'latest': v[-1], 'min': min(v), 'max': max(v), 'mean': round(sum(v) / len(v), 2)} for k, v in metrics.items()}, 'invalid': errors}


from signal_resampler import analyze as engineering_analysis

def run(data):
    """Execute core and independent engineering analyses on a shared scenario."""
    report = base_run(data)
    return {**report, "engineering_analysis": engineering_analysis(data)}
