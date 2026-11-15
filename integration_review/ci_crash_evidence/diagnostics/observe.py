# Execute the unchanged harness, adding only per-instance transcript capture.
import pathlib, sys, types
source=(pathlib.Path(__file__).parent/'original-harness.py').read_text().rsplit('main()',1)[0]
module=types.ModuleType('observed');sys.modules['observed']=module;ns=module.__dict__
exec(compile(source,'test-xv6.py','exec'),ns)
Q=ns['QEMU']; old_read=Q.read; old_stop=Q.stop; count=0
out=pathlib.Path(__file__).parent
label=sys.argv[1].replace('/','_')
def read(self):
 old_read(self)
 (out/(label+f'-qemu-{self.number:02d}.log')).write_text(self.output)
def init(self,*a,**kw):
 global count
 count+=1;self.number=count
 original_init(self,*a,**kw)
def stop(self):
 self.read();old_stop(self)
original_init=Q.__init__;Q.__init__=init;Q.read=read;Q.stop=stop
ns['main']()
