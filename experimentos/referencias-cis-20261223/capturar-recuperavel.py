import argparse,sys, pathlib,json,hashlib,datetime,time,socket,urllib.request,urllib.error,urllib.robotparser,urllib.parse,ipaddress,os,re
from playwright.sync_api import sync_playwright
root=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(root/'source'))
from pq.procedencia import chave_url
from pq.qualidade import url_valida
from pq.fotos import validar_png,LARGURA,ALTURA
from pq.limites_pedido import limites
out=root/'quarentena-recuperavel';out.mkdir(exist_ok=True)
ap=argparse.ArgumentParser();ap.add_argument('--approved',required=True);ap.add_argument('--capture-confirmed',action='store_true');ap.add_argument('--max-sites',type=int,default=5);args=ap.parse_args()
if not args.capture_confirmed:raise SystemExit('Explicit approved batch required; no capture')
if not 1<=args.max_sites<=10:raise SystemExit('max-sites must be 1..10')
approved_path=(root/args.approved).resolve()
if not approved_path.is_relative_to(root.resolve()) or approved_path.suffix!='.json':raise SystemExit('Approved manifest must be JSON in dedicated directory')
targets=json.loads(approved_path.read_text(encoding='utf-8-sig'))
if not isinstance(targets,list) or len(targets)>100:raise SystemExit('Invalid approved batch')
for t in targets:
 if not isinstance(t,dict) or t.get('reviewed') is not True or t.get('approved_for')!='local-layout-review-only' or not all(isinstance(t.get(k),str) and t[k] for k in ('url','category','credit','policy_url','license_limit','reviewed_at')):raise SystemExit('Individual policy approval required')
 if not t['url'].startswith('https://') or not t['policy_url'].startswith('https://'):raise SystemExit('HTTPS only')
ua='Pesquisador-CIS-VisualReference/1.0'
checkpoint=root/'checkpoint.json'
if checkpoint.exists():state=json.loads(checkpoint.read_text(encoding='utf-8'))
else:
 state={}
 old=root/'capture-manifest-reviewed.json'
 if old.exists():
  for r in json.loads(old.read_text(encoding='utf-8')):state[chave_url(r['url'])]=r
def persist():
 tmp=checkpoint.with_suffix('.tmp');tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8');os.replace(tmp,checkpoint)
# Take round-robin of independently reviewed categories, no URL replay and one site/origin per batch.
from collections import defaultdict,deque
groups=defaultdict(deque)
for t in targets:
 if chave_url(t['url']) not in state:groups[t['category']].append(t)
selected=[];hosts=set()
while any(groups.values()) and len(selected)<args.max_sites:
 for k,g in sorted(groups.items()):
  if not g:continue
  t=g.popleft();host=urllib.parse.urlsplit(t['url']).hostname
  if host not in hosts and len(selected)<args.max_sites:hosts.add(host);selected.append(t)
targets=selected
if not targets:
 print(json.dumps({'attempted':0,'reason':'all reviewed URLs are already checkpointed; no network'}));raise SystemExit(0)
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**kw):return None
opener=urllib.request.build_opener(NoRedirect)
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def safe_public(host):
 ips={i[4][0] for i in socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)}
 return bool(ips) and all(ipaddress.ip_address(x.split('%')[0]).is_global for x in ips)
def robot_for(host,url):
 if not safe_public(host):raise ValueError('nonpublic DNS')
 ru='https://'+host+'/robots.txt'
 req=urllib.request.Request(ru,headers={'User-Agent':ua,'Accept':'text/plain'})
 with opener.open(req,timeout=8) as r:
  if r.status!=200 or int(r.headers.get('Content-Length','0') or '0')>131072:raise ValueError('robots oversized/unavailable')
  b=r.read(131073)
 if len(b)>131072:raise ValueError('robots oversized')
 rp=urllib.robotparser.RobotFileParser();rp.set_url(ru);rp.parse(b.decode('utf-8','replace').splitlines())
 if not rp.can_fetch(ua,url):raise ValueError('robots disallow')
 delay=rp.crawl_delay(ua) or rp.crawl_delay('*') or 0
 rate=rp.request_rate(ua) or rp.request_rate('*')
 if rate:delay=max(delay,rate.seconds/rate.requests)
 if delay>3:raise ValueError('crawl delay exceeds first-batch budget')
 return rp,hashlib.sha256(b).hexdigest(),max(.2,delay)
records=[];seen=set(state)
native_limits=limites({'rodadas':1,'max_paginas':len(targets),'max_segundos':120},{},rapida=True)
deadline=time.monotonic()+native_limits['max_segundos']
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',headless=True,args=['--disable-gpu','--no-first-run','--disable-background-networking'])
 for i,t in enumerate(targets):
  if (root/'STOP').exists() or time.monotonic()>deadline:break
  rec={**t,'requested_at':now(),'viewport':[LARGURA,ALTURA],'user_agent':ua,'render_mode':'static HTML, JavaScript disabled, same-origin robots/catalog limits; no cookies from user','rights_status':'source policy reviewed; screenshot not cleared for raw reuse','capture_status':'not saved','render_status':'blocked','sha256':None}
  ctx=None
  try:
   url=t['url'];host=urllib.parse.urlsplit(url).hostname
   if not url_valida(url) or chave_url(url) in seen:raise ValueError('URL invalid/duplicate')
   seen.add(chave_url(url));state[chave_url(url)]={**t,'render_status':'attempting: no automatic retry on interruption','requested_at':now()};persist()
   rp,rhash,delay=robot_for(host,url);rec['robots_sha256']=rhash;rec['robots_status']='allows target';rec['delay_seconds']=delay
   counts={'allowed':0,'external_blocked':0,'robots_blocked':0,'other_blocked':0}
   last=[time.monotonic()]
   ctx=browser.new_context(viewport={'width':LARGURA,'height':ALTURA},user_agent=ua,java_script_enabled=False,service_workers='block',accept_downloads=False)
   def route(rt):
    x=urllib.parse.urlsplit(rt.request.url)
    if time.monotonic()>deadline or (root/'STOP').exists():counts['other_blocked']+=1;return rt.abort()
    if x.scheme!='https' or x.hostname!=host or x.port not in (None,443):counts['external_blocked']+=1;return rt.abort()
    if rt.request.method!='GET' or rt.request.resource_type not in ('document','stylesheet','image','font') or counts['allowed']>=30:counts['other_blocked']+=1;return rt.abort()
    if rt.request.resource_type=='document' and chave_url(rt.request.url)!=chave_url(url):counts['other_blocked']+=1;return rt.abort()
    if not rp.can_fetch(ua,rt.request.url):counts['robots_blocked']+=1;return rt.abort()
    time.sleep(max(0,delay-(time.monotonic()-last[0])));last[0]=time.monotonic();counts['allowed']+=1;rt.continue_()
   ctx.route('**/*',route);page=ctx.new_page()
   response=page.goto(url,wait_until='domcontentloaded',timeout=25000)
   if not response or response.status!=200:raise ValueError('HTTP not 200')
   page.wait_for_timeout(1200)
   title=page.title();body=page.locator('body').inner_text(timeout=5000)
   if not body or len(body.strip())<100 or re.search(r'captcha|access denied|verify you are human|attention required|just a moment',title+' '+body[:400],re.I):raise ValueError('blank, challenge or access gate')
   if re.search(r'[^\s@]+@[^\s@]+\.[a-zA-Z]{2,}',body[:2500]):raise ValueError('potential personal contact shown, skip')
   if page.locator('input[type=password]').count():raise ValueError('sign-in form, skip')
   f=out/(hashlib.sha256(chave_url(url).encode()).hexdigest()[:16]+'-'+host.replace('.','_')+'.png')
   if f.exists():raise ValueError('existing capture, no overwrite')
   b=page.screenshot(full_page=False,animations='disabled',timeout=12000);f.write_bytes(b);size=validar_png(f)
   rec.update({'render_status':'static viewport rendered; visual review pending','capture_status':'quarantined pending manual privacy/rights screen review','title':title,'final_url':page.url,'sha256':hashlib.sha256(b).hexdigest(),'bytes':size,'file':f.name,'http_status':response.status,'resource_counts':counts})
  except Exception as e:rec['reason']=str(e)[:300]
  finally:
   if ctx:ctx.close()
   records.append(rec);state[chave_url(rec['url'])]=rec;persist()
 browser.close()
print(json.dumps({'attempted':len(records),'quarantined':sum(r['capture_status'].startswith('quarantined') for r in records),'blocked':sum(r['render_status']=='blocked' for r in records),'records':[{k:r.get(k) for k in ('url','capture_status','reason','resource_counts')} for r in records]},ensure_ascii=False))
