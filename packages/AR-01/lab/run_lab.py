#!/usr/bin/env python3
"""Synthetic dependency lab. Loopback only. Not AD, OT, a backup product or an air gap."""
import hashlib, http.client, http.server, json, os, secrets, shutil, socket, socketserver
import ssl, struct, subprocess, tempfile, threading, time
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
results = []
def test(name, fn):
    start = time.monotonic()
    try:
        detail = fn()
        results.append(dict(id=name, status="PASS", seconds=round(time.monotonic()-start,4), detail=detail))
    except Exception as e:
        results.append(dict(id=name, status="FAIL", seconds=round(time.monotonic()-start,4), detail=str(e)))
def require(value, msg):
    if not value: raise AssertionError(msg)

def closure(graph, node):
    seen = set()
    def walk(n, path):
        if n in path: raise ValueError("dependency cycle: " + " -> ".join(path+[n]))
        if n not in graph: raise ValueError("unknown node " + n)
        for d in graph[n]:
            seen.add(d); walk(d,path+[n])
    walk(node, [])
    return seen

graph=json.loads((ROOT/'lab/dependencies.json').read_text())
def baseline():
    deps=closure(graph['before'], 'support_app')
    require('corporate_id' in deps and 'internet' in deps, 'baseline must expose external dependencies')
    return sorted(deps)
def target():
    deps=closure(graph['target'], 'support_app')
    require(not (deps & {'internet','corporate_id','cloud'}), 'external dependency remains')
    return sorted(deps)
def cycle_negative():
    g={k:list(v) for k,v in graph['target'].items()};g['bootstrap']=['support_app']
    try: closure(g,'support_app')
    except ValueError: return 'Injected bootstrap cycle rejected'
    raise AssertionError('cycle was not detected')
def external_negative():
    g={k:list(v) for k,v in graph['target'].items()};g['local_id'].append('internet');g['internet']=[]
    require('internet' in closure(g,'support_app'),'missed external dependency')
    return 'Injected external dependency detected; model only'
test('G01-baseline-external',baseline)
test('G02-target-closure',target)
test('G03-bootstrap-cycle-negative',cycle_negative)
test('G04-external-regression-negative',external_negative)

class DNS(socketserver.BaseRequestHandler):
    def handle(self):
        data, sock=self.request
        pos=12; parts=[]
        while pos<len(data) and data[pos]:
            n=data[pos];parts.append(data[pos+1:pos+1+n].decode());pos+=n+1
        end=pos+5
        exists='.'.join(parts)=='support.ar01.test'
        header=data[:2]+struct.pack('!HHHHH',0x8180 if exists else 0x8183,1,1 if exists else 0,0,0)
        answer=b'\xc0\x0c'+struct.pack('!HHIH',1,1,60,4)+socket.inet_aton('127.0.0.1') if exists else b''
        sock.sendto(header+data[12:end]+answer,self.client_address)

def lookup(port,name='support.ar01.test'):
    q=struct.pack('!HHHHHH',1234,0x0100,1,0,0,0)
    q+=b''.join(bytes([len(p)])+p.encode() for p in name.split('.'))+b'\0'+struct.pack('!HH',1,1)
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.settimeout(.25);s.sendto(q,('127.0.0.1',port));data=s.recv(512)
    if data[3]&15: raise LookupError('DNS name not found')
    return socket.inet_ntoa(data[-4:])

with tempfile.TemporaryDirectory(prefix='ar01-') as td:
    temp=Path(td);token=secrets.token_urlsafe(32)
    cert=temp/'cert.pem';key=temp/'key.pem'
    cp=subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-sha256','-nodes','-keyout',str(key),'-out',str(cert),'-days','1','-subj','/CN=support.ar01.test','-addext','subjectAltName=DNS:support.ar01.test,IP:127.0.0.1'],capture_output=True,text=True)
    if cp.returncode: raise RuntimeError(cp.stderr)
    os.chmod(key,0o600)
    payload=b'{"dataset":"synthetic","service":"support","version":1}\n'
    backup=temp/'backup.json';live=temp/'live.json';backup.write_bytes(payload);live.write_bytes(payload)
    trusted_digest=hashlib.sha256(payload).hexdigest()
    class HTTP(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if not secrets.compare_digest(self.headers.get('Authorization',''),'Bearer '+token):
                self.send_response(403);self.end_headers();return
            if not live.exists(): self.send_response(503);self.end_headers();return
            self.send_response(200);self.end_headers();self.wfile.write(live.read_bytes())
        def log_message(self,*args): pass
    web=http.server.ThreadingHTTPServer(('127.0.0.1',0),HTTP)
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(str(cert),str(key));web.socket=ctx.wrap_socket(web.socket,server_side=True)
    dns=socketserver.UDPServer(('127.0.0.1',0),DNS)
    dt=threading.Thread(target=dns.serve_forever,daemon=True);dt.start()
    wt=threading.Thread(target=web.serve_forever,daemon=True);wt.start()
    dnsport=dns.server_address[1]
    def request(auth=True,trust=True):
        ip=lookup(dnsport)
        context=ssl.create_default_context(cafile=str(cert)) if trust else ssl.create_default_context()
        c=http.client.HTTPSConnection(ip,web.server_port,context=context,timeout=2)
        c.request('GET','/',headers={'Authorization':'Bearer '+token} if auth else {})
        r=c.getresponse();status=r.status;body=r.read();c.close();return status,body
    def healthy():
        status,body=request();require(status==200 and body==payload,'TLS service incorrect');return 'UDP DNS + verified HTTPS + local bearer fixture succeeded'
    def denied():
        require(request(False)[0]==403,'anonymous request accepted');return 'Anonymous request rejected with HTTP 403'
    def untrusted():
        try: request(trust=False)
        except ssl.SSLCertVerificationError:return 'Untrusted certificate rejected'
        raise AssertionError('untrusted certificate accepted')
    def expiry():
        cp=subprocess.run(['openssl','verify','-CAfile',str(cert),'-attime',str(int(time.time()+172800)),str(cert)],capture_output=True,text=True)
        require(cp.returncode!=0 and 'expired' in cp.stderr,'expiry check failed');return 'Verification at +48 hours rejected one-day certificate; system clock unchanged'
    def corrupt():
        bad=temp/'bad.json';bad.write_bytes(payload+b'corruption')
        require(hashlib.sha256(bad.read_bytes()).hexdigest()!=trusted_digest,'corruption not detected');return 'Corrupted copy rejected by independent expected SHA256; not malware detection'
    def restore():
        live.unlink();require(request()[0]==503,'missing service data not detected')
        require(hashlib.sha256(backup.read_bytes()).hexdigest()==trusted_digest,'backup integrity invalid')
        shutil.copy2(backup,live);require(request()==(200,payload),'restore failed')
        return 'Deleted synthetic data restored and served over verified HTTPS'
    def missing_dns():
        try:lookup(dnsport,'unknown.ar01.test')
        except LookupError:return 'Unknown dependency rejected with NXDOMAIN'
        raise AssertionError('unexpected DNS answer')
    test('L01-dns-tls-service',healthy)
    test('L02-unauthorized-access',denied)
    test('L03-untrusted-certificate',untrusted)
    test('L04-expired-certificate',expiry)
    test('L05-corrupt-backup',corrupt)
    test('L06-restore-and-read',restore)
    test('L07-unknown-name',missing_dns)
    dns.shutdown();dns.server_close();dt.join()
    def dns_down():
        try:request()
        except (TimeoutError,ConnectionError,OSError):return 'Service access fails when its DNS dependency is stopped'
        raise AssertionError('unexpected success without DNS')
    test('L08-dns-service-loss',dns_down)
    web.shutdown();web.server_close();wt.join()

report={'executed_at_utc':datetime.now(timezone.utc).isoformat(),'scope':'local synthetic loopback; no cloud or OT validation','python':os.sys.version.split()[0],'openssl':subprocess.check_output(['openssl','version'],text=True).strip(),'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'results':results,'passed':sum(x['status']=='PASS' for x in results),'failed':sum(x['status']=='FAIL' for x in results)}
out=ROOT/'validation/local-lab-results.json';out.parent.mkdir(exist_ok=True);out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
raise SystemExit(bool(report['failed']))
