"""CAIN R24: offline plan of missing research evidence. Never opens URLs."""
import hashlib,json,sqlite3,subprocess
from pathlib import Path
from contextlib import closing
from . import cobertura
ENGINE=Path(__file__).resolve().parent/'cain24'
DOMAIN='pesquisador-cain'
OPTIONS={
    'sem_achados':('rever_termos_locais','inventariar_fontes_locais'),
    'sem_leitura':('solicitar_copia_autorizada','inventariar_fontes_locais'),
    'truncada':('solicitar_copia_autorizada','mapear_trechos_ausentes'),
    'sem_hash':('solicitar_copia_autorizada','rever_metadados_locais')}
ACTIONS={'rever_termos_locais':'Revisar termos e escopo localmente.',
    'inventariar_fontes_locais':'Inventariar fontes locais autorizadas sem abrir endereços.',
    'solicitar_copia_autorizada':'Sugerir obtenção de cópia autorizada, somente como etapa futura.',
    'mapear_trechos_ausentes':'Mapear trechos que faltam no material disponível.',
    'rever_metadados_locais':'Rever metadados já existentes, sem simular hash.',
    'revisao_humana':'Revisão humana de procedência e cobertura antes de qualquer nova busca.'}

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def vendor():
    for name,sha in json.loads((ENGINE/'MANIFEST.json').read_text('utf-8')).items():
        if hashlib.sha256((ENGINE/name).read_bytes()).hexdigest()!=sha:raise ValueError('CAIN integrity')
def open_db(path):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(path,timeout=5)
    try:
        db.execute('CREATE TABLE IF NOT EXISTS plans(id TEXT PRIMARY KEY,category TEXT NOT NULL,steps TEXT NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS graph(id INTEGER PRIMARY KEY CHECK(id=1),state TEXT NOT NULL)')
        return db
    except Exception:
        db.close();raise
def request(category,votes=None):
    votes=votes or {}
    options=sorted(OPTIONS[category],key=lambda x:(-votes.get(x,0),x))
    actions=[dict(id=x,role=x,requires=[[0,0,0]],delta=[],assign=[[0,i]]) for i,x in enumerate(options,1)]
    actions.append(dict(id='revisao_humana',role='revisao_humana',requires=[[0,1,2],[1,0,0]],delta=[],assign=[[1,1]]))
    return dict(version=3,goal='plan',id=category.replace('_','-'),context=dict(domain=DOMAIN,initial=[0,0],limits=[2,1],target=[[0,1,2],[1,1,1]],actions=actions,horizon=2),constraints=dict(budget=45,alternatives=2))
def propose(category,votes=None):
    q=request(category,votes)
    result=subprocess.run(['node',str(ENGINE/'bridge-r24.cjs')],input=json.dumps(dict(action='request',request=q,memory={})),encoding='utf-8',capture_output=True,timeout=12,check=True)
    r=json.loads(result.stdout)
    if not r.get('ok'):raise ValueError('CAIN refused')
    r=r['result']
    if r.get('version')!=3 or r.get('id')!=q['id'] or r.get('used',46)>45:raise ValueError('invalid reply')
    plans=[]
    for a in r.get('alternatives',[]):
        p=a.get('path')
        if not isinstance(p,list) or len(p)!=2 or p[0] not in OPTIONS[category] or p[1]!='revisao_humana':raise ValueError('invalid plan')
        if p not in plans:plans.append(p)
    return plans,r.get('used')
def preparar(res,quero,db_path=None):
    # Research cancellation or non-document work remains unchanged.
    if res.get('decisao')!='ok' or 'texto' not in quero:return None
    achados=res.get('achados') or []
    docs=[]
    for a in achados:
        if not isinstance(a,dict) or a.get('tipo') not in ('texto','referencia'):continue
        docs.append({'url':a.get('url'),'extra':a.get('extra') if isinstance(a.get('extra'),dict) else {'leituras':a.get('leituras')}})
    counts=cobertura.resumir(docs)
    gaps=[x for x in OPTIONS if x!='sem_achados' and counts[x]]
    if not docs:gaps=['sem_achados']
    if not gaps:return None
    report=dict(motor='CAIN R24 symbolic',estado='abstencao',cobertura_original=counts,planos=[],scope='Plano de revisão local, sem abrir fontes ou confirmar veracidade.')
    try:
        vendor()
        votes={}
        if db_path and Path(db_path).is_file():
            with closing(open_db(db_path)) as db:
                row=db.execute('SELECT state FROM graph WHERE id=1').fetchone()
                if row:
                    for edge in json.loads(row[0])['arestas']:
                        votes[edge['acao']]=votes.get(edge['acao'],0)+edge['acertos']-edge['erros']
        for category in gaps:
            paths,used=propose(category,votes)
            for path in paths:
                report['planos'].append(dict(categoria=category,acoes=path,passos=[ACTIONS[x] for x in path],verificado_estrutura=True,executado=False,transicoes=used))
        if report['planos']:report['estado']='planos_de_revisao_propostos'
    except (ValueError,KeyError,TypeError,OSError,sqlite3.Error,subprocess.SubprocessError):
        report['estado']='motor_indisponivel';report['planos']=[]
    return report
def registrar(db_path,report,sessao):
    # Successful planning is structural evidence, not success at research.
    if not report or report.get('estado')!='planos_de_revisao_propostos' or not sessao:return False
    vendor()
    with closing(open_db(db_path)) as db,db:
        inserted=0
        for p in report['planos']:
            category=p['categoria'];steps=p['acoes']
            if category not in OPTIONS or len(steps)!=2 or steps[0] not in OPTIONS[category] or steps[1]!='revisao_humana':raise ValueError('invalid plan')
            rid=digest({'session':str(sessao),'category':category,'steps':steps})
            inserted+=db.execute('INSERT OR IGNORE INTO plans VALUES (?,?,?)',(rid,category,json.dumps(steps))).rowcount
        if not inserted and db.execute('SELECT 1 FROM graph WHERE id=1').fetchone():return True
        events=[dict(id=i,cat=c,path=json.loads(p)) for i,c,p in db.execute('SELECT id,category,steps FROM plans ORDER BY id')]
        r=subprocess.run(['node',str(Path(__file__).with_name('cain_research_graph.cjs'))],input=json.dumps(events),encoding='utf-8',capture_output=True,check=True,timeout=12)
        g=json.loads(r.stdout)
        if g.get('projeto')!=DOMAIN:raise ValueError('invalid graph')
        db.execute('INSERT INTO graph VALUES (1,?) ON CONFLICT(id) DO UPDATE SET state=excluded.state',(json.dumps(g),))
        return True
