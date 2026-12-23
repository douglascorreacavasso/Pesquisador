import json,sys,re,csv,hashlib,pathlib,collections,datetime,urllib.parse,ipaddress
root=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(root/'source'))
from pq.procedencia import chave_url
from pq.qualidade import url_valida
from pq.limites_pedido import limites
source=root/'source'/'public-apis.md';text=source.read_text(encoding='utf-8-sig')
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
source_url='https://github.com/public-apis/public-apis/blob/master/README.md'
source_license='https://github.com/public-apis/public-apis/blob/master/LICENSE'
skip={'authentication & authorization','cryptocurrency','security','email','phone','tracking','anti-malware'}
generic={'github.com','gitlab.com','bitbucket.org','gist.github.com','rapidapi.com','postman.com','raw.githubusercontent.com'}
multi={'co.uk','org.uk','ac.uk','gov.uk','com.au','org.au','net.au','edu.au','gov.au','co.nz','org.nz','co.jp','ne.jp','or.jp','com.br','org.br','gov.br','com.mx','com.ar','com.tr','co.in','org.in','com.cn','com.sg','co.za','co.kr','com.hk','com.tw','co.id','com.my','com.ph'}
def sitekey(host):
 p=host.split('.')
 if len(p)<2:return None
 suffix='.'.join(p[-2:])
 return '.'.join(p[-3:]) if suffix in multi and len(p)>2 else suffix
rows=[];domains=set();urls=set();category=None;skipped=collections.Counter()
for line in text.splitlines():
 m=re.match(r'^###\s+(.+?)\s*$',line)
 if m:category=m.group(1).strip();continue
 if not category or category.lower() in skip:continue
 m=re.match(r'^\|\s*\[([^\]]+)\]\((https?://[^\s\)]+)\)\s*\|',line)
 if not m:continue
 title,url=m.groups()
 try:
  p=urllib.parse.urlsplit(url);h=p.hostname.lower()
  if p.scheme!='https' or not url_valida(url) or p.username or p.password or p.port not in (None,443) or h in generic or any(x in url.lower() for x in ('token=','key=','password=','secret=','apikey=')):skipped['unsafe-or-unverified-url']+=1;continue
  try:ipaddress.ip_address(h);skipped['ip-address']+=1;continue
  except ValueError:pass
  d=sitekey(h)
  if not d or d in generic or d in domains or chave_url(url) in urls:skipped['domain-dedupe']+=1;continue
  domains.add(d);urls.add(chave_url(url))
  rows.append({'id':'site-'+str(len(rows)+1).zfill(4),'category':category,'title':title,'source_reference_url':url,'homepage_candidate':'https://'+h+'/','domain_key_conservative':d,'source_url':source_url,'source_license_url':source_license,'source_license':'MIT (directory metadata only)','discovered_at':now,'rights_status':'needs individual rights/robots/terms review','render_status':'not attempted','capture_status':'not authorized automatically','viewport':None,'sha256':None,'credits':'pending actual site owner; public-apis contributors credited for list'})
 except Exception:skipped['parse']+=1
counts=collections.Counter(r['category'] for r in rows)
# Round-robin category queues before selecting target ensures diverse source categories.
groups=collections.defaultdict(collections.deque)
for r in rows:groups[r['category']].append(r)
queue=[]
while any(groups.values()):
 for cat,g in sorted(groups.items()):
  if g:queue.append(g.popleft())
for i,r in enumerate(queue,1):r['queue_rank']=i
manifest={'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'source_license_sha256':hashlib.sha256((root/'source'/'public-apis-LICENSE.txt').read_bytes()).hexdigest(),'enumerated':len(rows),'unique_domain_keys':len(domains),'categories':len(counts),'counts':counts,'skipped':skipped,'target':500,'rendered':0,'rights_reviewed':0,'note':'Discovery metadata only, not verified homepages. Root candidates derived from exact HTTPS source links; no request made to these domains. Domain key conservative suffix heuristic, not DNS verification.'}
(root/'queue-discovery.json').write_text(json.dumps(queue,ensure_ascii=False,indent=2),encoding='utf-8')
(root/'queue-summary.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
with (root/'queue-discovery.csv').open('w',encoding='utf-8-sig',newline='') as f: w=csv.DictWriter(f,fieldnames=list(queue[0]));w.writeheader();w.writerows(queue)
print(json.dumps(manifest,ensure_ascii=False))
