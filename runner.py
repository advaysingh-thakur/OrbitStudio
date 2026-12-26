import sys,os,subprocess as sp,json,ctypes as c,threading,time,tempfile,secrets
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
ROOT=Path(__file__).resolve().parent
TOOLS=ROOT/'tools'
IV=TOOLS/'iv/mingw64/bin'
J=TOOLS/'jdk/bin'
PY=TOOLS/'py/python.exe'
k=c.WinDLL('kernel32',use_last_error=True)
k.SetErrorMode(3)
k.CreateJobObjectW.restype=c.c_void_p
# Trusted local programs only. Give each process tree a time and memory budget.
def execute(cmd,wd,data='',seconds=7):
    job=c.c_void_p(k.CreateJobObjectW(None,None))
    limits=c.create_string_buffer(144)
    c.c_uint.from_buffer(limits,16).value=0x2208
    c.c_uint.from_buffer(limits,40).value=24
    c.c_uint64.from_buffer(limits,120).value=1024**3
    if not k.SetInformationJobObject(job,9,limits,144):
        k.CloseHandle(job)
        raise OSError('Cannot set Windows job limits')
    env={n:os.environ[n] for n in ('SystemRoot','WINDIR','COMSPEC','PATHEXT','USERPROFILE','LOCALAPPDATA','APPDATA') if n in os.environ}
    env.update(PATH=str(IV)+';'+str(J)+';'+os.environ['SystemRoot']+'\\System32',TEMP=str(wd),TMP=str(wd),OPENBLAS_NUM_THREADS='1')
    out,err=bytearray(),bytearray()
    stop=threading.Event()
    def read(pipe,dst):
        while chunk:=pipe.read(4096):
            if len(dst)+len(chunk)>65536:
                stop.set()
                break
            dst.extend(chunk)
    p=None
    reason=''
    try:
        p=sp.Popen([PY,'-B',__file__,'--child'],cwd=wd,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,env=env,creationflags=sp.CREATE_NO_WINDOW)
        if not k.AssignProcessToJobObject(job,c.c_void_p(int(p._handle))):
            p.kill()
            raise OSError('Cannot start restricted process group')
        threads=[threading.Thread(target=read,args=pair,daemon=True) for pair in [(p.stdout,out),(p.stderr,err)]]
        for th in threads: th.start()
        p.stdin.write(json.dumps([[str(x) for x in cmd],data]).encode())
        p.stdin.close()
        end=time.monotonic()+seconds
        while p.poll() is None:
            if stop.is_set() or time.monotonic()>end:
                reason='Output exceeded 64 KiB' if stop.is_set() else 'Time limit exceeded'
                break
            time.sleep(.025)
    finally:
        k.CloseHandle(job)
        if p:p.wait(timeout=4)
    for th in threads: th.join(2)
    if stop.is_set():reason='Output exceeded 64 KiB'
    clean=lambda b:b.decode('utf8','replace').replace('\r\n','\n')
    return dict(ok=not reason and p.returncode==0,out=clean(out),err=clean(err)+(('\n'+reason) if reason else ''),exit=p.returncode)
def run(req):
    lang=req['lang']
    source=req['source']
    cases=req.get('inputs',[''])
    if lang not in ['py','java','v'] or not isinstance(source,str) or not 0<len(source)<=100000 or not isinstance(cases,list) or not 1<=len(cases)<=12 or not all(isinstance(x,str) and len(x)<=32768 for x in cases):
        raise ValueError('Check source length (1–100000 characters) and input size (32 KiB per test).')
    with tempfile.TemporaryDirectory(prefix='orbit-',ignore_cleanup_errors=True) as temp:
        d=Path(temp)
        name={'py':'main.py','java':'Main.java','v':'design.v'}[lang]
        (d/name).write_text(source,encoding='utf8')
        compile_cmd=None
        if lang=='py':
            cmd=[PY,'-B','-X','utf8','-c',"import sys,runpy;sys.path.insert(0,'.');runpy.run_path('main.py',run_name='__main__')"]
        elif lang=='java':
            compile_cmd=[J/'javac.exe','-J-Xmx256m','-encoding','UTF-8','-proc:none',name]
            cmd=[J/'java.exe','-Xmx256m','-Dfile.encoding=UTF-8','-cp','.','Main']
        else:
            compile_cmd=[IV/'iverilog.exe','-g2012','-Wall','-o','sim.out',name]
            if req.get('bench'):
                (d/'checks.v').write_text(req['bench'],encoding='utf8')
                compile_cmd=compile_cmd[:-1]+['-s','orbit_tb',name,'checks.v']
            cmd=[IV/'vvp.exe','-n','sim.out']
        result={'tests':[]}
        if compile_cmd:
            result['build']=execute(compile_cmd,d,seconds=20)
            if not result['build']['ok']:return result
        for value in cases:
            result['tests'].append(execute(cmd,d,value,12 if lang=='py' else 7))
            if not result['tests'][-1]['ok']: break
        return result
lock=threading.Lock()
secret=secrets.token_urlsafe(32)
last=time.monotonic()
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def reply(self,obj,status=200):
        data=obj if isinstance(obj,bytes) else json.dumps(obj).encode()
        self.send_response(status)
        self.send_header('Content-Type','text/html; charset=utf-8' if isinstance(obj,bytes) else 'application/json')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header('Referrer-Policy','no-referrer')
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.headers.get('Host')!=host or self.path!='/':return self.reply({},404)
        self.reply((ROOT/'game.html').read_bytes())
    def do_POST(self):
        global last
        if self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or self.headers.get('X-Orbit')!=secret or self.headers.get('Content-Type')!='application/json':return self.reply({},403)
        last=time.monotonic()
        if self.path=='/alive':return self.reply({'ok':True})
        if self.path!='/run':return self.reply({},404)
        if not lock.acquire(False):return self.reply({'error':'A program is already running.'},409)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=512000:raise ValueError('Request too large')
            result=run(json.loads(self.rfile.read(size)))
        except Exception as e:result={'error':str(e)}
        finally:
            lock.release()
            last=time.monotonic()
        self.reply(result)
if __name__=='__main__':
    if '--child' in sys.argv:
        cmd,data=json.load(sys.stdin)
        sys.exit(sp.run(cmd,input=data.encode('utf8')).returncode)
    host='127.0.0.1:49371'
    server=ThreadingHTTPServer(('127.0.0.1',49371),Handler)
    server.timeout=2
    url='http://'+host+'/#'+secret
    print('Orbit Arcade - keep this window open while playing.\n'+url,flush=True)
    if '--test' not in sys.argv:os.startfile(url)
    try:
        while time.monotonic()-last<600 or lock.locked():server.handle_request()
    except KeyboardInterrupt:pass
    finally:server.server_close()
