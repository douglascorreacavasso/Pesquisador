# ARTESAO/Pesquisador candidate metadata filter. No binary download.
import re,json,html,urllib.parse
from html.parser import HTMLParser
from urllib.parse import urlsplit,urljoin
PACKAGE=re.compile(r'[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+){1,}')
ABI_RE=re.compile(r'\b(?:arm64-v8a|armeabi-v7a|armeabi|x86_64|x86|riscv64)\b',re.I)
HEX=re.compile(r'(?<![0-9a-fA-F])(?:[0-9A-Fa-f]{2}:){31}[0-9A-Fa-f]{2}(?![0-9a-fA-F])|(?<![0-9a-fA-F])(?:[0-9a-fA-F]{64}|[0-9a-fA-F]{40}|[0-9a-fA-F]{32})(?![0-9a-fA-F])')
VERSION=re.compile(r'\d+(?:\.\d+){1,5}(?:[-+][A-Za-z0-9.-]+)?')
ANDROID={'4.0.3':15,'4.0':14,'4.1':16,'4.2':17,'4.3':18,'4.4':19,'5':21,'5.0':21,'5.1':22,'6':23,'6.0':23,'7':24,'7.0':24,'7.1':25,'8':26,'8.0':26,'8.1':27,'9':28,'9.0':28,'10':29,'10.0':29,'11':30,'11.0':30,'12':31,'12.0':31,'12L':32,'13':33,'13.0':33,'14':34,'14.0':34,'15':35,'15.0':35,'16':36,'16.0':36}
def safe_http(url):
    try:
        p=urlsplit(url)
        return p.scheme=='https' and p.hostname and not p.username and not p.password and not re.search(r'\.(?:apk|apkm|apks|xapk|obb|zip)(?:$|[?#])',url,re.I)
    except:return False
def seed_ok(source,url):
    if not safe_http(url):return False
    p=urlsplit(url);h=p.hostname.lower()
    if source=='play':return h=='play.google.com' and p.path=='/store/apps/details'
    if source=='fdroid':return h=='f-droid.org' and p.path.startswith('/api/v1/packages/')
    if source=='appbrain':return h=='www.appbrain.com' and p.path.startswith('/app/')
    if source=='apkpure_metadata':return h=='apkpure.net' and not re.search(r'/download(?:/|$)',p.path,re.I)
    if source=='apkmirror_search':return h=='www.apkmirror.com' and p.path=='/'
    if source=='apkmirror_metadata':return h=='www.apkmirror.com' and p.path.startswith('/apk/') and 'android-apk-download/' in p.path
    if source in ('uptodown_metadata','uptodown_search'):return (h.endswith('.uptodown.com') or h=='uptodown.com') and not re.search(r'/download(?:/|$)',p.path,re.I)
    return False
class PublicHTML(HTMLParser):
    SKIP={'script','style','noscript','svg','template'}
    BLOCK={'div','td','th','tr','li','p','br','section','h1','h2','h3','h4','h5','dt','dd','span'}
    def __init__(self,base):
        super().__init__(convert_charrefs=True);self.base=base;self.skip=0;self.parts=[];self.links=[];self.anchor=None;self.meta={}
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in self.SKIP:self.skip+=1;return
        if self.skip:return
        if tag in self.BLOCK:self.parts.append('\n')
        if tag=='meta':
            k=a.get('property') or a.get('name') or a.get('itemprop')
            if k:self.meta[k]=a.get('content','')
        if tag=='a' and a.get('href'):self.anchor={'url':urljoin(self.base,a['href']),'label':(a.get('aria-label','')+' '+a.get('title','')).strip(),'text':''}
    def handle_endtag(self,tag):
        if tag in self.SKIP:self.skip=max(0,self.skip-1);return
        if self.skip:return
        if tag in self.BLOCK:self.parts.append('\n')
        if tag=='a' and self.anchor:self.links.append(self.anchor);self.anchor=None
    def handle_data(self,d):
        if self.skip:return
        self.parts.append(d)
        if self.anchor:self.anchor['text']+=d
    @property
    def text(self):return ''.join(self.parts)
def norm_fp(s):
    h=s.replace(':','').lower()
    return h if len(h) in (32,40,64) and re.fullmatch('[0-9a-f]+',h) else None
def normalize_lines(txt):
    return [re.sub(r'^\s*(?:Image\s*\|\s*|[#*]+\s*)','',s.strip()).strip(' |') for s in txt.splitlines() if s.strip()]
def digest_type(x):
    return {32:'md5',40:'sha1',64:'sha256'}[len(x)]
def parse_metadata(txt,pkg,url,index_title='',source=''):
    lines=normalize_lines(txt);visible='\n'.join(lines)
    labels=[];vals={'version':None,'version_code':None,'min_api':None,'min_android':None,'abi':[],'format':None,'splits':None,'certificates':[],'file_hashes':[]}
    explicit=False;exact_pkg=False;other_pkg=False;ctx='';candidate_android=None;declared_abi=None;fallback_abi=None
    for i,line in enumerate(lines):
        nxt=lines[i+1] if i+1<len(lines) else ''
        if re.match(r'^Package(?: Name)?\s*(?:[:|]|$)',line,re.I):
            val=re.sub(r'^Package(?: Name)?\s*[:|]?\s*','',line,flags=re.I) or nxt
            mt=PACKAGE.search(val)
            if mt:
                labels.append(mt.group());exact_pkg|=mt.group()==pkg;other_pkg|=mt.group()!=pkg
        if 'APK certificate fingerprints' in line:ctx='certificate'
        if 'APK file hashes' in line or re.match(r'^file hash',line,re.I):ctx='file'
        if re.match(r'^(?:File (?:Format|type)|Size|Download info)\b',line,re.I):ctx=''
        direct_cert=bool(re.match(r'^(?:Certificate signature|Signature)\s*(?:[:|]|$)',line,re.I))
        if re.match(r'^(?:MD5|SHA-?1|SHA-?256|Certificate signature|Signature)\s*(?:[:|]|$)',line,re.I):
            m=HEX.search(line) or HEX.search(nxt if re.match(r'^(?:Certificate signature|Signature)\s*$',line,re.I) else '')
            if m:
                h=norm_fp(m.group())
                if h:
                    key='certificates' if direct_cert or ctx=='certificate' else 'file_hashes' if ctx=='file' or ('uptodown' in source and re.match(r'^SHA-?256',line,re.I)) else None
                    if key and {'type':digest_type(h),'value':h} not in vals[key]:vals[key].append({'type':digest_type(h),'value':h})
        if not vals['version'] and re.match(r'^(?:App )?Version(?:\s*[:|]|\s*$)|^(?:Latest version|What.s new in the latest)',line,re.I):
            mt=VERSION.search(line) or VERSION.search(nxt)
            if mt:
                vals['version']=mt.group();code=re.search(r'\((\d+)\)',line)
                if code:vals['version_code']=int(code.group(1))
        if not vals['min_api'] and re.match(r'^(?:Min(?:imum)?(?: Android)?|Android OS|Requires Android|Android version|Android requirement)\s*(?:[:|]|$)',line,re.I):
            s=line+' '+nxt
            m=re.search(r'\bAPI\s*(\d+)',s,re.I)
            if m: vals['min_api']=int(m.group(1))
            a=re.search(r'Android\s*(\d+(?:\.\d+)*L?)',s,re.I)
            if a:
                vals['min_android']=a.group(1)
                if not vals['min_api']:vals['min_api']=ANDROID.get(a.group(1))
        if re.match(r'^Architecture\s*(?:[:|]|$)',line,re.I) and declared_abi is None:
            hit=ABI_RE.findall(line) or ABI_RE.findall(nxt)
            if hit:declared_abi=hit
        if fallback_abi is None and re.fullmatch(r'(?:arm64-v8a|armeabi-v7a|armeabi|x86_64|x86|riscv64)(?:\s*[,/+]\s*(?:arm64-v8a|armeabi-v7a|armeabi|x86_64|x86|riscv64))*',line,re.I):
            fallback_abi=ABI_RE.findall(line)
        if not vals['format'] and re.match(r'^File (?:Format|type)\s*(?:[:|]|$)',line,re.I):
            m=re.search(r'\b(XAPK|APKM|APKS|APK)\b',line+' '+nxt,re.I)
            if m:vals['format']=m.group(1).upper()
        split=re.search(r'\bBase APK and (\d+) split',line,re.I)
        if split and vals['splits'] is None:vals['format']='SPLIT_BUNDLE';vals['splits']=int(split.group(1))
        # filename metadata on a mirror is not a signed manifest.
        if pkg+'_' in line and re.search(r'\.(?:apk|apkm)\b',line,re.I):
            m=re.search(re.escape(pkg)+r'_(\d+(?:\.\d+)+)-(\d+)_',line)
            if m and not vals['version']:vals['version']=m.group(1);vals['version_code']=int(m.group(2))
            m=re.search(r'minAPI(\d+)',line,re.I)
            if m and not vals['min_api']:vals['min_api']=int(m.group(1))
            if fallback_abi is None:fallback_abi=ABI_RE.findall(line) or None
            if not vals['format']:vals['format']='APKM' if re.search(r'\.apkm\b',line,re.I) else 'APK'
    if not vals['version'] and index_title:
        m=re.search(r'(?<!\d)\d+(?:\.\d+){1,5}(?!\d)',index_title)
        if m:vals['version']=m.group()
    # Never infer a manifest from URL only. Explicit labelled package beats matching occurrences in recommendations.
    url_exact=any(x==pkg for x in re.split(r'[/=?&#]',url))
    if exact_pkg and not other_pkg:identity='exact_label'
    elif exact_pkg and other_pkg:identity='ambiguous_multiple_package_labels'
    elif other_pkg:identity='mismatch'
    elif url_exact:identity='exact_url_only'
    elif re.search(r'(?<![\w.])'+re.escape(pkg)+r'(?![\w.])',visible):identity='package_mentioned_only'
    else:identity='unverified_title_only'
    vals['abi']=sorted(set(a.lower() for a in (declared_abi or fallback_abi or [])))
    vals['abi_basis']='first_labelled_architecture' if declared_abi else ('first_variant_line_or_filename' if fallback_abi else 'unknown')
    return {'identity':identity,'package_labels':sorted(set(labels)),'claims':vals,'metadata_only':True,'downloaded':False,'installed':False,'download_allowed':False}
def compatibility(meta,api=35,abi='x86_64'):
    v=meta['claims'];a=v.get('abi') or [];mini=v.get('min_api')
    if mini and mini>api:return 'incompatible_min_api'
    if not a:return 'unknown_abi'
    if abi in a:return 'metadata_abi_match_minimum_'+('known' if mini else 'unknown')
    if 'x86' in a:return 'x86_32_bit_support_not_verified'
    return 'no_x86_64_metadata_translation_not_verified'
def extract_developer_links(parsed):
    result=[]
    for anchor in parsed.links:
        text=' '.join((anchor.get('text','')+' '+anchor.get('label','')).split()).lower()
        if not re.search(r'\b(?:website|site)\b',text) or re.search(r'privacy|policy|support email|terms',text):continue
        u=anchor.get('url','')
        try:
            p=urlsplit(u)
            if p.hostname in ('www.google.com','google.com') and p.path=='/url':
                u=urllib.parse.parse_qs(p.query).get('q',[''])[0];p=urlsplit(u)
            if not safe_http(u) or p.hostname.endswith(('google.com','googleusercontent.com','facebook.com','youtube.com','googleapis.com')):continue
            if u not in result:result.append(u)
        except:continue
    return result[:3]
def dal_for(data,pkg):
    result=[]
    if isinstance(data,list):
        for row in data:
            if not isinstance(row,dict):continue
            t=row.get('target',{})
            if t.get('namespace')!='android_app' or t.get('package_name')!=pkg:continue
            for f in t.get('sha256_cert_fingerprints',[]):
                n=norm_fp(f)
                if n and len(n)==64 and n not in result:result.append(n)
    return result
def compare_signature(meta,official):
    have={r['value'] for r in meta['claims'].get('certificates',[]) if r['type']=='sha256'}
    if not have:return 'no_claimed_sha256_certificate'
    if not official:return 'no_independent_official_fingerprint'
    return 'claimed_cert_matches_official_DAL' if have.intersection(official) else 'claimed_cert_mismatch_official_DAL'

