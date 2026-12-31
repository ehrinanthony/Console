"""Exercise the actual CLAP entry points from each release directory."""
from pathlib import Path
import platform,sys,re,json
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'native-fx'))
from clap_host import *
target={'Darwin':'macos','Windows':'windows','Linux':'linux'}[platform.system()]
api={'windows':b'win32','macos':b'cocoa','linux':b'x11'}[target]
fx=root/'Package/Effects/Ehrin'
def load(name,count):
    path=root/'dist'/target/(name+'.clap')
    binary=path/'Contents/MacOS'/name if target=='macos' else path
    dll=c.CDLL(str(binary))
    entry=Entry.in_dll(dll,'clap_entry')
    assert entry.init(bytes(path))
    factory=entry.get(b'clap.plugin-factory')
    assert method(factory,0,U)(factory)==count
    return dll,entry,factory

dll,entry,factory=load('ConsoleFX',88)
class Window(c.Structure):
    _fields_=[('api',c.c_char_p),('handle',P)]

def parent():
    if target=='windows':
        create=c.windll.user32.CreateWindowExW
        create.restype=P
        return create(0,'STATIC','Test',0,0,0,1920,1080,None,None,None,None)
    if target=='linux':
        x=c.CDLL('libX11.so.6')
        x.XOpenDisplay.restype=x.XDefaultRootWindow.restype=P
        display=P(x.XOpenDisplay(None))
        assert display
        # The root is already mapped and accessible from the plugin's connection.
        return x.XDefaultRootWindow(display)
    objc=c.CDLL('/usr/lib/libobjc.A.dylib')
    objc.objc_getClass.restype=objc.sel_registerName.restype=P
    send=F(P,P,P)(('objc_msgSend',objc))
    def invoke(cls,sel):
        return send(objc.objc_getClass(cls),objc.sel_registerName(sel))
    invoke(b'NSAutoreleasePool',b'new')
    invoke(b'NSApplication',b'sharedApplication')
    return invoke(b'NSView',b'new')

window=Window(api,parent())
assert window.handle
models=json.loads((root/'.cache/fxgen/models.json').read_text())
editors=0
silent=np.zeros((2,512))
for m in models:
    a=Native(m,{i:p[0] for i,p in enumerate(m['params']) if i},factory=factory)
    gui=method(a.p,10,P,c.c_char_p)(a.p,b'clap.gui')
    assert bool(gui)==(b'@gfx' in (fx/(m['stem']+'.jsfx')).read_bytes())
    if gui:
        editors+=1
        assert method(gui,2,c.c_bool,c.c_char_p,c.c_bool)(a.p,api,False),m['stem']
        assert method(gui,10,c.c_bool,P)(a.p,c.byref(window))
        assert method(gui,13,c.c_bool)(a.p)
        for w,h in [(1920,1080),(1366,768),(1280,720)]:
            assert method(gui,9,c.c_bool,U,U)(a.p,w,h)
        assert method(gui,14,c.c_bool)(a.p)
        method(gui,3,None)(a.p)
    assert np.isfinite(a.run(silent,0)).all(),m['stem']
    a.close()
assert editors==78 and len(models)==88
entry.exit()
print('PASS 88 processors, 78 editor lifecycles')
tape,entry,factory=load('ConsoleTape',1)
defaults={int(i):float(v) for i,v in re.findall(r'^slider(\d+):([^<]+)<',(fx/'Console_Tape.jsfx').read_text(encoding='utf8'),re.M)}
tone=np.tile(.25*np.sin(np.arange(512)*np.pi/16),(2,1))
for enabled in (0,1):
    instances=[]
    for slot in (1,2,3):
        values=defaults|{5:1.74,11:enabled,18:1,19:slot,20:0,22:1.3,26:6123000,27:0}
        instances.append(Native({'id':'com.ehrin.console.tape'},values,factory=factory,version=64801))
    peaks=np.zeros(3)
    for frame in range(0,51200,512):
        for j in (2,1,0):
            output=instances[j].run(silent if j else tone,frame)
            assert np.isfinite(output).all()
            peaks[j]=max(peaks[j],np.abs(output).max())
    for a in instances:a.close()
    print('Bleed',enabled,peaks)
    assert peaks[0]>.01 and peaks[2]<1e-10 and (peaks[1]>1e-6 if enabled else peaks[1]<1e-10)
entry.exit()
print('PASS Tape and adjacent-track Bleed')
