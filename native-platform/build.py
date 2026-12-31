"""Build both native CLAPs. Native macOS builds include Intel and Apple Silicon."""
import os,sys,subprocess,shutil,platform,plistlib,concurrent.futures
from pathlib import Path
from resources import ROOT,OUT,WDL,resources

def run(*cmd):
    subprocess.run(list(map(str,cmd)),check=True,cwd=ROOT)

def guard():
    if os.name=='nt':
        run('powershell','-NoProfile','-Command',"if(Get-Process reaper -ErrorAction SilentlyContinue){throw 'Close REAPER before building.'}")
    else:
        status=subprocess.run(['pgrep','-ix','reaper']).returncode
        if status!=1:raise RuntimeError('Close REAPER before building.')

def build(target,cross):
    guard()
    os.chdir(ROOT)
    dest=ROOT/'dist'/target
    dest.mkdir(exist_ok=True,parents=True)
    if target=='windows':
        zig=shutil.which('zig') or ROOT/'.cache/zigtest/ziglang/zig.exe'
        for path,name in [('native-fx','ConsoleFX'),('native-tape','ConsoleTape')]:
            run('powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',path+'/build.ps1','-ZigPath',zig)
            shutil.copy2(ROOT/'dist'/(name+'.clap'),dest)
        return
    for script in ('native-tape/profiles.py','native-fx/meta.py','native-fx/panels.py'):
        run(sys.executable,'-X','utf8',script)
    resources(target)
    mac=target=='macos'
    clang=['clang'];cpp=['clang++']
    out=OUT/target
    out.mkdir(exist_ok=True)
    common=['-O3','-fPIC','-fvisibility=hidden','-fno-math-errno','-ffp-contract=off','-DNDEBUG',
            '-DEEL_TARGET_PORTABLE','-D_LICE_NO_SYSBITMAPS_','-DWDL_FFT_REALSIZE=8','-Wno-multichar',
            '-Wno-deprecated-declarations','-Wno-unused-value','-Wno-constant-logical-operand','-Wno-literal-conversion','-Wno-parentheses-equality']
    for path in [ROOT/'.cache/clap-sdk/include',OUT,ROOT/'native-platform',ROOT/'.cache/stb',WDL,WDL/'eel2',WDL/'libpng',WDL/'zlib']:
        common.extend(['-I',str(path)])
    if cross:
        os.environ.update(ZIG_GLOBAL_CACHE_DIR=str(ROOT/'.cache/zig-global'),ZIG_LOCAL_CACHE_DIR=str(ROOT/'.cache/zig-local'))
        zig=ROOT/'.cache/zigtest/ziglang/zig.exe'
        clang=[zig,'cc','-target','x86_64-linux-gnu.2.31']
        cpp=[zig,'c++','-target','x86_64-linux-gnu.2.31']
        common+=['-I.cache/x11/usr/include']
    cxx=['-std=c++17','-fno-exceptions','-fno-rtti']
    if mac:
        common+=['-DPNG_ARM_NEON_OPT=0','-arch','x86_64','-arch','arm64','-mmacosx-version-min=11.0']
        link=['-bundle','-framework','Cocoa','-framework','CoreFoundation','-framework','CoreGraphics']
    else:
        link=['-shared','-pthread','-ldl','-Wl,-z,defs']
    sources=[WDL/'fft.c']
    sources += [WDL/'eel2'/('nseel-'+n+'.c') for n in 'caltab compiler eval lextab ram yylex cfunc'.split()]
    sources += [WDL/'zlib'/(n+'.c') for n in 'adler32 crc32 deflate inffast inflate inftrees trees zutil compress uncompr'.split()]
    sources += [p for p in sorted((WDL/'libpng').glob('*.c')) if p.name!='pngtest.c']
    sources += [WDL/'lice'/(n+'.cpp') for n in 'lice lice_arc lice_line lice_text lice_image lice_png'.split()]
    sources += [ROOT/'native-fx'/n for n in ('effects.cpp','plugin.cpp','editor.cpp')]
    sources += [ROOT/'native-platform'/('cocoa.mm' if mac else 'x11.cpp'),OUT/f'resources-{target}.s']
    def compile_one(path):
        obj=out/(path.name+'.o')
        compiler=clang if path.suffix in ('.c','.s') else cpp+cxx
        if path.suffix=='.mm':compiler=compiler+['-fobjc-arc']
        run(*compiler,*common,'-c',path,'-o',obj)
        return obj
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4,os.cpu_count() or 1)) as pool:
        objects=list(pool.map(compile_one,sources))
    for name in ('ConsoleFX','ConsoleTape'):
        binary=dest/(name+'.clap')
        if mac:
            contents=binary/'Contents'
            (contents/'MacOS').mkdir(parents=True,exist_ok=True)
            bundle='com.ehrin.console.'+('fx' if name=='ConsoleFX' else 'tape')
            version='1.1.0' if name=='ConsoleFX' else '1.0.0'
            (contents/'Info.plist').write_bytes(plistlib.dumps(dict(CFBundleExecutable=name,CFBundleName=name,
                 CFBundleIdentifier=bundle,CFBundlePackageType='BNDL',CFBundleVersion=version,
                 CFBundleShortVersionString=version,LSMinimumSystemVersion='11.0')))
            binary=contents/'MacOS'/name
        inputs=objects.copy() if name=='ConsoleFX' else ['native-tape/plugin.cpp']
        if name=='ConsoleFX' and not mac:
            inputs.append('.cache/x11/usr/lib/x86_64-linux-gnu/libX11.so.6.4.0' if cross else '-lX11')
        run(*cpp,*common,*cxx,*link,*inputs,'-o',binary)
        if mac:
            run('lipo',binary,'-verify_arch','arm64','x86_64')
            run('codesign','--force','--sign','-',contents.parent)
            run('codesign','--verify','--strict',contents.parent)
        print('Built',binary)

if __name__=='__main__':
    cross='--cross-linux' in sys.argv
    build('linux' if cross else {'Darwin':'macos','Linux':'linux','Windows':'windows'}[platform.system()],cross)
