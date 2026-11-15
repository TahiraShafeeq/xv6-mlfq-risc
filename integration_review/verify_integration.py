#!/usr/bin/env python3
"""Repeatable destination-only post-suite integration checks."""
import hashlib,json,os,pathlib,shutil,subprocess,sys,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/'integration_review/local'
RUN=OUT/'run_verified'
records=[]
env=os.environ.copy()
env['QEMU']=str(pathlib.Path.home()/'qemu-local/bin/qemu-system-riscv64')
def execute(name,args,cwd=ROOT,expected=0,extra=None,timeout=900):
    e=env.copy()
    if extra:e.update(extra)
    log=OUT/(name+'.log')
    with log.open('wb') as f:
        p=subprocess.run(args,cwd=cwd,env=e,stdout=f,stderr=subprocess.STDOUT,timeout=timeout)
    ok=p.returncode==expected if isinstance(expected,int) else p.returncode!=0
    records.append(dict(name=name,command=args,exit=p.returncode,passed=ok,log=log.name,sha256=hashlib.sha256(log.read_bytes()).hexdigest()))
    (OUT/'post_checks.json').write_text(json.dumps(records,indent=2))
    print(name,p.returncode,'PASS' if ok else 'FAIL',flush=True)
    if not ok:raise RuntimeError(name+' failed')
    return log
def guest(name,command,expected=0,cpus=1,kernel=None,image=None,cwd=ROOT):
    image=image or OUT/(name+'.img')
    if not image.exists():shutil.copyfile(RUN/'base_MLFQ.img',image)
    return execute(name,[sys.executable,str(ROOT/'tools/xv6run.py'),str(kernel or RUN/'kernel_MLFQ'),str(image),'180',command],cwd,expected,dict(CPUS=str(cpus)))
def main():
    meta=json.loads((RUN/'manifest.json').read_text())
    assert meta['completed']
    execute('negative_automation',[sys.executable,'tools/test_automation.py',str(RUN),'--output',str(OUT/'negative_automation')])
    fake=OUT/'negative_automation/fake_qemu.py'
    inline=OUT/'inline_panic_qemu.py'
    inline.write_text(fake.read_text().replace('panic: injected','prefix without newline panic: injected'))
    inline.chmod(0o755)
    pidfile=OUT/'inline_panic.pid'
    execute('inline_panic_runner',[sys.executable,'tools/xv6run.py','unused','unused','.3','echo test'],expected='nonzero',extra=dict(QEMU=str(inline),FAKE_MODE='panic',BOOT_TIMEOUT='2',PID_FILE=str(pidfile)))
    if pidfile.exists():
        try:os.kill(int(pidfile.read_text()),0)
        except ProcessLookupError:pass
        else:raise RuntimeError('inline-panic fake QEMU remained running')
    guest('standalone_cpu','cpubound 1000000')
    guest('standalone_io','iobound 20')
    for i,cmd in enumerate(['cpubound -1','cpubound 9999999999999999999','iobound 0','mlfqtest 0','proctest junk','bench --fail-exec','bench --fail-fork','missing_program']):
        guest('negative_guest_'+str(i),cmd,expected='nonzero')
    guest('four_hogs','bench 100000 2 4')
    guest('mixed_3cpu','bench 1000000 10 2',cpus=3)
    for policy in ['RR','MLFQ','RR']:
        name='switch_'+policy+'_'+str(len(records))
        execute(name,['make','-j2','SCHED='+policy,'kernel/kernel','fs.img'])
        image=OUT/(name+'.img');shutil.copyfile(ROOT/'fs.img',image)
        guest(name+'_boot','proctest long',kernel=ROOT/'kernel/kernel',image=image)
    before={str(p):p.stat().st_mtime_ns for p in list((ROOT/'kernel').glob('*.o'))+list((ROOT/'user').glob('*.o'))}
    execute('unchanged_incremental',['make','-j2','SCHED=RR','kernel/kernel','fs.img'])
    assert all(pathlib.Path(n).stat().st_mtime_ns==v for n,v in before.items())
    execute('invalid_policy',['make','SCHED=INVALID','kernel/kernel'],expected='nonzero')
    execute('compiler_failure',['make','-B','CC=false','SCHED=RR','kernel/proc.o'],expected='nonzero')
    formatter=pathlib.Path(os.environ['CLANG_FORMAT'])
    inputs=list((ROOT/'kernel').glob('*.c'))+list((ROOT/'kernel').glob('*.h'))+list((ROOT/'user').glob('*.c'))+list((ROOT/'user').glob('*.h'))+[ROOT/'mkfs/mkfs.c']
    execute('format_dry_run',[str(formatter),'--dry-run','--Werror']+list(map(str,inputs)))
    original={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    execute('format_second',['make','fmt','CLANG_FORMAT='+str(formatter)])
    assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in original.items())
    execute('python_syntax',[sys.executable,'-m','compileall','-q','tools'])
    execute('diff_check',['git','diff','--check'])
    archive=OUT/'INTEGRATED_SUBMISSION.zip'
    execute('package',[sys.executable,'tools/make_submission.py','--results',str(RUN),'--output',str(archive)])
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    execute('package_refuse_overwrite',[sys.executable,'tools/make_submission.py','--results',str(RUN),'--output',str(archive)],expected='nonzero')
    assert digest==hashlib.sha256(archive.read_bytes()).hexdigest()
    extracted=OUT/'extracted';extracted.mkdir()
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for n in z.namelist():assert not pathlib.PurePosixPath(n).is_absolute() and '..' not in pathlib.PurePosixPath(n).parts
        z.extractall(extracted)
    package=extracted/'xv6-mlfq-submission'
    hashes=json.loads((package/'submission/PACKAGE_MANIFEST.json').read_text())
    assert all(hashlib.sha256((package/n).read_bytes()).hexdigest()==h for n,h in hashes.items())
    for policy in ['RR','MLFQ']:
        execute('package_clean_'+policy,['make','clean'],package)
        execute('package_build_'+policy,['make','-j2','SCHED='+policy,'kernel/kernel','fs.img'],package)
        guest('package_smoke_'+policy,'proctest long',kernel=package/'kernel/kernel',image=package/'fs.img',cwd=package)
        guest('package_bench_'+policy,'bench 100000 2 1',kernel=package/'kernel/kernel',image=package/'fs.img',cwd=package)
    (OUT/'package_validation.json').write_text(json.dumps(dict(sha256=digest,bytes=archive.stat().st_size,files=len(hashes),crc=True,input_hashes=True,both_policy_rebuild_and_smoke=True),indent=2))
    print('ALL POST-SUITE CHECKS PASSED',flush=True)
if __name__=='__main__':main()
