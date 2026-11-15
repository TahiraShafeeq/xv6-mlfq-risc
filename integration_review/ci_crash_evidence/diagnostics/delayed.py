import pathlib,time,subprocess,os,json
root=pathlib.Path(__file__).parent
while not (root/'protected-source-unchanged.txt').exists():time.sleep(1)
env=os.environ.copy();env['PATH']=str((root/'delayed-bin').resolve())+':'+env['PATH'];env['SCHED']='MLFQ'
results=[]
for name in ['forphan','dorphan']:
 with (root/('delayed-'+name+'.log')).open('w') as f:
  p=subprocess.run(['python3','test-xv6.py',name],env=env,stdout=f,stderr=subprocess.STDOUT)
 results.append(dict(test=name,delay_seconds=2,status=p.returncode))
(root/'delayed-results.json').write_text(json.dumps(results,indent=2))
