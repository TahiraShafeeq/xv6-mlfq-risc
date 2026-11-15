import pathlib,subprocess,os,json,time,sys,hashlib
root=pathlib.Path(__file__).parent
# Wait for the serial baseline matrix; never share its build/image.
while True:
 try:
  if len(json.loads((root/'original-results.json').read_text()))==6:break
 except (FileNotFoundError,json.JSONDecodeError):pass
 time.sleep(1)
env=os.environ.copy();env['PATH']='/home/i7__6thgen/qemu-local/bin:'+env['PATH'];env['QEMU']='qemu-system-riscv64'
results=[]
def run(label,args,extra=None):
 e=env.copy();e.update(extra or {})
 print('RUN',label,flush=True)
 with (root/(label+'.log')).open('w') as f:
  p=subprocess.run(args,env=e,stdout=f,stderr=subprocess.STDOUT)
 results.append(dict(attempt=label,command=args,environment=extra or {},status=p.returncode))
 (root/'verification-results.json').write_text(json.dumps(results,indent=2))
 print('DONE',label,p.returncode,flush=True)
 return p.returncode
run('format',['make','fmt','CLANG_FORMAT=.ci-venv/bin/clang-format'])
run('format-diff',['git','diff','--exit-code','--','kernel','user','mkfs'])
run('ci-suite',['bash','tools/run_all.sh','--full','--output',str(root/'ci')])
run('ci-negative',['python3','tools/test_automation.py',str(root/'ci'),'--output',str(root/'negative-ci')])
run('ci-full-usertests',['python3','test-xv6.py','usertests'])
for policy,n in [('MLFQ',5),('RR',3)]:
 for i in range(1,n+1):
  pathlib.Path('test-xv6.out').unlink(missing_ok=True)
  run(f'fixed-crash-{policy}-{i:02d}',['python3','test-xv6.py','crash'],{'SCHED':policy})
  if pathlib.Path('test-xv6.out').exists():
   (root/f'fixed-crash-{policy}-{i:02d}-last-failure.log').write_bytes(pathlib.Path('test-xv6.out').read_bytes())
run('syntax',['python3','-m','py_compile','test-xv6.py'])
run('diff-check',['git','diff','--check'])
old=json.loads((root/'environment.json').read_text())['protected_source_hashes']
assert all(hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()==h for p,h in old.items())
(root/'protected-source-unchanged.txt').write_text(f'All {len(old)} protected source hashes unchanged.\n')
print('COMPLETE',flush=True)
sys.exit(any(r['status'] for r in results))
