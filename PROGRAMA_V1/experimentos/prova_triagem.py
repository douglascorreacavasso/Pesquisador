"""Fixture própria de pesquisa, sem internet, URLs reservadas e rótulos definidos no corpus."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import random
from statistics import mean
from tempfile import TemporaryDirectory

from pq.banco import Banco, agora
from pq.qualidade import relevancia
from pq.triagem import Triagem, ordenar, sinais, termos

TREINO = [
 ("papel gramatura dobra","Amostras da mesma folha foram dobradas em dois sentidos. A massa por metro quadrado foi anotada separadamente da espessura.","Espessura, fibra e massa superficial ajudam a comparar o teste."),
 ("vidro refração prisma","O experimento anotou ângulos de incidência em uma régua angular; o desvio observado dependeu da orientação do prisma.","Use o mesmo ponto de incidência, repetindo a leitura angular."),
 ("plantas irrigação gotejamento","Bandejas receberam a mesma duração de irrigação. Mediu-se o volume coletado de cada gotejador e anotou-se a diferença entre o início e o fim da linha.","O recipiente graduado permite comparar vazões sem estimar pela aparência."),
 ("bicicleta pressão pneus","A medida do manômetro foi registrada antes de cada percurso e repetida depois. O fabricante do pneu informa um intervalo adequado ao conjunto.","Compare a pressão a frio e cite o intervalo impresso na lateral."),
 ("lente telescópio distância focal","A lente projetou a imagem de uma janela distante sobre cartão; mediu-se o espaço entre lente e tela no foco.","A escala só é aproximada quando o objeto não está muito distante."),
 ("ruído acústico painel absorção","O painel foi ensaiado na mesma sala, comparando a duração do som após desligar a fonte. As posições de medição foram mantidas.","Use repetição em diferentes posições e não confunda volume com reverberação."),
 ("ponte madeira treliça maquete","Uma maquete recebeu cargas pequenas em posições marcadas. Fotografias laterais anotaram a deformação observada em cada incremento.","Para comparar modelos de papelaria, mantenha vão, suporte e carga constantes."),
 ("alumínio corrosão revestimento","Peças separadas foram identificadas antes da exposição. Registrou-se visualmente a mudança de superfície sem confundir a marca original do acabamento.","Use amostras controles e mesma exposição para cada revestimento.")
]
RESERVA = [
 ("cerâmica umidade secagem","O corpo de prova foi pesado em intervalos fixos. A mudança de massa foi anotada até estabilizar, registrando temperatura da sala e tempo de observação.","Comparar objetos começa pelo registro separado da massa recém-moldada."),
 ("madeira curva vapor molde","O raio do molde foi medido no mesmo ponto antes e depois de retirar a peça. A curva recuperada foi desenhada sobre papel quadriculado.","A leitura após retirar a peça ajuda a separar recuperação de erro do molde."),
 ("peças encaixe impressora tolerância","Foram produzidas duas séries de furos e pinos com folgas nominais. Um paquímetro mediu a abertura e cada par recebeu marcação encaixa ou não encaixa.","A dimensão prevista não substitui medir a folga de cada peça."),
 ("cartão abertura colagem pop-up","O modelo foi aberto a ângulos marcados e filmado de lado para localizar o primeiro contato de abas. As áreas de cola e vinco foram anotadas por peça.","Antes de colar, inspecione a passagem das abas durante a abertura."),
 ("horta substrato retenção água","Copos receberam igual volume de água. A massa depois da drenagem foi anotada e comparada a recipientes sem agregado.","O período entre drenar e pesar precisa ser igual entre recipientes."),
 ("espelho curvatura imagem foco","A posição da tela foi deslocada até obter a projeção mais nítida; anotou-se a distância e repetiu-se após girar o espelho.","Manter o mesmo objeto e alinhamento evita confundir mudança de foco.")
]
def _docs(alvo,evidencia,apoio,ix,sem_repeticao=False):
    # Metadados podem concordar ou não com utilidade. Dois falsos positivos
    # têm leitura completa, e há referência útil mesmo sem leitura direta.
    temas=alvo.split(); palavra=temas[0]; outros=" ".join(temas[-2:])
    modos=[
      (2,"Relatório de bancada: "+outros,"Procedimento. "+evidencia+" Resultado observado. "+apoio,"completa","titulo"),
      (2,"Registro de medidas em "+palavra,alvo+". "+evidencia+" "+apoio,"completa","titulo"),
      (1,"Nota complementar: "+palavra,apoio+" Consulte a ficha para saber como comparar "+alvo+".","truncada","mencao"),
      (1,"Índice de métodos sobre "+outros,apoio+" Referência de método para "+palavra+".","sem_leitura","mencao"),
      (0,alvo+" ofertas e modelos",(alvo+" lista, coleção, favoritos. ")*3+" Nenhum procedimento ou resultado está descrito.","completa","titulo"),
      (0,"Novidades "+outros,alvo+" foi citado na agenda do clube; o texto fala só da hora de abertura da exposição.","completa","mencao"),
      (0,"Categorias de "+alvo,(alvo+" selecione opções, filtros, catálogo. ")*4,"sem_leitura","mencao"),
      (0,"Arquivo de prateleiras","A lista organiza caixas por número e corredor, sem medições ou outros resultados.","truncada","mencao"),
    ]
    if sem_repeticao:
        # Estresse fora do treino: distrações mais naturais (sem repetição
        # caricatural) e dois itens lexicalmente bons, mas sem método.
        modos[4]=(0,"Catálogo de "+outros,"Uma loja organizou modelos e embalagens de "+palavra+". Sem medição publicada.","completa","titulo")
        modos[5]=(0,"Agenda: "+alvo,"A reunião mostrou uma demonstração geral. O boletim contém apenas horários e não identifica fontes.","completa","titulo")
        modos[6]=(0,"Resumo da oficina: "+outros,"A matéria cita o ateliê que enviou "+palavra+". Não anota comparações nem medidas.","sem_leitura","mencao")
    r=[]
    q=set(termos(alvo))
    for j,(grade,title,text,ev,foco) in enumerate(modos):
        url=f"https://corpus.invalid/c{ix}/doc{j}"
        leituras=[] if ev=="sem_leitura" else [{"url":url,"url_final":url,"sha256":hashlib.sha256(text.encode()).hexdigest(),
                     "decisao":"lido" if ev=="completa" else "lido_truncado","truncado":ev!="completa"}]
        rel,_=relevancia(title+" "+text,q)
        r.append((grade,{"tipo":"texto","titulo":title,"trecho":text,"url":url,"url_norm":url,"relevancia":rel,
                         "extra":{"leituras":leituras,"foco":foco}}))
    random.Random(87+ix).shuffle(r)
    return r

def _metricas(ordem,labels):
    gains=lambda ls:sum((2**g-1)/math.log2(j+2) for j,g in enumerate(ls[:3]))
    v=[labels[i] for i in ordem]
    return {"ndcg_at_3":gains(v)/gains(sorted(labels,reverse=True)),
            "recall_fonte_forte_at_3":sum(x==2 for x in v[:3])/2,
            "primeira_forte":next((1/(i+1) for i,k in enumerate(v) if k==2),0.)}

def principal(out):
    assert not ({q[0] for q in TREINO} & {q[0] for q in RESERVA})
    with TemporaryDirectory() as d:
        b=Banco(Path(d)/"prova.sqlite");tr=Triagem(b);casos=[];stress=[]
        for idx,(alvo,ev,ap) in enumerate(TREINO+RESERVA+RESERVA):
            pid=b.inserir("pesquisas",{"alvo":alvo,"quando":agora()})
            fora=idx>=len(TREINO)+len(RESERVA)
            cases=_docs(alvo,ev,ap,idx,sem_repeticao=fora);keys=[];labels=[];docs=[]
            for lab,doc in cases:
                did=b.inserir("achados",dict(doc,pesquisa_id=pid));keys.append(did);labels.append(lab);docs.append(doc)
            if idx<len(TREINO):
                for did,lab in zip(keys,labels):tr.feedback(pid,did,lab,True)
                continue
            cand=tr.listar(pid); assert cand["estado"]=="experimental"
            base=ordenar(alvo,docs);fs=sinais(alvo,docs)
            # Léxico com cobertura forte e pesos fixos, não ajustados na reserva.
            heur=sorted(range(len(docs)),key=lambda i:(-(fs[i][0]+.3*fs[i][3]+.12*fs[i][4]+.15*fs[i][2]) if fs[i][1] else 0,i))
            ordens={"ordem_nativa_salva":list(range(len(docs))),
                    "relevancia_nativa":sorted(range(len(docs)),key=lambda i:-docs[i]["relevancia"]),
                    "bm25":base,"bm25_cobertura_fixa":heur,
                    "feedback_aprendido":[keys.index(d["id"]) for d in cand["lista"]]}
            (stress if fora else casos).append({"alvo":alvo,"contagens_modelo":{"topicos":cand["modelo"]["topicos"],"pares":cand["modelo"]["pares"]},
                         "pesos":cand["modelo"]["pesos"],"metodos":{m:_metricas(o,labels) for m,o in ordens.items()}})
        f=b.um("SELECT COUNT(*) n FROM triagem_feedback")["n"]
        assert f==len(TREINO)*8 and len(casos)==len(RESERVA)
        assert b.um("SELECT COUNT(*) n FROM triagem_feedback WHERE pesquisa_id>?",(len(TREINO),))["n"]==0
        b.con.close()
    def resumir(amostras):
        return {m:{k:mean(z["metodos"][m][k] for z in amostras) for k in amostras[0]["metodos"][m]} for m in amostras[0]["metodos"]}
    medias=resumir(casos)
    r={"natureza":"fixture sintética escrita para o teste; não há acesso externo ou juízes independentes",
       "n_topicos_treino":len(TREINO),"n_topicos_reserva":len(RESERVA),"n_rotulos_treino":f,"n_documentos_reserva":len(RESERVA)*8,
       "metricas":medias,"casos":casos,"estresse_sem_repeticao_no_mesmo_topico":{"metricas":resumir(stress),"casos":stress},
       "limite":"Compara triagem do mesmo conjunto de achados, não recall da busca na internet nem veracidade."}
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"principal":medias,"estresse":resumir(stress)},ensure_ascii=False,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("saida",type=Path);principal(p.parse_args().saida)
