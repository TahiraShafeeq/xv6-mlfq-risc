#!/usr/bin/env python3
"""Negative tests mutate copies and must reject every invalid fixture."""
import argparse
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

ROOT=pathlib.Path(__file__).resolve().parents[1]


def main():
    ap=argparse.ArgumentParser();ap.add_argument('run',type=pathlib.Path);ap.add_argument('--output',type=pathlib.Path,required=True);a=ap.parse_args()
    a.output.mkdir(parents=True,exist_ok=False)
    baseline=json.loads((a.run/'manifest.json').read_text())
    results=[]
    for case in ['valid_control','wrong_prime','missing_boost','panic','timeout','missing_trial','wrong_policy','corrupted_metrics','missing_usertests_success','incorrect_final_queue']:
        d=a.output/case;d.mkdir();meta=json.loads(json.dumps(baseline))
        for r in meta['records']:shutil.copyfile(a.run/r['log'],d/r['log'])
        if case=='missing_trial':
            r=next(r for r in meta['records'] if r['kind']=='benchmark');meta['records'].remove(r)
        elif case!='valid_control':
            kind='functional' if case=='missing_boost' else 'stability' if case=='missing_usertests_success' else 'benchmark'
            r=next(r for r in meta['records'] if r['kind']==kind and (case!='missing_boost' or r['policy']=='MLFQ'))
            p=d/r['log'];text=p.read_text()
            if case=='wrong_prime':text=text.replace('primes=664579','primes=123')
            elif case=='missing_boost':text=text.replace('  [PASS] demoted hog was boosted back to queue 0\n','')
            elif case=='panic':text+='\nprefix without newline panic: injected\n'
            elif case=='timeout':text+='\nHOST FAILURE: TIMEOUT injected\n'
            elif case=='wrong_policy':text=text.replace('bench: scheduler = Round-Robin','bench: scheduler = MLFQ') if r['policy']=='RR' else text.replace('bench: scheduler = MLFQ','bench: scheduler = Round-Robin')
            elif case=='corrupted_metrics':text=re.sub(r'Q0=(\d+)',lambda m:f'Q0={int(m[1])+1}',text,count=1)
            elif case=='missing_usertests_success':text=text.replace('ALL TESTS PASSED','SUCCESS MARKER REMOVED')
            elif case=='incorrect_final_queue':text=re.sub(r'final_queue=\d+', 'final_queue=3',text,count=1)
            p.write_text(text);r['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
        (d/'manifest.json').write_text(json.dumps(meta,indent=2))
        p=subprocess.run([sys.executable,str(ROOT/'tools/summarize.py'),str(d)],capture_output=True,text=True)
        (d/'validator.log').write_text(p.stdout+p.stderr)
        ok=(p.returncode==0) if case=='valid_control' else (p.returncode!=0)
        results.append(dict(case=case,exit=p.returncode,expected_rejection=case!='valid_control',passed=ok))
    fake=a.output/'fake_qemu.py'
    fake.write_text('''#!/usr/bin/python3
import os,sys,time
mode=os.environ['FAKE_MODE']
pidpath=os.environ['PID_FILE']
with open(pidpath+'.tmp','w') as f:f.write(str(os.getpid()))
os.replace(pidpath+'.tmp',pidpath)
if mode=='boot_eof':print('boot failed',flush=True);sys.exit(2)
if mode=='boot_timeout':time.sleep(30);sys.exit(0)
print('$ ',end='',flush=True)
line=sys.stdin.readline();token=line.split()[1]
if mode=='eof':sys.exit(0)
if mode=='panic':print('\\npanic: injected',flush=True);time.sleep(30)
if mode=='timeout':time.sleep(30)
if mode not in ['missing_status','panic','timeout']:
 status=1 if mode=='child_failure' else 0
 print(f'\\n__XV6_STATUS_{token}__={status}',flush=True)
 if mode=='duplicate_status':print(f'__XV6_STATUS_{token}__={status}',flush=True)
print('$ ',end='',flush=True)
for line in sys.stdin:pass
''');fake.chmod(0o755)
    for mode in ['valid','boot_eof','boot_timeout','eof','panic','timeout','child_failure','missing_status','duplicate_status']:
        env=os.environ.copy();pidfile=a.output/(mode+'.pid');env.update(QEMU=str(fake),FAKE_MODE=mode,BOOT_TIMEOUT='2',PID_FILE=str(pidfile))
        p=subprocess.run([sys.executable,str(ROOT/'tools/xv6run.py'),'unused','unused','.3','echo test'],env=env,capture_output=True,text=True,timeout=8)
        (a.output/(mode+'_runner.log')).write_text(p.stdout+p.stderr)
        alive=False
        if pidfile.exists():
            try:os.kill(int(pidfile.read_text()),0);alive=True
            except ProcessLookupError:pass
        ok=((p.returncode==0) if mode=='valid' else p.returncode!=0) and not alive
        results.append(dict(case='runner_'+mode,exit=p.returncode,qemu_left_running=alive,passed=ok))
    (a.output/'results.json').write_text(json.dumps(results,indent=2))
    for r in results:print(('PASS' if r['passed'] else 'FAIL'),r['case'],r['exit'])
    return 0 if all(r['passed'] for r in results) else 1


if __name__=='__main__':sys.exit(main())
