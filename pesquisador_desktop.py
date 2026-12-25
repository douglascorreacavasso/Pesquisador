import os,sys,pathlib,sqlite3,threading,json
R=pathlib.Path(__file__).resolve().parent
SRC=R/'PROGRAMA_V1';N=pathlib.Path(os.environ.get('PESQUISADOR_NUCLEO_DIR',str(R.parent/'_COMUM'/'_NUCLEO_ROBOS')))
os.environ.update(PESQUISADOR_NUCLEO_DIR=str(N),PQ_DADOS=str(R/'dados'),NUCLEO_GEP_DIR=str(R/'gep'),PQ_PORTA='0',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
for d in ('dados','gep','programa'):(R/d).mkdir(exist_ok=True)
if not (R/'dados'/'pesquisador.sqlite').exists() and os.environ.get('PQ_BASE_DB'):
 source=sqlite3.connect(pathlib.Path(os.environ['PQ_BASE_DB']).resolve().as_uri()+'?mode=ro',uri=True);dest=sqlite3.connect(R/'dados'/'pesquisador.sqlite');source.backup(dest);source.close();dest.close()
sys.path.insert(0,str(SRC));import main as m
app=m.Pesquisador('pesquisador','Pesquisador',str(R/'programa'),0,m.VERSAO);app.web=str(SRC/'web')
if '--health' in sys.argv:
 d=app.a_painel({});print(json.dumps({k:d[k] for k in ('pesquisas','achados','versao','aprendidas')},ensure_ascii=False));print(app.a_design_plan({'comando':'land-book.com e lapa.ninja, 500 imagens, efeito de vidro'}));sys.exit(0)
app.porta=0;srv=app.criar_servidor();port=srv.server_address[1];threading.Thread(target=srv.serve_forever,daemon=True).start()
initial=R/'COMANDO-INICIAL.txt';
if initial.is_file() and (not (app.colecao_design.base/'STATUS.json').is_file() or 'commons.wikimedia.org' not in (app.colecao_design.base/'STATUS.json').read_text(encoding='utf8')):app.colecao_design.start(initial.read_text(encoding='utf8'))
else:
 status=app.colecao_design.base/'STATUS.json'
 if status.is_file():app.colecao_design.state=json.loads(status.read_text(encoding='utf8'));app.colecao_design.state['estado']='interrompido' if app.colecao_design.state.get('estado')=='processando' else app.colecao_design.state.get('estado')
 if status.is_file() and ('--continuar' in sys.argv or os.environ.get('PQ_RETOMAR')=='1'):app.colecao_design.resume()
try:
 from pq.referencias_design import export_reviewed
 base=app.colecao_design.base
 catalogo=base/'CATALOGO-IMAGENS.json'
 if catalogo.is_file():app.colecao_design.state['triagem']=export_reviewed(base,json.loads(catalogo.read_text(encoding='utf8')))
except (OSError,ValueError):pass
import webview
class Janela:
 def minimizar(self): w.minimize();return True
 def alternar(self):
  from System.Windows.Forms import FormWindowState
  if w.native.WindowState==FormWindowState.Maximized:w.restore()
  else:w.maximize()
  return True
 def fechar(self): w.destroy();return True
 def arrastar(self):
  import ctypes
  from System import Action
  n=w.native
  def drag():
   hwnd=int(n.Handle.ToInt64())
   ctypes.windll.user32.ReleaseCapture()
   ctypes.windll.user32.SendMessageW(hwnd,0xA1,2,0)
  n.BeginInvoke(Action(drag));return True
 def redimensionar(self,x,y):
  w.resize(max(1024,int(x)),max(720,int(y)));return True
def moldura(sender=None,args=None):
 from System.Drawing import Region
 from System.Drawing.Drawing2D import GraphicsPath
 from System.Windows.Forms import FormWindowState
 n=w.native
 old=n.Region
 if n.WindowState==FormWindowState.Maximized:n.Region=None
 else:
  a,b=int(n.Width),int(n.Height)
  if a<24 or b<24:return
  r=14;g=GraphicsPath()
  g.AddArc(0,0,2*r,2*r,180,90)
  g.AddLine(r,0,a-r,0);g.AddArc(a-2*r,0,2*r,2*r,270,90)
  g.AddLine(a, r,a,b);g.AddLine(a,b,0,b);g.AddLine(0,b,0,r);g.CloseFigure()
  n.Region=Region(g);g.Dispose()
 if old is not None:old.Dispose()
def decoracao():
 from System import Action
 n=w.native
 def configure():
  n.Resize+=moldura
  moldura()
 n.BeginInvoke(Action(configure))
w=webview.create_window('Pesquisador',f'http://127.0.0.1:{port}/?design=1',width=1280,height=850,min_size=(1024,720),frameless=True,easy_drag=False,background_color='#1b2530',js_api=Janela(),resizable=True)
w.events.loaded+=decoracao
def prova_janela():
 import time
 from PIL import ImageGrab
 from System.Windows.Forms import FormWindowState
 from System import Action
 w.events.loaded.wait(20)
 time.sleep(2)
 report=[]
 def snap(label):
  n=w.native
  dom=w.evaluate_js("""JSON.stringify({title:document.title,header:document.querySelectorAll('header.topo').length,controls:document.querySelectorAll('.window-controls button').length,bridge:!!window.pywebview?.api?.minimizar,visible:!document.querySelector('.window-controls').hidden,viewport:[innerWidth,innerHeight],right:Math.round(innerWidth-document.querySelector('.window-controls').getBoundingClientRect().right),status:document.querySelector('#design-status').textContent,activeTab:document.querySelector('.abas button.ativa')?.dataset.aba})""")
  reg=n.Region
  record={'label':label,'dom':json.loads(dom),'native':{'border':str(n.FormBorderStyle),'width':int(n.Width),'height':int(n.Height),'min':[int(n.MinimumSize.Width),int(n.MinimumSize.Height)],'regionTopCorners':bool(reg and not reg.IsVisible(0,0) and not reg.IsVisible(n.Width-1,0)),'regionBottomSquare':bool(reg and reg.IsVisible(1,n.Height-1) and reg.IsVisible(n.Width-2,n.Height-1))}}
  report.append(record)
  try:
   b=n.Bounds;ImageGrab.grab(bbox=(b.Left,b.Top,b.Right,b.Bottom),all_screens=True).save(R/('native-'+label+'.png'))
  except Exception as e:record['screenshot_error']=str(e)
 try:
  w.resize(1280,850);time.sleep(1);snap('1280x850')
  w.resize(1024,720);time.sleep(1);snap('1024x720')
  w.evaluate_js("document.querySelector('#win-max').click()");time.sleep(1);report.append({'maximize':w.native.WindowState==FormWindowState.Maximized})
  w.evaluate_js("document.querySelector('#win-max').click()");time.sleep(1);report.append({'restore':w.native.WindowState==FormWindowState.Normal})
  w.evaluate_js("document.querySelector('#win-min').click()");time.sleep(1);report.append({'minimize':w.native.WindowState==FormWindowState.Minimized});w.restore()
  w.resize(1280,850);time.sleep(1)
 except Exception as e:report.append({'error':str(e)})
 finally:(R/'native-qa-janelapq.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
try:webview.start(prova_janela if os.environ.get('PQ_JANELA_QA')=='1' else None,private_mode=True,gui='edgechromium')
finally:srv.shutdown();srv.server_close();app.gep.fila.put((None,None))
