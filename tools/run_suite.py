#!/usr/bin/env python3
"""Isolated images, immutable timestamped evidence, explicit executable/statuses."""
import argparse
import datetime
import fcntl
import hashlib
import json
import os
import pathlib
import re
import shutil
import signal
import subprocess
import sys
from summarize import summarize

ROOT=pathlib.Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--full',action='store_true',help='also run usertests -q on 1/3 CPUs')
    parser.add_argument('--output',type=pathlib.Path)
    parser.add_argument('--trials',type=int,default=int(os.environ.get('TRIALS','3')))
    a=parser.parse_args()
    if a.trials<3:parser.error('at least three trials per policy required')
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out=(a.output or ROOT/'results'/'runs'/stamp).resolve()
    if ROOT not in out.parents:parser.error('output must be inside the project')
    out.mkdir(parents=True,exist_ok=False)
    env=os.environ.copy()
    q=env.get('QEMU')
    if not q:
        custom=pathlib.Path.home()/'qemu-local/bin/qemu-system-riscv64'
        q=str(custom) if custom.exists() else 'qemu-system-riscv64'
    q=shutil.which(q)
    if not q:raise RuntimeError('QEMU executable missing')
    env['QEMU']=q;env['CPUS']='1'
    version=subprocess.check_output([q,'--version'],text=True).splitlines()[0]
    v=re.search(r'version (\d+)\.(\d+)',version)
    if not v or tuple(map(int,v.groups()))<(7,2):raise RuntimeError('QEMU >=7.2 required')
    if shutil.disk_usage(ROOT).free<2*1024**3:raise RuntimeError('need at least 2GiB free')
    lock=open(ROOT/'.test-run.lock','w')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    source={}
    for d in ['kernel','user','tools','mkfs']:
        for p in (ROOT/d).glob('*'):
            if p.suffix in ['.c','.h','.S','.py','.sh','.pl','.ld'] and p.name!='usys.S':
                source[str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
    source['Makefile']=hashlib.sha256((ROOT/'Makefile').read_bytes()).hexdigest()
    meta=dict(schema=1,completed=False,trials=a.trials,stability=a.full,qemu=q,
              environment=dict(qemu=version,gcc=subprocess.check_output(['riscv64-linux-gnu-gcc','--version'],text=True).splitlines()[0],
                               uname=subprocess.check_output(['uname','-a'],text=True).strip(),
                               cpu=subprocess.check_output(['lscpu'],text=True)),source_hashes=source,records=[])
    def save():
        p=out/'manifest.tmp';p.write_text(json.dumps(meta,indent=2));p.replace(out/'manifest.json')
    save()
    def execute(args,kind,policy,n=1,label=None,command=None,timeout=900):
        log=label or f'{kind}_{policy}_{n}cpu.log'
        print(f'RUN {log}: {command or " ".join(args)}',flush=True)
        e=env.copy();e['CPUS']=str(n)
        with (out/log).open('wb') as f:
            try:
                p=subprocess.Popen(args,cwd=ROOT,env=e,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
                try:
                    code=p.wait(timeout=timeout)
                except BaseException:
                    os.killpg(p.pid,signal.SIGKILL)
                    p.wait()
                    raise
            except subprocess.TimeoutExpired:
                f.write(b'\nAUDIT HOST TIMEOUT\n');code=124
        data=(out/log).read_bytes()
        meta['records'].append(dict(kind=kind,policy=policy,cpus=n,command=command or '',log=log,returncode=code,sha256=hashlib.sha256(data).hexdigest()))
        save()
        if code:raise RuntimeError(f'{log} failed status {code}')
    def guest(kind,policy,command,n=1,label=None):
        # Each invocation starts with the same freshly built policy filesystem.
        image=out/f'active_{policy}_{n}.img';shutil.copyfile(out/f'base_{policy}.img',image)
        execute([sys.executable,'tools/xv6run.py',str(out/f'kernel_{policy}'),str(image),'720',command],kind,policy,n,label,command,timeout=810)
    try:
        for policy in ['RR','MLFQ']:
            with (out/f'clean_{policy}.log').open('wb') as log:
                subprocess.run(['make','clean'],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
            execute(['make','-j2',f'SCHED={policy}',f'QEMU={q}','kernel/kernel','fs.img'],'build',policy)
            shutil.copyfile(ROOT/'kernel/kernel',out/f'kernel_{policy}')
            shutil.copyfile(ROOT/'fs.img',out/f'base_{policy}.img')
            guest('functional',policy,'proctest long')
            guest('demo',policy,'mlfqtest 130')
            guest('stress',policy,'schedcheck')
        for n in [2,3]:guest('stress','MLFQ','schedcheck',n)
        # Alternate policy order by trial; no result-based retries.
        for i in range(1,a.trials+1):
            for policy in (['RR','MLFQ'] if i%2 else ['MLFQ','RR']):
                guest('benchmark',policy,'bench',label=f'benchmark_{policy}_trial{i}.log')
        for policy in ['RR','MLFQ']:guest('two_hogs',policy,'bench 10000000 20 2')
        if a.full:
            for n in [1,3]:guest('stability','MLFQ','usertests -q',n)
        meta['completed']=True;save()
    except Exception as error:
        meta['error']=str(error);save();print(f'RUN FAILED: {error}',flush=True)
    finally:
        result=summarize(out)
        print(f'EVIDENCE: {out}',flush=True)
    return result


if __name__=='__main__':
    try:sys.exit(main())
    except Exception as error:print(f'RUN FAILED: {error}',file=sys.stderr);sys.exit(1)
