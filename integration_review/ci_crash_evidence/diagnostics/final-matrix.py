import pathlib,time,subprocess,os,json,hashlib
root=pathlib.Path(__file__).parent
while not (root/'isolated-bigdir-result.json').exists():time.sleep(1)
env=os.environ.copy();env['PATH']='/home/i7__6thgen/qemu-local/bin:'+env['PATH']
results=[]
for policy in ['MLFQ','RR']:
 for i in range(1,4):
  label=f'final-crash-{policy}-{i:02d}';e=env.copy();e['SCHED']=policy
  pathlib.Path('test-xv6.out').unlink(missing_ok=True)
  with (root/(label+'.log')).open('w') as f:
   p=subprocess.run(['python3','test-xv6.py','crash'],env=e,stdout=f,stderr=subprocess.STDOUT)
  if p.returncode and pathlib.Path('test-xv6.out').exists():
   (root/(label+'-guest.log')).write_bytes(pathlib.Path('test-xv6.out').read_bytes())
  results.append(dict(attempt=label,status=p.returncode))
  (root/'final-crash-results.json').write_text(json.dumps(results,indent=2))
  print(label,p.returncode,flush=True)
# Repeat delayed-start tests on the final cleanup implementation.
for name in ['forphan','dorphan']:
 label='final-delayed-'+name;e=env.copy();e['SCHED']='MLFQ';e['PATH']=str((root/'delayed-bin').resolve())+':'+env['PATH']
 with (root/(label+'.log')).open('w') as f:
  p=subprocess.run(['python3','test-xv6.py',name],env=e,stdout=f,stderr=subprocess.STDOUT)
 results.append(dict(attempt=label,status=p.returncode))
(root/'final-results.json').write_text(json.dumps(results,indent=2))
old=json.loads((root/'environment.json').read_text())['protected_source_hashes']
assert all(hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()==h for p,h in old.items())
print('FINAL MATRIX COMPLETE; all 90 protected sources unchanged',flush=True)
