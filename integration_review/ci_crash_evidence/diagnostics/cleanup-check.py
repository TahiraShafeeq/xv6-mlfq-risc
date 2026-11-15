import pathlib,sys,types,os,subprocess,json
root=pathlib.Path(__file__).parent.resolve()
binpath=root/'fake-make';binpath.mkdir(exist_ok=True)
fake=binpath/'make'
fake.write_text('''#!/usr/bin/python3
import subprocess,sys,os,time
child=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)'])
open(os.environ['CHILD_PID_FILE'],'w').write(str(child.pid))
print('$ ',flush=True)
for line in sys.stdin:pass
child.wait()
''');fake.chmod(0o755)
os.environ['PATH']=str(binpath)+':'+os.environ['PATH']
sys.argv=['test-xv6.py','unused']
module=types.ModuleType('cleanupcheck');sys.modules[module.__name__]=module
exec(compile(pathlib.Path('test-xv6.py').read_text().rsplit('main()',1)[0],'test-xv6.py','exec'),module.__dict__)
results=[]
for mode in ['stop','crash']:
 pidfile=root/(mode+'-child.pid');os.environ['CHILD_PID_FILE']=str(pidfile)
 q=module.QEMU()
 child=int(pidfile.read_text())
 if mode=='crash':q.crash()
 q.stop()
 assert q.proc.returncode is not None
 stat=pathlib.Path(f'/proc/{child}/stat')
 assert not stat.exists() or stat.read_text().split()[2]=='Z', 'live grandchild remained'
 results.append(dict(mode=mode,parent_reaped=True,live_grandchild=False))
(root/'cleanup-results.json').write_text(json.dumps(results,indent=2))
print('PASS: stop/crash reap make, close inherited output, and terminate descendants')
