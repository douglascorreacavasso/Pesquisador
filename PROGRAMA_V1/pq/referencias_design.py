"""Pesquisa estruturada de design. Fontes com licença/termos não confirmados nunca são raspadas."""
from pathlib import Path
from urllib.parse import urlsplit, urlencode
from xml.etree import ElementTree as XML
import re,json,hashlib,io,threading,time,unicodedata,shutil,html,warnings
from PIL import Image
from camada_busca import Buscador

DESTINO=Path(r'E:\PESQUISADOR - REFERENCIAS DESIGN')
CATALOGO={
 'land-book.com':('Galerias de sites completos','restrito','https://land-book.com/terms-of-service','Termos vedam robôs e coleta em massa; uso de conteúdo para treinamento exige consentimento.'),
 'siteinspire.com':('Galerias de sites completos','revisao','https://www.siteinspire.com/','Sem permissão de extração em massa verificada; referência por link.'),
 'godly.website':('Galerias de sites completos','revisao','https://godly.website/','Sem permissão de extração em massa verificada; referência por link.'),
 'awwwards.com':('Galerias de sites completos','revisao','https://www.awwwards.com/','Sem permissão de extração em massa verificada; referência por link.'),
 'mobbin.com':('Interfaces, Dashboards e Sistemas Web','restrito','https://mobbin.com/terms','Termos restringem coleta automatizada e uso da biblioteca.'),
 'refero.design':('Interfaces, Dashboards e Sistemas Web','restrito','https://refero.design/pricing','Referências para trabalho interno, não extração automatizada de biblioteca.'),
 'dribbble.com':('Interfaces, Dashboards e Sistemas Web','restrito','https://dribbble.com/terms','Termos vedam scraping; API também restringe armazenamento.'),
 'behance.net':('Interfaces, Dashboards e Sistemas Web','revisao','https://www.behance.net/misc/community','Direitos de terceiros; coleta em massa e autorização não verificadas.'),
 'lapa.ninja':('Foco em Landing Pages','restrito','https://www.lapa.ninja/policy/','Política veda raspagem, download em massa e biblioteca sem permissão escrita.'),
 'onepagelove.com':('Foco em Landing Pages','rss','https://onepagelove.com/about','RSS oficial para links; API autenticada é opção futura, sem download em massa autorizado.'),
 'commons.wikimedia.org':('Amostra adicional de licença aberta','commons','https://commons.wikimedia.org/wiki/Commons:Licensing','API oficial; arquivo individual com metadados de licença e autoria conferidos.')
}
DOM=re.compile(r'(?<![\w@-])(?:https?://)?(?:www\.)?([a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+)(?![\w.-])',re.I)
GLASS=re.compile(r'\bglassmorphism\b|\bglass[ -]morph\w*\b|\bfrosted glass\b|\bef(frame|eito)\s+(?:de\s+)?vidro\b|\bbackdrop-filter\s*:\s*blur\s*\(',re.I)
IMAGE_TYPES={'PNG':'.png','JPEG':'.jpg','WEBP':'.webp'}
ESTILOS={'DESENHO-ILUSTRADO':r'illustrat(?:ed|ion)|ilustrad|cartoon|desenho','ANIME':r'\banime\b|manga|mangá','NORMAL':r'minimalis|simple layout|clean interface|normal','PROFISSIONAL':r'professional|dashboard|saas|corporate|enterprise|profissional','CYBERPUNK':r'cyberpunk|neon interface','TECNOLOGICO':r'technolog|tecnológ|digital interface|tech dashboard','FUTURISTA':r'futuris|sci-fi|science fiction','EFEITO-DE-VIDRO':r'glassmorphism|frosted glass|efeito de vidro|backdrop-filter'}
TERMOS_UI=['dashboard screenshot','web application screenshot','website interface screenshot','software user interface screenshot','website illustrated interface screenshot','anime website interface screenshot','cyberpunk website UI screenshot','futuristic user interface screenshot','glassmorphism interface screenshot','minimalist website screenshot']

def estilos_de(text):
 return [name for name,pattern in ESTILOS.items() if re.search(pattern,text or '',re.I)]

MAX_IMAGE=20*1024*1024

def parse(text,goal=None):
 if not isinstance(text,str) or not 1<=len(text)<=50000:raise ValueError('Comando vazio ou acima de 50 mil caracteres.')
 found=[]; group='Sites informados';seen=set()
 for line in text.splitlines():
  if line.lstrip().startswith('**') and not DOM.search(line):group=line.strip(' *#\t')[:150]
  for m in DOM.finditer(line):
   host=m.group(1).lower().rstrip('.')
   if host.rsplit('.',1)[-1] not in {'com','org','net','io','design','website','ninja','br','dev','app','co','me','studio','site','ai','gg','edu','gov','uk','de','fr','tech','art','info','online'}:continue
   if host.startswith('www.'):host=host[4:]
   if host in seen:continue
   seen.add(host); conf=CATALOGO.get(host,(group,'revisao','https://'+host+'/','Permissão de coleta não verificada; não extrair em massa.'))
   found.append({'site':host,'categoria':conf[0],'modo':conf[1],'politica':conf[2],'motivo':conf[3],'instrucao':line.strip()[:1000]})
 if not found or len(found)>50:raise ValueError('Informe de 1 a 50 domínios válidos.')
 m=re.search(r'\b(\d{1,4})\s*(?:imagens|fotos|capturas|referências)',text,re.I);n=int(goal if goal is not None else (m.group(1) if m else 500))
 if not 1<=n<=500:raise ValueError('Meta permitida: 1 a 500 imagens por site.')
 return {'schema':'pq-design-plan/1','meta_por_site':n,'vidro':bool(GLASS.search(text)) or 'vidro' in text.lower(),'comando':text,'sites':found,'destino':str(DESTINO)}

def dump(path,obj):
 path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8');tmp.replace(path)


TRIAGEM_SCHEMA='pq-design-triage/1'
TRIAGEM_FILE='TRIAGEM-DESIGN.json'
CATALOGO_APROVADO='CATALOGO-DESIGN-APROVADO.json'

def metadata_exclusion(meta):
 """Exclusao conservadora por metadados; nunca aprova visualmente."""
 label=' '.join(str(meta.get(k,'') or '') for k in ('titulo','descricao'))
 patterns=[
  (r'\b(?:search results|results on (?:google|ecosia|bing|duckduckgo|yahoo)|resultados (?:de )?(?:pesquisa|busca)|search engine results|SERP)\b','resultados de buscador geral'),
  (r'\b(?:bluesky profile|social media profile|profile of |photo gallery|photograph of|portrait of|headshot|retrato de|foto de (?:uma? )?pessoa)\b','perfil, foto ou retrato descrito')]
 for pattern,motive in patterns:
  if re.search(pattern,label,re.I):return motive
 return None

def triage_index(base):
 """Manifesto explicito, falha fechada para entradas ausentes, duplicadas ou invalidas."""
 p=Path(base)/TRIAGEM_FILE
 if not p.is_file():return {},None
 try:
  m=json.loads(p.read_text('utf8'))
  if m.get('schema')!=TRIAGEM_SCHEMA:raise ValueError('schema')
  index={}
  for state in ('accepted','rejected','pending'):
   rows=m.get(state,[])
   if not isinstance(rows,list):raise ValueError('entries')
   for item in rows:
    sha=item.get('sha256','') if isinstance(item,dict) else ''
    if not re.fullmatch(r'[a-f0-9]{64}',sha) or sha in index or not str(item.get('reason','')).strip():raise ValueError('sha/reason')
    if state=='accepted' and not str(item.get('style','')).strip():raise ValueError('style')
    index[sha]=(state,item)
  return index,None
 except (ValueError,TypeError,AttributeError,OSError):return {},'manifesto de triagem invalido; nenhuma aprovacao exportada'

def export_reviewed(base,records):
 """Unica lista de aprendizagem: somente SHA aprovado, bytes e procedencia conferidos."""
 base=Path(base); index,error=triage_index(base); approved=[]; counts={'accepted':0,'rejected':0,'pending':0,'invalid':0}
 for row in records:
  sha=row.get('sha256','')
  state,proof=index.get(sha,('pending',{}))
  # Um filtro de metadados nao pode substituir uma revisao visual posterior.
  if state=='accepted':
   try:
    p=base/row['arquivo']
    if not re.fullmatch(r'[a-f0-9]{64}',sha) or not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(base.resolve()) or not 0<p.stat().st_size<=MAX_IMAGE or hashlib.sha256(p.read_bytes()).hexdigest()!=sha or not all(row.get(k) for k in ('autor','licenca','pagina')):raise ValueError('integridade/procedencia')
    approved.append({**row,'triagem_visual':'accepted','triagem_evidencia':proof['reason'],'estilo_revisado':proof['style']})
   except (KeyError,ValueError,OSError):
    counts['invalid']+=1;continue
  counts[state]+=1
 dump(base/CATALOGO_APROVADO,approved)
 return {'counts':counts,'error':error,'arquivo':CATALOGO_APROVADO}

def record_visual_review(base,sha,decision,reason,style=''):
 """Operador declara revisao visual; nao inferir aprovacao via OCR ou metadados."""
 base=Path(base); index,error=triage_index(base)
 if error:raise ValueError(error)
 if decision not in ('accepted','rejected','pending') or not re.fullmatch(r'[a-f0-9]{64}',sha) or not str(reason).strip() or (decision=='accepted' and not str(style).strip()):raise ValueError('revisao incompleta')
 records=json.loads((base/'CATALOGO-IMAGENS.json').read_text('utf8'))
 if not any(r.get('sha256')==sha for r in records):raise ValueError('SHA nao catalogado')
 entry={'sha256':sha,'reason':str(reason)[:1000]}
 if decision=='accepted':entry['style']=str(style)[:200]
 index[sha]=(decision,entry)
 dump(base/TRIAGEM_FILE,{'schema':TRIAGEM_SCHEMA,'scope':'capturas de websites reais; aprovacao visual explicita','accepted':[r for st,r in index.values() if st=='accepted'],'rejected':[r for st,r in index.values() if st=='rejected'],'pending':[r for st,r in index.values() if st=='pending']})
 return export_reviewed(base,records)


def safe_dir(base,name):
 if not re.fullmatch(r'[a-zA-Z0-9_.-]{1,200}',name) or name in {'.','..'}:raise ValueError('nome inválido')
 p=base/name;p.mkdir(exist_ok=True,parents=True)
 if p.is_symlink() or not p.resolve().is_relative_to(base.resolve()):raise ValueError('pasta fora do destino')
 return p

def classify(text,css=''):
 for source,value in [('metadados da fonte',text),('CSS fornecido',css)]:
  m=GLASS.search(value or '')
  if m:return {'classe':'vidro_indicio','evidencia':source+': '+m.group(0)[:100],'confirmado_visualmente':False}
 return {'classe':'nao_classificado','evidencia':'sem descrição explícita ou CSS compatível','confirmado_visualmente':False}

def image_meta(raw):
 if len(raw)>MAX_IMAGE:raise ValueError('imagem acima de 20 MiB')
 with warnings.catch_warnings():
  warnings.simplefilter('error',Image.DecompressionBombWarning)
  with Image.open(io.BytesIO(raw)) as im:
   if im.format not in IMAGE_TYPES:raise ValueError('tipo não permitido')
   w,h=im.size
   if w*h>35_000_000 or min(w,h)<300:raise ValueError('dimensões fora do intervalo ou miniatura pequena')
   fmt=im.format;im.verify()
  with Image.open(io.BytesIO(raw)) as im:
   im.load();pix=list(im.convert('L').resize((9,8),Image.Resampling.LANCZOS).getdata());dh=sum((pix[y*9+x]>pix[y*9+x+1])<<(y*8+x) for y in range(8) for x in range(8))
 return {'sha256':hashlib.sha256(raw).hexdigest(),'largura':w,'altura':h,'bytes':len(raw),'formato':fmt,'dhash':f'{dh:016x}'}

def save_image(base,site,raw,meta,records):
 exclusion=metadata_exclusion(meta)
 if exclusion:raise ValueError('triagem metadados: '+exclusion)
 x=image_meta(raw);aspect=x['largura']/x['altura'];duplicate=next((r for r in records if r['sha256']==x['sha256'] or (abs(aspect-r['largura']/r['altura'])<.03 and (int(x['dhash'],16)^int(r['dhash'],16)).bit_count()<=3)),None)
 if duplicate:return {'estado':'duplicada','sha256':x['sha256'],'igual_a':duplicate['sha256']}
 folder=safe_dir(base,site);name=x['sha256'][:24]+IMAGE_TYPES[x['formato']];f=folder/name
 if f.exists():raise ValueError('arquivo existente sem registro; não sobrescrevo')
 tmp=folder/(name+'.part');tmp.write_bytes(raw);tmp.replace(f)
 cl=classify(meta.get('titulo','')+' '+meta.get('descricao',''),meta.get('css',''));row={**x,**meta,**cl,'site':site,'arquivo':str(f.relative_to(base)),'modificado':False,'estado':'salva','triagem_visual':'pending'};row['estilos']=estilos_de(meta.get('titulo','')+' '+meta.get('descricao','')+' '+meta.get('css',''));records.append(row);dump(folder/(name+'.json'),row)
 # Estilo e vidro sao apenas indicios antes da revisao. Nao criar copias de aprendizagem.
 return row

def plain(v):return re.sub(r'<[^>]+>','',html.unescape(str(v or '')))[:1000]

def network():return Buscador({'intervalo_web':8.0,'teto_bytes_web':MAX_IMAGE,'onion_ligado':False,'rotas':{},'rotas_alternativas':[],'lan_lista_branca':[],'web_pelo_tor':False,'robots_dispensado':['https://commons.wikimedia.org/w/api.php'],'timeout':15.0})

def rss_links(b):
 r=b.buscar_pagina('https://onepagelove.com/feed');status={k:r.get(k) for k in ['url','status','decisao','detalhe','bytes']}
 if r.get('decisao')!='lido' or r.get('status')!=200:return [],status
 try:
  if b'<!DOCTYPE' in r['corpo'].upper():raise ValueError('XML com DTD')
  root=XML.fromstring(r['corpo']);items=[]
  for item in root.findall('.//item'):
   link=item.findtext('link','');title=item.findtext('title','')
   if urlsplit(link).scheme=='https' and urlsplit(link).hostname in ('onepagelove.com','www.onepagelove.com'):items.append({'url':link,'titulo':title[:250],'origem':'RSS oficial'})
  return items,status
 except Exception as e:status['detalhe']='RSS inválido: '+type(e).__name__;return [],status

def commons_candidates(b,query,limit):
 params={'action':'query','format':'json','generator':'search','gsrnamespace':6,'gsrsearch':query,'gsrlimit':min(50,max(1,limit)),'prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iilimit':1,'iiextmetadatafilter':'LicenseShortName|LicenseUrl|Artist|ImageDescription'}
 if query=='ARQUIVOS-QA-CONFERIDOS':
  for k in ('generator','gsrnamespace','gsrsearch','gsrlimit'):params.pop(k,None)
  params['titles']='File:CX Unified Metrics dashboard screenshot.png|File:Dashboard example.png|File:Screenshot Dashboard.png|File:Screenshot of web app.png|File:Edit Requests Dashboard (BETA) Review Screen.png'
 r=b.buscar_pagina('https://commons.wikimedia.org/w/api.php?'+urlencode(params));
 if r.get('decisao')!='lido':return [],{k:r.get(k) for k in ['decisao','status','detalhe']}
 out=[]
 for p in json.loads(r['corpo']).get('query',{}).get('pages',{}).values():
  for i in p.get('imageinfo',[]):
   m=i.get('extmetadata',{});get=lambda k:plain(m.get(k,{}).get('value',''));lic=get('LicenseShortName');url=i.get('url','');page=i.get('descriptionurl','');
   if not re.fullmatch(r'CC BY(?:-SA)? [1-4]\.0|CC0|Public domain',lic,re.I) or urlsplit(url).hostname!='upload.wikimedia.org' or not get('LicenseUrl') or not get('Artist') or not page:continue
   if i.get('mime') not in ('image/png','image/jpeg','image/webp') or i.get('size',0)>MAX_IMAGE:continue
   out.append({'url':url,'pagina':page,'titulo':p.get('title',''),'descricao':get('ImageDescription'),'autor':get('Artist'),'licenca':lic,'licenca_url':get('LicenseUrl'),'origem':'Commons API e metadados do arquivo','largura_oficial':i.get('width',0),'altura_oficial':i.get('height',0)})
 return sorted(out,key=lambda x:x['largura_oficial']*x['altura_oficial'],reverse=True),{'decisao':'lido','status':200,'candidatas':len(out)}


COMMONS_CATEGORY='Category:Screenshots of websites'

def commons_category_candidates(b,continuation=None,limit=50):
 """Consulta somente metadados do namespace de arquivos da categoria oficial.
 Nao baixar imagens; o operador deve verificar a pagina, licenca e pixels.
 """
 params={'action':'query','format':'json','generator':'categorymembers','gcmtitle':COMMONS_CATEGORY,'gcmtype':'file','gcmlimit':min(50,max(1,int(limit))),'prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iilimit':1,'iiextmetadatafilter':'LicenseShortName|LicenseUrl|Artist|ImageDescription'}
 if continuation:
  if not isinstance(continuation,dict) or not continuation.get('gcmcontinue') or any(k not in ('continue','gcmcontinue') or not isinstance(v,str) or len(v)>4096 for k,v in continuation.items()):raise ValueError('cursor de categoria invalido')
  params.update(continuation)
 r=b.buscar_pagina('https://commons.wikimedia.org/w/api.php?'+urlencode(params))
 if r.get('decisao')!='lido' or r.get('status')!=200:return [],continuation,{k:r.get(k) for k in ('decisao','status','detalhe')}
 body=json.loads(r['corpo']);out=[]
 if 'error' in body:return [],continuation,{'decisao':'erro_api','status':200}
 for page in body.get('query',{}).get('pages',{}).values():
  for i in page.get('imageinfo',[]):
   m=i.get('extmetadata',{});get=lambda k:plain(m.get(k,{}).get('value',''));lic=get('LicenseShortName');url=i.get('url','');ref=i.get('descriptionurl','')
   if not re.fullmatch(r'CC BY(?:-SA)? [1-4]\.0|CC0|Public domain',lic,re.I) or urlsplit(url).scheme!='https' or urlsplit(url).hostname!='upload.wikimedia.org' or urlsplit(ref).scheme!='https' or urlsplit(ref).hostname!='commons.wikimedia.org' or not get('LicenseUrl') or not get('Artist'):continue
   if i.get('mime') not in ('image/png','image/jpeg','image/webp') or not 0<i.get('size',0)<=MAX_IMAGE:continue
   row={'url':url,'pagina':ref,'titulo':page.get('title',''),'descricao':get('ImageDescription'),'autor':get('Artist'),'licenca':lic,'licenca_url':get('LicenseUrl'),'origem':'Commons categoria Screenshots of websites','largura_oficial':i.get('width',0),'altura_oficial':i.get('height',0),'triagem_visual':'pending','download_automatico':False}
   if not metadata_exclusion(row):out.append(row)
 cursor=body.get('continue')
 if cursor and (not isinstance(cursor,dict) or cursor==continuation or any(k not in ('continue','gcmcontinue') or not isinstance(v,str) or len(v)>4096 for k,v in cursor.items()) or not cursor.get('gcmcontinue')):return out,None,{'decisao':'cursor_invalido','status':200,'candidatas':len(out)}
 return out,cursor,{'decisao':'lido','status':200,'candidatas':len(out),'origem':'categoria','possui_proxima_pagina':bool(cursor)}

class Colecao:
 def __init__(self,base=DESTINO):self.base=Path(base);self.lock=threading.RLock();self.state={'estado':'ocioso','sites':[]};self.thread=None;self.pause_event=threading.Event();self.cancel_event=threading.Event();self.ponto='nenhum';self.intervalo=10;self.contador=0
 def status(self):
  with self.lock:return json.loads(json.dumps(self.state))
 def start(self,comando,meta=None,ponto='nenhum',intervalo=10,resume=False):
  plan=parse(comando,meta);
  if ponto not in ('nenhum','fonte','imagens') or not 1<=int(intervalo)<=500:raise ValueError('Ponto de parada inválido')
  with self.lock:
   if self.thread and self.thread.is_alive():raise ValueError('Já há uma coleta em andamento.')
   previous=self.state;self.pause_event.clear();self.cancel_event.clear();self.ponto=ponto;self.intervalo=int(intervalo);self.contador=0
   self.state={'estado':'processando','meta_por_site':plan['meta_por_site'],'sites':[{**s,'estado':'fila','imagens':0,'links':0,'vidro':0,'duplicadas':0} for s in plan['sites']],'pasta':str(self.base),'comando':comando,'atual':'Preparando pastas','ponto':ponto,'intervalo':self.intervalo,'retomar_apos':previous.get('retomar_apos',0),'checkpoint':previous.get('checkpoint','novo')}
   self.thread=threading.Thread(target=self._run,args=(plan,),daemon=True);self.thread.start();return self.status()
 def pause(self):
  with self.lock:
   if not self.thread or not self.thread.is_alive():raise ValueError('Nenhum trabalho executando. Use Continuar.')
   self.pause_event.set();self.state['estado']='pausando';self._persist();return self.status()
 def resume(self):
  with self.lock:
   if self.thread and self.thread.is_alive():self.pause_event.clear();self.state['estado']='aguardando_limite' if self.state.get('retomar_apos',0)>time.time() else 'processando';return self.status()
   prev=self.state
   if not prev.get('comando'):raise ValueError('Nenhum checkpoint; use Iniciar coleta.')
   return self.start(prev['comando'],prev.get('meta_por_site'),prev.get('ponto','nenhum'),prev.get('intervalo',10),resume=True)
 def restart(self):
  with self.lock:
   if self.thread and self.thread.is_alive():raise ValueError('Pause a tarefa e use Continuar; nova rodada só após finalizar.')
   prev=self.state
   if not prev.get('comando'):raise ValueError('Nenhuma rodada anterior')
   return self.start(prev['comando'],prev.get('meta_por_site'),prev.get('ponto','nenhum'),prev.get('intervalo',10),resume=True)
 def set_breakpoint(self,ponto,intervalo):
  if ponto not in ('nenhum','fonte','imagens') or not 1<=int(intervalo)<=500:raise ValueError('Ponto de parada inválido')
  with self.lock:self.ponto=ponto;self.intervalo=int(intervalo);self.state.update(ponto=ponto,intervalo=self.intervalo);self._persist();return self.status()
 def _boundary(self,where,saved=False,source_done=False):
  if saved:self.contador+=1
  if (source_done and self.ponto=='fonte') or (saved and self.ponto=='imagens' and self.contador%self.intervalo==0):self.pause_event.set()
  self.state['checkpoint']=where;self._persist()
  while self.pause_event.is_set():
   self.state['estado']='pausado';self._persist();time.sleep(.45)
  self.state['estado']='processando'
 def _wait_limit(self,until):
  while time.time()<until:
   if self.pause_event.is_set():self._boundary('limite de taxa: pausa manual')
   self.state['estado']='aguardando_limite';self.state['retomar_apos']=until;self.state['atual']='Esperando janela autorizada pelo servidor';self._persist();time.sleep(min(15,max(1,until-time.time())))
  self.state['retomar_apos']=0;self.state['estado']='processando'
 def _persist(self):dump(self.base/'STATUS.json',self.state)
 def _run(self,plan):
  try:
   self.base.mkdir(parents=True,exist_ok=True);safe_dir(self.base,'EFEITO-DE-VIDRO');safe_dir(self.base,'ENTRADA-AUTORIZADA');[safe_dir(safe_dir(self.base,'ESTILOS'),x) for x in ESTILOS];dump(self.base/'PLANO.json',plan);b=network();records=[];state_by={};pending=[];old_global=self.state.get('retomar_apos',0)
   for d in self.base.iterdir():
    if d.is_dir() and '.' in d.name and not d.is_symlink():records.extend(json.loads(f.read_text('utf8')) for f in d.glob('*.json') if re.fullmatch(r'[a-f0-9]{24}\.(png|jpg|webp)\.json',f.name))
   for source,row in zip(plan['sites'],self.state['sites']):
    name=source['site'];d=safe_dir(self.base,name);cpfile=d/'CHECKPOINT.json';old=json.loads(cpfile.read_text('utf8')) if cpfile.is_file() else {};links=[{'url':'https://'+name+'/','titulo':'Página inicial','origem':'comando do usuário'}];ref=d/'REFERENCIAS.json'
    if ref.exists():
     try:links=json.loads(ref.read_text('utf8')).get('links',links)
     except ValueError:pass
    q={'source':source,'row':row,'path':d,'checkpoint':cpfile,'links':links,'search_index':int(old.get('search_index',0)),'candidates':old.get('candidates',[]),'attempted':old.get('attempted',[]),'cooldown':float(old.get('cooldown',0)),'interval':max(8,float(old.get('interval',8))),'rss_done':bool(old.get('rss_done',False)),'local_done':False,'reports':old.get('reports',[]),'category_continue':old.get('category_continue'),'category_done':bool(old.get('category_done',False)),'category_pages':int(old.get('category_pages',0)),'category_candidates':old.get('category_candidates',[])}
    if name=='commons.wikimedia.org' and old_global>q['cooldown']:q['cooldown']=old_global
    state_by[name]=q;pending.append(q);self._sync_row(q,records)
   # Fair round-robin: at most one network search, one media request or one source-local import slice per visit.
   while pending:
    progressed=False
    for q in list(pending):
     name=q['source']['site'];row=q['row'];self._boundary('fila '+name)
     if row['imagens']>=plan['meta_por_site']:row['estado']='meta_atingida';self._save_source(q,records);pending.remove(q);continue
     now=time.time()
     if q['cooldown']>now:row['estado']='aguardando_limite';self._save_source(q,records);continue
     row['estado']='processando';self.state['estado']='processando';self.state['atual']=name;self._persist();progressed=True
     try:
      if not q['local_done']:
       self._local_authorized(q,records,plan['meta_por_site']);q['local_done']=True;self._sync_row(q,records)
       if row['imagens']>=plan['meta_por_site']:row['estado']='meta_atingida';self._save_source(q,records);pending.remove(q);continue
      mode=q['source']['modo']
      if mode in ('restrito','revisao'):
       row['estado']='aguarda_permissao';self._save_source(q,records);pending.remove(q);self._boundary('fonte encerrada: '+name,source_done=True);continue
      if mode=='rss':
       if not q['rss_done']:
        extra,result=rss_links(b);q['reports'].append(result)
        if result.get('status')==429:self._cooldown(q,result,b,'onepagelove.com');self._save_source(q,records);continue
        q['rss_done']=True;q['links'].extend(extra)
       row['estado']='parcial';self._save_source(q,records);pending.remove(q);self._boundary('RSS concluído: '+name,source_done=True);continue
      if mode=='commons':
       if not q['category_done']:
        self.state['atual']=name+' / categoria oficial website';self._boundary('categoria '+COMMONS_CATEGORY);b.cfg['intervalos_host']['commons.wikimedia.org']=q['interval']
        category,cursor,result=commons_category_candidates(b,q['category_continue'],50);q['reports'].append(result)
        if result.get('status')==429:self._cooldown(q,result,b,'commons.wikimedia.org');self._save_source(q,records);continue
        if result.get('decisao')!='lido':row['estado']='parcial';self._save_source(q,records);pending.remove(q);self._boundary('categoria interrompida; cursor preservado '+name,source_done=True);continue
        q['category_pages']+=1;seen_cat={a['url'] for a in q['category_candidates']}
        for a in category:
         if a['url'] not in seen_cat:q['category_candidates'].append(a);seen_cat.add(a['url']);q['links'].append({'url':a['pagina'],'titulo':a['titulo'],'origem':'Commons categoria, aguardando triagem visual'})
        q['category_continue']=cursor;q['category_done']=not bool(cursor);self._save_source(q,records);continue
       terms=['ARQUIVOS-QA-CONFERIDOS',*TERMOS_UI];done_urls={x.get('url') for x in records if x['site']==name};v=next((x for x in q['candidates'] if x['url'] not in done_urls and x['url'] not in q['attempted']),None)
       if v:
        excluded=metadata_exclusion(v)
        if excluded:q['attempted'].append(v['url']);q['reports'].append({'arquivo':v['titulo'],'decisao':'excluido_metadados','motivo':excluded});self._save_source(q,records);continue
        self.state['atual']=name+' — '+v['titulo'];self._boundary('imagem '+v['titulo']);b.cfg['intervalos_host']['upload.wikimedia.org']=q['interval'];resp=b.buscar_pagina(v['url'],aceitar_midia=True)
        if resp.get('status')==429:self._cooldown(q,resp,b,'upload.wikimedia.org');self._save_source(q,records);continue
        q['attempted'].append(v['url'])
        if resp.get('decisao')=='lido' and resp.get('status')==200 and urlsplit(resp.get('url_final','')).hostname=='upload.wikimedia.org':
         try:out=save_image(self.base,name,resp['corpo'],v,records);row['duplicadas']+=out['estado']=='duplicada';self._sync_row(q,records);self._boundary('imagem verificada '+v['titulo'],saved=out['estado']=='salva')
         except (ValueError,OSError) as e:q['reports'].append({'arquivo':v['titulo'],'erro':str(e)[:120]})
        else:q['reports'].append({'arquivo':v['titulo'],'decisao':resp.get('decisao'),'status':resp.get('status')})
        self._save_source(q,records);continue
       if q['search_index']<len(terms):
        term=terms[q['search_index']];self.state['atual']=name+' — '+term;self._boundary('consulta '+term);b.cfg['intervalos_host']['commons.wikimedia.org']=q['interval'];items,result=commons_candidates(b,term,min(50,plan['meta_por_site']));q['reports'].append({'termo':term,**result})
        if result.get('status')==429:self._cooldown(q,result,b,'commons.wikimedia.org');self._save_source(q,records);continue
        q['search_index']+=1;seen={x['url'] for x in q['candidates']}
        for x in items:
         label=x['titulo']+' '+x['descricao'];
         if x['url'] not in seen and re.search(r'website|web app|web interface|dashboard|landing page|interface screenshot|software user interface',label,re.I) and not metadata_exclusion(x):q['candidates'].append(x);seen.add(x['url']);q['links'].append({'url':x['pagina'],'titulo':x['titulo'],'origem':'Commons API'})
        q['candidates'].sort(key=lambda x:x['largura_oficial']*x['altura_oficial'],reverse=True);self._save_source(q,records);continue
       row['estado']='parcial';self._save_source(q,records);pending.remove(q);self._boundary('catálogo permitido esgotado: '+name,source_done=True);continue
      row['estado']='aguarda_permissao';self._save_source(q,records);pending.remove(q)
     except Exception as e:row['estado']='erro';q['reports'].append({'erro':type(e).__name__+': '+str(e)[:160]});self._save_source(q,records);pending.remove(q)
    if pending and not progressed:
     times=[q['cooldown'] for q in pending if q['cooldown']>time.time()];until=min(times) if times else time.time()+1;self.state['estado']='aguardando_limite';self.state['retomar_apos']=until;self.state['atual']='Todas as fontes elegíveis aguardam seu prazo individual';self._persist();time.sleep(min(5,max(.5,until-time.time())))
   dump(self.base/'CATALOGO-IMAGENS.json',records);self.state['triagem']=export_reviewed(self.base,records);self.state['estado']='concluido_com_limites' if any(x['estado']!='meta_atingida' for x in self.state['sites']) else 'concluido';self.state['retomar_apos']=0;self.state['atual']='Fim da rodada';self._persist()
  except Exception as e:self.state['estado']='erro';self.state['atual']=type(e).__name__+': '+str(e)[:200];self._persist()
 def _sync_row(self,q,records):
  name=q['source']['site'];row=q['row'];row['imagens']=sum(x['site']==name for x in records);row['vidro']=sum(x['site']==name and x['classe']=='vidro_indicio' for x in records);row['links']=len({x['url'] for x in q['links']});row['retomar_apos']=q['cooldown'];row['intervalo_segundos']=q['interval'];row['checkpoint']=f"{q['search_index']} consultas; {len(q['attempted'])} arquivos avaliados";row['rede']=q['reports'][-1] if q['reports'] else None
 def _save_source(self,q,records):
  self._sync_row(q,records);
  if q['source']['modo']=='commons':dump(q['path']/'CANDIDATOS-CATEGORIA-DESIGN.json',q['category_candidates'])
  dump(q['checkpoint'],{k:q[k] for k in ['search_index','candidates','attempted','cooldown','interval','rss_done','reports','category_continue','category_done','category_pages','category_candidates']});dump(q['path']/'REFERENCIAS.json',{'fonte':q['source'],'links':q['links'],'resultado':q['row']});dump(self.base/'CATALOGO-IMAGENS.json',records);self.state['triagem']=export_reviewed(self.base,records);self._persist()
 def _cooldown(self,q,result,b,host):
  m=re.search(r'Retry-After: (\d+)',str(result.get('detalhe','')));delay=max(60,int(m.group(1))) if m else 3600;q['cooldown']=time.time()+delay;q['interval']=min(60,max(12,q['interval']*2));b.cfg['intervalos_host'][host]=q['interval'];q['row']['estado']='aguardando_limite';q['reports'].append({'estado':'limite temporário','host':host,'retomar_apos':q['cooldown'],'ritmo':q['interval']});self.state['checkpoint']='Cooldown individual: '+q['source']['site']
 def _local_authorized(self,q,records,goal):
  name=q['source']['site'];ent=safe_dir(safe_dir(self.base,'ENTRADA-AUTORIZADA'),name);manifest=ent/'manifest.json'
  if not manifest.is_file():return
  items=json.loads(manifest.read_text('utf8'))
  if not isinstance(items,list) or len(items)>5000:raise ValueError('manifesto inválido')
  candidates=[]
  for x in items:
   if not isinstance(x,dict) or x.get('autorizado') is not True or not all(x.get(k) for k in ['arquivo','pagina','autor','licenca','permissao']):continue
   f=ent/Path(x['arquivo']).name
   if not f.is_file() or f.is_symlink() or not f.resolve().is_relative_to(ent.resolve()) or f.stat().st_size>MAX_IMAGE:continue
   try:m=image_meta(f.read_bytes());candidates.append((m['largura']*m['altura'],f,x))
   except (ValueError,OSError):continue
  for _,f,x in sorted(candidates,key=lambda q:q[0],reverse=True):
   if sum(a['site']==name for a in records)>=goal:break
   self._boundary(name+' importação '+f.name)
   try:res=save_image(self.base,name,f.read_bytes(),{k:x[k] for k in ('pagina','autor','licenca','permissao','titulo','descricao','css','licenca_url') if k in x},records);q['row']['duplicadas']+=res['estado']=='duplicada';self._sync_row(q,records);self._boundary(name+' importação verificada',saved=res['estado']=='salva')
   except (ValueError,OSError):continue
