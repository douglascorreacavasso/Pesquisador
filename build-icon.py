"""Render the actual Pesquisador SVG into a multi-resolution transparent Windows icon."""
from pathlib import Path
from hashlib import sha256
import io,json,os
from PIL import Image
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
svg=root/'PROGRAMA_V1'/'web'/'icone.svg'
data=svg.read_bytes()
sizes=[16,20,24,32,40,48,64,96,128,256]
with sync_playwright() as p:
 opts={'headless':True,'args':['--disable-gpu','--no-first-run']}
 if os.environ.get('PQ_EDGE_EXE'):opts['executable_path']=os.environ['PQ_EDGE_EXE']
 else:opts['channel']='msedge'
 browser=p.chromium.launch(**opts)
 page=browser.new_page(viewport={'width':256,'height':256},device_scale_factor=1)
 page.set_content('<style>html,body{margin:0;padding:0;background:transparent}svg{display:block;width:256px;height:256px}</style>'+data.decode('utf8'))
 png=page.locator('svg').screenshot(omit_background=True)
 browser.close()
img=Image.open(io.BytesIO(png)).convert('RGBA')
assert img.size==(256,256) and img.getpixel((0,0))[3]==0
img.save(root/'Pesquisador.ico',format='ICO',sizes=[(n,n) for n in sizes])
img.save(root/'Pesquisador-icon-preview.png')
with Image.open(root/'Pesquisador.ico') as ico:
 actual=sorted(ico.ico.sizes())
 assert actual==[(n,n) for n in sizes]
(root/'icon-build-proof.json').write_text(json.dumps({'svg_sha256':sha256(data).hexdigest(),'ico_sha256':sha256((root/'Pesquisador.ico').read_bytes()).hexdigest(),'sizes':actual,'source':'PROGRAMA_V1/web/icone.svg'},indent=2),encoding='utf8')
