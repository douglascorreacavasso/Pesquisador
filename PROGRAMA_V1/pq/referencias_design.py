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
 x=image_meta(raw);aspect=x['largura']/x['altura'];duplicate=next((r for r in records if r['sha256']==x['sha256'] or (abs(aspect-r['largura']/r['altura'])<.03 and (int(x['dhash'],16)^int(r['dhash'],16)).bit_count()<=3)),None)
 if duplicate:return {'estado':'duplicada','sha256':x['sha256'],'igual_a':duplicate['sha256']}
 folder=safe_dir(base,site);name=x['sha256'][:24]+IMAGE_TYPES[x['formato']];f=folder/name
 if f.exists():raise ValueError('arquivo existente sem registro; não sobrescrevo')
 tmp=folder/(name+'.part');tmp.write_bytes(raw);tmp.replace(f)
 cl=classify(meta.get('titulo','')+' '+meta.get('descricao',''),meta.get('css',''));row={**x,**meta,**cl,'site':site,'arquivo':str(f.relative_to(base)),'modificado':False,'estado':'salva'};row['estilos']=estilos_de(meta.get('titulo','')+' '+meta.get('descricao','')+' '+meta.get('css',''));records.append(row);dump(folder/(name+'.json'),row)
 for estilo in row['estilos']:
  g=safe_dir(safe_dir(base,'ESTILOS'),estilo);g=safe_dir(g,site);ref=g/name
  if not ref.exists():
   try:ref.hardlink_to(f)
   except OSError:shutil.copy2(f,ref)
  dump(g/(name+'.json'),row)
 if cl['classe']=='vidro_indicio':
  g=safe_dir(base,'EFEITO-DE-VIDRO');g=safe_dir(g,site);copy=g/name
  if not copy.exists():
   try:copy.hardlink_to(f)
   except OSError:shutil.copy2(f,copy)
  dump(g/(name+'.json'),row)
 return row

def plain(v):return re.sub(r'<[^>]+>','',html.unescape(str(v or '')))[:1000]

def network():return Buscador({'intervalo_web':3.0,'teto_bytes_web':MAX_IMAGE,'onion_ligado':False,'rotas':{},'rotas_alternativas':[],'lan_lista_branca':[],'web_pelo_tor':False,'robots_dispensado':['https://commons.wikimedia.org/w/api.php'],'timeout':15.0})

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
   self.base.mkdir(parents=True,exist_ok=True);safe_dir(self.base,'EFEITO-DE-VIDRO');safe_dir(self.base,'ENTRADA-AUTORIZADA');[safe_dir(safe_dir(self.base,'ESTILOS'),x) for x in ESTILOS];dump(self.base/'PLANO.json',plan);b=network();records=[]
   # Reuse prior metadata for exact/near duplicates, not regenerate or overwrite.
   for d in self.base.iterdir():
    if d.is_dir() and '.' in d.name and not d.is_symlink():records.extend(json.loads(f.read_text('utf8')) for f in d.glob('*.json') if re.fullmatch(r'[a-f0-9]{24}\.(png|jpg|webp)\.json',f.name))
   for s,row in zip(plan['sites'],self.state['sites']):
    self._boundary('antes de '+s['site']);name=s['site'];d=safe_dir(self.base,name);row['imagens']=sum(q['site']==name for q in records);row['vidro']=sum(q['site']==name and q['classe']=='vidro_indicio' for q in records);row['estado']='processando';self.state['atual']=name;self._persist();links=[{'url':'https://'+name+'/','titulo':'Página inicial','origem':'comando do usuário'}];err=None
    try:
     if s['modo']=='rss':extra,err=rss_links(b);links.extend(extra)
     elif s['modo']=='commons':
      imgs=[];searches=[];seen=set()
      if self.state.get('retomar_apos',0)>time.time():self._wait_limit(self.state['retomar_apos'])
      cached=d/'CANDIDATAS.json';cache=json.loads(cached.read_text('utf8')) if cached.is_file() else None
      if cache:imgs=cache.get('imagens',[]);searches=cache.get('consultas',[]);seen={x['url'] for x in imgs}
      for term in ([] if cache else ['ARQUIVOS-QA-CONFERIDOS',*TERMOS_UI]):
       self._boundary(name+' consulta '+term);self.state['atual']=name+' — '+term;self._persist();items,result=commons_candidates(b,term,min(50,plan['meta_por_site']));searches.append({'termo':term,**result})
       if result.get('status')==429:break
       for x in items:
        if x['url'] not in seen and re.search(r'interface|dashboard|website|web app|screenshot|application|software',x['titulo']+' '+x['descricao'],re.I):seen.add(x['url']);imgs.append(x)
      dump(cached,{'imagens':imgs,'consultas':searches});err={'consultas':searches,'candidatas':len(imgs)};imgs.sort(key=lambda x:x['largura_oficial']*x['altura_oficial'],reverse=True);links.extend({'url':x['pagina'],'titulo':x['titulo'],'origem':'Commons API'} for x in imgs)
      for x in imgs:
       if sum(q['site']==name for q in records)>=plan['meta_por_site']:break
       if any(q.get('url')==x['url'] for q in records):continue
       self._boundary(name+' imagem '+x['titulo']);resp=b.buscar_pagina(x['url'],aceitar_midia=True)
       while resp.get('status')==429:
        row['limite_taxa']=True; m=re.search(r'Retry-After: (\d+)',str(resp.get('detalhe','')));delay=max(60,int(m.group(1))) if m else 3600;self.state['retomar_apos']=time.time()+delay;self._persist();self._wait_limit(self.state['retomar_apos']);self._boundary(name+' retomando imagem '+x['titulo']);resp=b.buscar_pagina(x['url'],aceitar_midia=True)
       if resp.get('decisao')!='lido' or resp.get('status')!=200:continue
       if urlsplit(resp.get('url_final','')).hostname!='upload.wikimedia.org':continue
       try:res=save_image(self.base,name,resp['corpo'],x,records);row['duplicadas']+=res['estado']=='duplicada'
       except (ValueError,OSError):continue
       row['imagens']=sum(q['site']==name for q in records);self._boundary(name+' imagem verificada',saved=res['estado']=='salva')
     # Only local user-authorized exports for other sources; no bulk network extraction.
     ent=safe_dir(safe_dir(self.base,'ENTRADA-AUTORIZADA'),name);manifest=ent/'manifest.json'
     if manifest.is_file():
      items=json.loads(manifest.read_text('utf8'))
      if not isinstance(items,list) or len(items)>5000:raise ValueError('manifesto inválido')
      candidates=[]
      for x in items:
       if not isinstance(x,dict) or x.get('autorizado') is not True or not all(x.get(k) for k in ['arquivo','pagina','autor','licenca','permissao']):continue
       f=ent/Path(x['arquivo']).name
       if not f.is_file() or f.is_symlink() or not f.resolve().is_relative_to(ent.resolve()) or f.stat().st_size>MAX_IMAGE:continue
       try:raw=f.read_bytes();m=image_meta(raw);candidates.append((m['largura']*m['altura'],f,x))
       except (ValueError,OSError):continue
      for _,f,x in sorted(candidates,key=lambda q:q[0],reverse=True):
       self._boundary(name+' importação '+f.name)
       if sum(q['site']==name for q in records)>=plan['meta_por_site']:break
       try:res=save_image(self.base,name,f.read_bytes(),{k:x[k] for k in ('pagina','autor','licenca','permissao','titulo','descricao','css','licenca_url') if k in x},records);row['duplicadas']+=res['estado']=='duplicada'
       except (ValueError,OSError):continue
       row['imagens']=sum(q['site']==name for q in records);self._boundary(name+' importação verificada',saved=res['estado']=='salva')
     row['estado']='meta_atingida' if sum(q['site']==name for q in records)>=plan['meta_por_site'] else ('aguarda_permissao' if s['modo'] in ('restrito','revisao') else 'parcial')
    except Exception as e:row['estado']='erro';err={'detalhe':type(e).__name__+': '+str(e)[:160]}
    row.update(links=len({q['url'] for q in links}),imagens=sum(q['site']==name for q in records),vidro=sum(q['site']==name and q['classe']=='vidro_indicio' for q in records),rede=err)
    dump(d/'REFERENCIAS.json',{'fonte':s,'links':links,'resultado':row});self._boundary('fonte concluída: '+name,source_done=True)
   dump(self.base/'CATALOGO-IMAGENS.json',records);self.state['estado']='concluido_com_limites' if any(r['estado']!='meta_atingida' for r in self.state['sites']) else 'concluido';self.state['atual']='Fim da rodada';self._persist()
  except Exception as e:self.state['estado']='erro';self.state['atual']=type(e).__name__+': '+str(e)[:200];self._persist()