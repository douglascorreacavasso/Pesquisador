"""Triagem local de resultados textuais já salvos. Não busca URLs nem estima verdade."""
from collections import Counter, defaultdict
import hashlib
import json
import math
from .qualidade import normalizar, relevancia
from .cobertura import classificar

VERSAO = "pq-triagem-confirmada/1"
CAMPOS = ("bm25", "cobertura_consulta", "cobertura_titulo", "leitura_completa",
          "leitura_truncada", "foco_titulo")
MAX_DOCS = 300
PESOS_INICIAIS = (.65, .22, .13, .0, .0, .0)
IGNORAR = frozenset("a o as os de do da dos das em e por para no na nos nas um uma como que com sobre".split())


def termos(s):
    return [k for k in normalizar(s).split() if k not in IGNORAR][:256]


def chave_topico(alvo):
    return hashlib.sha256(" ".join(sorted(set(termos(alvo)))).encode()).hexdigest()


def sinais(alvo, docs):
    q=set(termos(alvo)[:32])
    if not q or not docs: return []
    X=[]
    for d in docs:
        title=termos(d.get("titulo"))
        body=termos(d.get("trecho"))
        all_terms=title+title+body
        cov,_=relevancia((d.get("titulo") or "")+" "+(d.get("trecho") or ""),q)
        ev=classificar(d)["estado"]
        extra=d.get("extra") or {}
        foco=ev in {"completa","truncada"} and extra.get("foco")=="titulo" if isinstance(extra,dict) else False
        X.append((Counter(all_terms),len(all_terms),cov,len(q.intersection(title))/len(q),ev,foco))
    avg=max(1,sum(t[1] for t in X)/len(X))
    df={k:sum(k in tf for tf,*_ in X) for k in q}
    scores=[sum(math.log1p((len(X)-df[k]+.5)/(df[k]+.5))*tf[k]*2.2/
                (tf[k]+1.2*(.25+.75*n/avg)) for k in sorted(q) if tf[k])
            for tf,n,*_ in X]
    mx=max(max(scores),1e-12)
    return [[s/mx,c,t,float(e=="completa"),float(e=="truncada"),float(f)]
            for s,(_,_,c,t,e,f) in zip(scores,X)]


def ajustar(rows):
    """Ranking par a par usando apenas graus humanos explícitos e tópicos distintos."""
    comparacoes=[]
    por_pesquisa=defaultdict(list)
    for r in rows:
        por_pesquisa[(r["topico"],r["pesquisa_id"])].append((json.loads(r["sinais"]),int(r["grau"])))
    usados=set()
    for (topic,pid),lista in sorted(por_pesquisa.items()):
        pares=[[a-b for a,b in zip(x,y)] for x,l in lista for y,k in lista if l>k][:80]
        if pares:
            usados.add(topic);comparacoes.extend((p,1/len(pares)) for p in pares)
    if len(usados)<3 or len(comparacoes)<9:return None
    w=list(PESOS_INICIAIS)
    for _ in range(160):
        g=[0.]*len(w)
        for x,peso in comparacoes:
            z=sum(a*b for a,b in zip(x,w))
            e=peso/(1+math.exp(max(-20,min(20,z))))
            for j,v in enumerate(x):g[j]+=e*v
        for j in range(len(w)):
            w[j]=min(1.8,max(0.,w[j]+.18*(g[j]/len(usados)-.08*(w[j]-PESOS_INICIAIS[j]))))
    return {"versao":VERSAO,"pesos":[round(v,6) for v in w],"topicos":len(usados),"pares":len(comparacoes)}


def ordenar(alvo, docs, modelo=None):
    fs=sinais(alvo,docs)
    def score(i):
        if not fs:return 0.
        x=fs[i]
        if not modelo:return x[0]
        # Documento fora do léxico não é promovido só por ter um hash.
        if not x[1]:return 0.
        return sum(a*b for a,b in zip(modelo["pesos"],x))
    return sorted(range(len(docs)),key=lambda i:(-score(i),i))


class Triagem:
    def __init__(self, bd):
        self.bd=bd

    def _dados(self,pid):
        if type(pid) is not int or pid<1:raise ValueError("Pesquisa inválida.")
        p=self.bd.um("SELECT id,alvo FROM pesquisas WHERE id=?",(pid,))
        if not p:raise ValueError("Pesquisa não encontrada.")
        docs=self.bd.q("""SELECT id,pesquisa_id,tipo,url,titulo,trecho,relevancia,extra FROM achados
                         WHERE pesquisa_id=? AND tipo IN ('texto','referencia') ORDER BY id LIMIT ?""",(pid,MAX_DOCS))
        return p["alvo"],docs

    def feedback(self,pid,doc,grau,confirmado):
        if confirmado is not True or type(doc) is not int or type(grau) is not int or grau not in (0,1,2):
            raise ValueError("Confirme explicitamente a pertinência documental: 0, 1 ou 2.")
        with self.bd.transacao():
            alvo,docs=self._dados(pid)
            if doc not in [d["id"] for d in docs]:raise ValueError("Achado textual não pertence à consulta da triagem.")
            X=sinais(alvo,docs)
            if not X:raise ValueError("Consulta sem termos úteis.")
            f=X[next(i for i,d in enumerate(docs) if d["id"]==doc)]
            old=self.bd.um("SELECT grau,sinais FROM triagem_feedback WHERE pesquisa_id=? AND achado_id=?",(pid,doc))
            txt=json.dumps(f,separators=(',',':'))
            if old and old=={"grau":grau,"sinais":txt}:return {"novo":False}
            self.bd.x("""INSERT INTO triagem_feedback(pesquisa_id,achado_id,topico,grau,sinais)
                      VALUES(?,?,?,?,?) ON CONFLICT(pesquisa_id,achado_id) DO UPDATE
                      SET grau=excluded.grau,sinais=excluded.sinais,topico=excluded.topico""",
                      (pid,doc,chave_topico(alvo),grau,txt))
        return {"novo":True}

    def listar(self,pid):
        with self.bd.transacao():
            alvo,docs=self._dados(pid)
            rs=self.bd.q("""SELECT f.pesquisa_id,f.topico,f.grau,f.sinais FROM triagem_feedback f
             JOIN achados a ON a.id=f.achado_id AND a.pesquisa_id=f.pesquisa_id
             JOIN pesquisas p ON p.id=f.pesquisa_id
             WHERE f.pesquisa_id<>? AND f.topico<>? ORDER BY f.achado_id DESC LIMIT 600""",
             (pid,chave_topico(alvo)))
        m=ajustar(rs)
        triagem=ordenar(alvo,docs,m)
        return {"estado":"experimental" if m else "bm25_sem_feedback_suficiente",
                "modelo":m,"lista":[{"id":docs[i]["id"],"cobertura":classificar(docs[i])["estado"]} for i in triagem],
                "limite_documentos":MAX_DOCS,"escopo":"Reordena achados textuais locais. Cobertura não certifica veracidade nem independência."}
