import sys,subprocess,pathlib,json,hashlib,platform
r=pathlib.Path(__file__).parent
x={'python':sys.version,'platform':platform.platform(),'baseline_commit':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()}
for name,args in {'qemu':['/home/i7__6thgen/qemu-local/bin/qemu-system-riscv64','--version'],'gcc':['riscv64-linux-gnu-gcc','--version'],'make':['make','--version']}.items():
 x[name]=subprocess.check_output(args,text=True).splitlines()[0]
x['protected_source_hashes']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for d in ['kernel','user','tools','mkfs'] for p in pathlib.Path(d).glob('*') if p.suffix in ['.c','.h','.S','.py','.sh','.pl','.ld'] and p.name!='usys.S'}
x['protected_source_hashes']['Makefile']=hashlib.sha256(pathlib.Path('Makefile').read_bytes()).hexdigest()
(r/'environment.json').write_text(json.dumps(x,indent=2))
