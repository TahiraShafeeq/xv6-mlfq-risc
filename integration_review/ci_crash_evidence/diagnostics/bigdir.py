import pathlib,time,os,subprocess,json
root=pathlib.Path(__file__).parent
while not (root/'delayed-results.json').exists():time.sleep(1)
env=os.environ.copy();env['PATH']='/home/i7__6thgen/qemu-local/bin:'+env['PATH'];env['SCHED']='MLFQ'
with (root/'isolated-bigdir.log').open('w') as f:
 p=subprocess.run(['python3','test-xv6.py','bigdir'],env=env,stdout=f,stderr=subprocess.STDOUT)
(root/'isolated-bigdir-result.json').write_text(json.dumps(dict(command='python3 test-xv6.py bigdir',timeout_seconds=600,status=p.returncode),indent=2))
if p.returncode and pathlib.Path('test-xv6.out').exists():
 (root/'isolated-bigdir-guest.log').write_bytes(pathlib.Path('test-xv6.out').read_bytes())
