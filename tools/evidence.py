"""Strict evidence validation; performance outcome is never an eligibility rule."""
import collections
import hashlib
import json
import pathlib
import re
import statistics

BASE_ASSERTIONS = [
 'getprocinfo(own pid) succeeds','returned pid matches getpid()',
 'returned name is "proctest"','policy field matches build',
 'unknown pid returns -1','pid 0 returns -1','negative pid returns -1',
 'bad user pointer returns -1 (no kernel panic)',
 'cpu_ticks grows while computing','cpu_ticks grew by about the 3 ticks burned',
 'cpu_time (elapsed scheduled time) grows','sched_count never decreases',
 'sched_count grows after sleeping and being rescheduled',
 'sum of ticks_at_level[] equals cpu_ticks','forked child starts in queue 0',
 'I/O-style process stayed in queue 0 for its whole life',
 "parent can read the child's info by pid",'child has accumulated CPU ticks',
 'info for a reaped process is gone (-1)']
CPU_RE = re.compile(r'\[cpubound\] pid=(\d+) primes=(\d+) elapsed=(\d+) ticks \| cpu_ticks=(\d+) cpu_ms=(\d+) sched=(\d+) final_queue=(\d+) \(ticks per queue: Q0=(\d+) Q1=(\d+) Q2=(\d+)\)')
IO_RE = re.compile(r'\[iobound \] pid=(\d+) iterations=(\d+) elapsed=(\d+) ticks \| cpu_ticks=(\d+) cpu_ms=(\d+) sched=(\d+) final_queue=(\d+) \(ticks per queue: Q0=(\d+) Q1=(\d+) Q2=(\d+)\)')
FAIL_RE = re.compile(r'(?im)\bpanic:|^\s*(?:panic:|kernel panic\b|HOST FAILURE:|\*\*\*.*TIMEOUT)|\[FAIL\]|CHECK FAIL:|(?m:^TESTS FAILED)|(?m:^AUDIT HOST TIMEOUT)')


class EvidenceError(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise EvidenceError(message)


def clean(text):
    require(not FAIL_RE.search(text), 'failure/panic/timeout marker in output')


def functional(text, policy):
    clean(text)
    expected = BASE_ASSERTIONS + (['hog reached the lowest queue (Q2)',
        'busy child has been demoted below Q0','demoted hog was boosted back to queue 0']
        if policy == 'MLFQ' else ['round-robin never changes priority'])
    observed = re.findall(r'(?m)^  \[PASS\] (.+)$', text)
    require(collections.Counter(observed) == collections.Counter(expected),
            f'{policy}: exact named functional assertions missing, duplicated or unexpected')
    name = 'MLFQ' if policy == 'MLFQ' else 'Round-Robin'
    require(f'proctest: kernel scheduler = {name}' in text, 'wrong functional policy')
    require(text.count('proctest: ALL TESTS PASSED') == 1, 'missing functional completion')


def benchmark(text, policy, limit=10000000, iters=20, hogs=1):
    clean(text)
    name = 'MLFQ' if policy == 'MLFQ' else 'Round-Robin'
    require(f'bench: scheduler = {name}, {hogs} cpubound({limit}) + 1 iobound({iters}) barrier release' in text,
            'wrong benchmark policy/workload identity')
    cpu = [tuple(map(int,m.groups())) for m in CPU_RE.finditer(text)]
    io = [tuple(map(int,m.groups())) for m in IO_RE.finditer(text)]
    require(len(cpu) == hogs and len(io) == 1, 'missing/duplicate workload output')
    expected = {10000000:664579, 1000000:78498, 100000:9592}.get(limit)
    require(expected is not None, 'prime result for input not independently specified')
    for row in cpu + io:
        pid, answer, elapsed, ticks, ms, dispatch, q, q0,q1,q2 = row
        require(pid > 0 and dispatch > 0 and 0 <= q <= 2, 'invalid PID/dispatch/final queue')
        require(q0+q1+q2 == ticks, 'corrupted tick histogram')
        if policy == 'RR':
            require(q == 0 and q1 == 0 and q2 == 0, 'RR priority metrics invalid')
    require(len({r[0] for r in cpu+io}) == hogs+1, 'duplicate workload PIDs')
    require(all(r[1] == expected for r in cpu), 'incorrect prime count')
    require(io[0][1] == iters, 'wrong I/O iteration count')
    require(f'bench: COMPLETE children={hogs+1} statuses=0' in text, 'missing benchmark checked-child completion')
    wall = re.findall(r'(?m)^bench: total wall time = (\d+) ticks$',text)
    release = re.findall(r'(?m)^bench: release wall time = (\d+) ticks$',text)
    require(len(wall) == len(release) == 1, 'missing wall metrics')
    wall, release = int(wall[0]),int(release[0])
    require(wall >= release >= max(r[2] for r in cpu+io), 'inconsistent completion/wall metrics')
    return dict(cpu=[r[2] for r in cpu], io=io[0][2], cpu_ticks=[r[3] for r in cpu],
                io_ticks=io[0][3],cpu_ms=[r[4] for r in cpu],io_ms=io[0][4],
                cpu_sched=[r[5] for r in cpu],io_sched=io[0][5],
                cpu_final=[r[6] for r in cpu],io_final=io[0][6],wall=wall,release_wall=release)


def validate_run(directory):
    root = pathlib.Path(directory)
    meta = json.loads((root/'manifest.json').read_text())
    require(meta.get('schema') == 1 and meta.get('completed') is True, 'run incomplete or wrong manifest schema')
    require(meta.get('trials',0) >= 3, 'at least three planned trials required')
    records = meta.get('records',[])
    require(records, 'no execution records')
    parsed = {'RR':[],'MLFQ':[]}
    seen = collections.Counter()
    logs = set()
    for row in records:
        require(row['returncode'] == 0, f"failed execution: {row['log']}")
        require(row['log'] not in logs, 'duplicate log record')
        logs.add(row['log'])
        p = (root/row['log']).resolve()
        require(root.resolve() in p.parents, 'log outside run directory')
        data = p.read_bytes()
        require(hashlib.sha256(data).hexdigest() == row['sha256'], 'log hash mismatch')
        text = data.decode(errors='replace').replace('\r','')
        clean(text)
        kind,policy = row['kind'],row['policy']
        require(policy in ['RR','MLFQ'], 'unknown policy')
        seen[(kind,policy,row['cpus'])] += 1
        if kind != 'build':
            require(f"HOST VERIFIED: command={row['command']} status=0" in text, 'missing host-verified guest status')
        if kind == 'functional':
            functional(text,policy)
        elif kind == 'benchmark':
            require(row['cpus'] == 1, 'benchmark CPU configuration differs')
            parsed[policy].append(benchmark(text,policy))
        elif kind == 'two_hogs':
            benchmark(text,policy,10000000,20,2)
        elif kind == 'stress':
            require(f'schedcheck: policy={policy}' in text and 'schedcheck: COMPLETE failures=0' in text,
                    'incomplete/wrong-policy focused stress')
        elif kind == 'stability':
            require(text.count('ALL TESTS PASSED') == 1, 'missing stability success')
        elif kind == 'demo':
            rows = re.findall(r'(?m)^\s*\d+ \|\s+Q(\d)\s+\d+\s+\d+ \|\s+Q(\d)\s+\d+\s+\d+',text)
            require(len(rows) >= 10 and '\ndone\n' in text, 'incomplete demo')
            require(all(i == '0' for _,i in rows), 'interactive demo priority changed')
            require(any(h=='2' for h,_ in rows) if policy=='MLFQ' else all(h=='0' for h,_ in rows), 'demo policy behavior mismatch')
        elif kind not in ['build']:
            raise EvidenceError('unknown execution record type')
    for policy in ['RR','MLFQ']:
        for kind in ['build','functional','demo','two_hogs']:
            require(seen[(kind,policy,1)] == 1, f'missing/duplicate {policy} {kind}')
        require(seen[('benchmark',policy,1)] == meta['trials'], 'missing or duplicate benchmark trial')
        require(all(f'benchmark_{policy}_trial{i}.log' in logs for i in range(1,meta['trials']+1)), 'missing numbered trial')
    for n in [1,2,3]:
        require(seen[('stress','MLFQ',n)] == 1, f'missing focused stress {n} CPUs')
    require(seen[('stress','RR',1)] == 1,'missing RR focused stress')
    if meta.get('stability'):
        for n in [1,3]:
            require(seen[('stability','MLFQ',n)] == 1,'missing stability log')
    else:
        require(not any(k[0]=='stability' for k in seen),'undeclared stability evidence')
    return meta,parsed
