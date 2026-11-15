import pathlib,subprocess,os,json
root=pathlib.Path(__file__).parent
res=[]
env=os.environ.copy();env['PATH']='/home/i7__6thgen/qemu-local/bin:'+env['PATH']
for policy in ['MLFQ','RR']:
 env['SCHED']=policy
 for i in range(1,4):
  label=f'original-{policy}-{i:02d}'
  # observer only saves transcripts and does not change harness decisions/timing.
  script=(root/'observe.py').read_text().replace("label=sys.argv[1].replace('/','_')",f'label={label!r}')
  path=root/'active-observer.py';path.write_text(script)
  with (root/(label+'.log')).open('w') as f:
   p=subprocess.run(['python3',str(path),'forphan'],env=env,stdout=f,stderr=subprocess.STDOUT)
  res.append(dict(attempt=label,status=p.returncode))
  (root/'original-results.json').write_text(json.dumps(res,indent=2))
