#!/usr/bin/env python3
"""Validate a timestamped run and report measured results without speed thresholds."""
import json
import pathlib
import statistics as st
import sys
from evidence import EvidenceError, validate_run


def summarize(path):
    root=pathlib.Path(path)
    try:
        meta,runs=validate_run(root)
        lines=['# Verified post-fix results','', 'VERDICT: ALL REQUESTED CHECKS PASSED','',
               'Eligibility was fixed before execution: checked zero child statuses, correct inputs/answers, complete metrics and no execution failures. No dispatch-count cutoff, speed threshold or outcome-based retry.', '',
               '| Trial | Policy | CPU elapsed ticks | I/O elapsed ticks | CPU charged ticks | I/O charged ticks | CPU ms | I/O ms | CPU dispatches | I/O dispatches | CPU final Q | I/O final Q | Release wall | Total wall |',
               '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for policy,rr in runs.items():
            for i,r in enumerate(rr,1):
                lines.append(f"| {i} | {policy} | {r['cpu'][0]} | {r['io']} | {r['cpu_ticks'][0]} | {r['io_ticks']} | {r['cpu_ms'][0]} | {r['io_ms']} | {r['cpu_sched'][0]} | {r['io_sched']} | {r['cpu_final'][0]} | {r['io_final']} | {r['release_wall']} | {r['wall']} |")
        stats={}
        lines+=['','| Metric | RR mean (range; sample SD) | MLFQ mean (range; sample SD) |','|---|---|---|']
        for metric in ['cpu','io','wall','release_wall']:
            cells=[]
            for policy,rr in runs.items():
                vals=[r[metric][0] if metric=='cpu' else r[metric] for r in rr]
                d=dict(mean=st.mean(vals),min=min(vals),max=max(vals),sd=st.stdev(vals))
                stats.setdefault(policy,{})[metric]=d
                cells.append(f"{d['mean']:.3f} ({d['min']}–{d['max']}; {d['sd']:.3f})")
            lines.append('| '+metric+' | '+' | '.join(cells)+' |')
        speed=stats['RR']['io']['mean']/stats['MLFQ']['io']['mean'] if stats['MLFQ']['io']['mean'] else None
        change=(stats['MLFQ']['cpu']['mean']/stats['RR']['cpu']['mean']-1)*100
        lines+=['',f'Ratio of I/O means: {speed:.3f}x; CPU elapsed change: {change:+.3f}%. Calculated before rounding.',
                '', 'All final queues are reported as actually measured. Boosting can legitimately leave a CPU hog in Q0 or Q1 at exit. CPU ms means elapsed scheduled rdtime, including the active dispatch; it is not exact retired CPU cycles.',
                '', 'Per-app elapsed starts at the shared post-exec release timestamp and ends after computation/file cleanup, before reporting. Release wall ends after child output/draining and reap; total wall also includes setup. A nominal tick is 100ms. Runnable wait and disk sleep were not separately measured.', '',
                'Stability: '+('MLFQ usertests -q passed on 1 and 3 CPUs.' if meta['stability'] else 'NOT RUN (not requested).'),
                'Slow regression tests: NOT RUN by this suite. Finite stress is not a mathematical proof of race freedom.',
                'RR is the instrumented project baseline, not a verified untouched upstream checkout.']
        (root/'metrics.json').write_text(json.dumps(dict(trials=runs,statistics=stats,io_ratio=speed,cpu_change_percent=change),indent=2))
        (root/'SUMMARY.md').write_text('\n'.join(lines)+'\n')
        print('\n'.join(lines));return 0
    except (EvidenceError,OSError,ValueError,KeyError,TypeError) as error:
        text=f'# Verification failed\n\nVERDICT: FAILED — {error}\n'
        if root.is_dir():(root/'SUMMARY.md').write_text(text)
        print(text);return 1


if __name__=='__main__':
    sys.exit(summarize(sys.argv[1] if len(sys.argv)>1 else 'results'))
