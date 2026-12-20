"""Small, on-demand gateway for published SMIDA corporate disclosures."""
import os, re, json, time, threading, unicodedata
from collections import OrderedDict, deque
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs, urlencode, urljoin
from urllib.request import Request, build_opener, HTTPRedirectHandler
from xml.etree import ElementTree as ET

HOSTS = {'smida.gov.ua','www.smida.gov.ua'}
ORIGIN = 'https://tarabukinus-stack.github.io'
INDEX = 'https://smida.gov.ua/db/api/v1/feed-index.xml'
REPORT = re.compile(r'^https://(?:www\.)?smida\.gov\.ua/files/feed/\d{4}/\d{2}/\d{2}/[a-fA-F0-9-]+/report\.xml$')
CODE = re.compile(r'^\d{8}$')
ROLE = re.compile(r'керівник|директор|голова|член|правлін|наглядов|бухгалтер|президент|секретар', re.I)
BUSINESS = re.compile(r'^(?:ТОВ|ПП|АТ|ДП|ФОП|КП|ПРАТ|ВАТ|ГО|ТДВ)\s', re.I)
HOUSE = re.compile(r'\bapt\.?\s*\d|квартир|(?:^|[\s,])кв\.?\s*\d',re.I)
SPACE = re.compile(r'\s+')
MAX_CACHE, TTL, MAX_PER_HOUR = 80, 3600, 30
cache, events, lock, slots = OrderedDict(), deque(), threading.Lock(), threading.BoundedSemaphore(2)
pool = ThreadPoolExecutor(max_workers=4)

def clean(v):
    return SPACE.sub(' ', unicodedata.normalize('NFKC', str(v or ''))).strip()

def key(v):
    return clean(v).casefold().replace('’',"'").replace('ʼ',"'")

def date_now():
    return datetime.now(timezone.utc).date().isoformat()

def name_ok(name):
    name = clean(name)
    return (2 <= len(name.split()) <= 5 and len(name) <= 100
            and not BUSINESS.search(name)
            and not re.search(r'вакант|відсутн|не передбач|не признач|не застосов|не заповнен|немає|не має|нема[єє]|не обрано|не визначено|неможливо|невідомо|not applicable',name,re.I)
            and all(c.isalpha() or c in " -.'’ʼ" for c in name))

def phone(v):
    v=clean(v)
    if not re.fullmatch(r'[+\d ().-]+',v): return ''
    d=re.sub(r'\D','',v)
    if d.startswith('00'): d=d[2:]
    if len(d)==10 and d.startswith('0'): d='38'+d
    return '+'+d if 9<=len(d)<=15 and len(set(d))>1 else ''

def contacts(address, phones):
    out=[]
    address=clean(address)
    if 10<=len(address)<=300 and re.search(r'\d',address) and not HOUSE.search(address):
        out.append({'kind':'address','value':address})
    for v in re.split(r'[;,\n]',str(phones or '')):
        v=phone(v)
        if v and not any(x['value']==v for x in out):out.append({'kind':'phone','value':v})
    return out[:6]

def allowed(url):
    p=urlsplit(url)
    if p.scheme!='https' or p.hostname not in HOSTS or p.username or p.password or p.port not in (None,443):return False
    return bool(REPORT.fullmatch(url) or re.fullmatch(r'/(?:index\.php/)?db/prof/\d{8}',p.path)
                or p.path in ('/db/api/v1/feed-index.xml','/index.php/db/api/v1/feed-index.xml'))

class Redirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,hdrs,newurl):
        if not allowed(newurl):
            raise ValueError('Unexpected upstream redirect')
        return super().redirect_request(req,fp,code,msg,hdrs,newurl)

opener=build_opener(Redirect())
def read_url(url,maximum):
    if not allowed(url):raise ValueError('Not an allowed SMIDA URL')
    req=Request(url,headers={'User-Agent':'007-Graph/0.3 (public corporate data)','Accept':'application/xml,text/xml,text/html;q=0.8,*/*;q=0.1'})
    with opener.open(req,timeout=7) as response:
        if not allowed(response.geturl()):raise ValueError('Unexpected source')
        data=response.read(maximum+1)
        if len(data)>maximum:raise ValueError('Upstream response too large')
        return data, response.headers.get_content_charset() or 'utf-8'

def xml(url,max_size=4_000_000):
    raw,_=read_url(url,max_size)
    if re.search(br'<!\s*(?:DOCTYPE|ENTITY)',raw,re.I):raise ValueError('XML declaration rejected')
    return ET.fromstring(raw)

def local(tag):
    return tag.rsplit('}',1)[-1]

def tags(root,tag):
    return [x for x in root.iter() if local(x.tag)==tag]

def open_index(code):
    root=xml(INDEX+'?'+urlencode({'edrpou':code,'limit':12}),500_000)
    if local(root.tag)!='index':raise ValueError('Unexpected index')
    out={}
    for item in tags(root,'item'):
        params={p.attrib.get('name'):clean(p.text) for p in tags(item,'param')}
        url=item.attrib.get('href','')
        date=item.attrib.get('timestamp','')[:10]
        ident=item.attrib.get('id','')
        if params.get('D_EDRPOU')!=code or not REPORT.fullmatch(url) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',date) or not ident.isdigit():continue
        out[ident]={'id':ident,'url':url,'date':date,'name':params.get('D_NAME','')[:300]}
    if tags(root,'item') and not out:raise ValueError('Issuer mismatch')
    if not tags(root,'item') and not any(p.get('name')=='edrpou' and clean(p.text)==code for p in tags(root,'param')):raise ValueError('Filter not confirmed')
    reports=sorted(out.values(),key=lambda x:(x['date'],int(x['id'])),reverse=True)
    try: count=max(len(reports),int(root.get('size','0')))
    except ValueError: count=len(reports)
    return reports,count

class Profile(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows=[];self.heads=[];self.row=None;self.cell=None;self.head=None;self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'):self.skip+=1
        if self.skip:return
        if tag=='tr':self.row=[];self.cell=None
        elif tag in ('td','th') and self.row is not None:self.cell=[]
        elif tag in ('h1','h2','h3'):self.head=[]
        elif tag=='br' and self.cell is not None:self.cell.append('\n')
    def handle_data(self,data):
        if self.skip:return
        if self.cell is not None:self.cell.append(data)
        if self.head is not None:self.head.append(data)
    def handle_endtag(self,tag):
        if tag in ('script','style'):
            self.skip=max(0,self.skip-1);return
        if self.skip:return
        if tag in ('td','th') and self.cell is not None and self.row is not None:
            self.row.append(clean(' '.join(self.cell)));self.cell=None
        elif tag=='tr' and self.row is not None:
            if len(self.row)>=2:self.rows.append(self.row)
            self.row=None;self.cell=None
        elif tag in ('h1','h2','h3') and self.head is not None:
            self.heads.append(clean(' '.join(self.head)));self.head=None

def parse_profile(html,code,url):
    p=Profile();p.feed(html)
    fields={}
    for row in p.rows:
        label=key(row[0]).rstrip(':')
        if label not in fields:fields[label]=row[1]
    if fields.get('єдрпоу')!=code:raise ValueError('Profile code not confirmed')
    name=''
    for h in p.heads:
        m=re.match(r'^'+code+r'\s*[-–—]\s*(.+)$',h)
        if m: name=m.group(1);break
    if not name:
        for h in p.heads:
            if len(h)>8 and re.match(r'^(акціонерне|товариство|приватне|державне|публічне|комунальне)',h,re.I):
                name=h;break
    if not name:name=fields.get('cкорочена назва') or fields.get('скорочена назва') or ''
    checked=date_now()
    roles=[]
    for field in ('керівник','головний бухгалтер','бухгалтер'):
        for v in re.split(r'[;\n]',fields.get(field,'')):
            parts=v.split(',',1);n=clean(parts[0]);pos=clean(parts[1]) if len(parts)>1 else field
            if name_ok(n) and ROLE.search(pos):
                roles.append({'name':n,'position':pos[:140],'date':checked,'url':url,'profile':True})
    return {'kind':'profile','url':url,'date':checked,'label':clean(name)[:300],'roles':roles[:8],
            'contact':contacts(fields.get('юридична адреса',''),fields.get('телефони',''))}

def open_profile(code):
    url='https://smida.gov.ua/db/prof/'+code
    raw,encoding=read_url(url,2_000_000)
    return parse_profile(raw.decode(encoding,errors='replace'),code,url)

def read_report(report,code):
    root=xml(report['url'])
    if local(root.tag)!='root' or root.get('D_EDRPOU')!=code:raise ValueError('Issuer mismatch')
    contact=[];roles=[]
    office=next((row for group in tags(root,'DTSUROSOB_O') for row in tags(group,'row')),None)
    if office is not None:contact=contacts(office.get('E_ADRES'),office.get('E_PHONE'))
    seen=set()
    def add_role(name,position,field):
        name=clean(name);position=clean(position)[:140];k=(key(name),key(position))
        if name_ok(name) and ROLE.search(position) and k not in seen:
            seen.add(k)
            roles.append({'name':name,'position':position,'date':report['date'],'url':report['url'],'field':field})
    # Official NSSMC financial-report signature fields (order 55, FinRep XSD).
    # Preserve the published spelling including initials. Never infer a full name
    # from initials, extract related personal contacts, or treat a historic signature as current.
    for row in tags(root,'row'):
        for field,position in (('BUHG','головний бухгалтер · підпис фінзвітності'),('KERIVNYK','керівник · підпис фінзвітності')):
            value=row.get(field)
            if not value:
                value=next((child.text for child in row if local(child.tag)==field),None)
            if value:add_role(value,position,field)
    for group in tags(root,'DTSPERSON_P'):
        for row in tags(group,'row'):
            add_role(row.get('P_I_B'),row.get('POSADA'),'DTSPERSON_P')
    return {'kind':'report','url':report['url'],'date':report['date'],'label':clean(root.get('D_NAME'))[:300],'roles':roles[:40],'contact':contact}

def gather(code):
    result={'code':code,'profileOk':False,'indexOk':False,'count':0,'reports':[],'records':[],'reportsRead':0}
    f1=pool.submit(open_profile,code);f2=pool.submit(open_index,code)
    try:
        p=f1.result(timeout=10);result['records'].append(p);result['profileOk']=True
    except Exception:pass
    try:
        reports,count=f2.result(timeout=10);result.update(indexOk=True,reports=reports,count=count)
    except Exception:reports=[]
    # Search accountant signatures even when the issuer profile already has director/contacts.
    # Keep the existing bounded two-report limit.
    def complete():
        fields=[r for rec in result['records'] for r in rec['roles']]
        return (any(re.search(r'бухгалтер',r['position'],re.I) for r in fields)
                and any(re.search(r'керівник|директор',r['position'],re.I) for r in fields)
                and any(rec['contact'] for rec in result['records']))
    if not complete():
        for r in reports[:2]:
            try:
                parsed=read_report(r,code);result['records'].append(parsed);result['reportsRead']+=1
                if complete():break
            except Exception:continue
    return result

# Read-only index of published legal entity roles. No personal contacts or personal IDs.
import sqlite3
REGISTRY_PATH=os.environ.get('REGISTRY_PATH','/app/registry.sqlite')
registry_slots=threading.BoundedSemaphore(2)
registry_events=deque()
registry_lock=threading.Lock()
REGISTRY_URL='https://data.gov.ua/dataset/a1799820-195b-4982-8141-6e84f58103e7'
def registry_query(code):
    with sqlite3.connect('file:'+REGISTRY_PATH+'?mode=ro&immutable=1',uri=True,timeout=3) as db:
        db.execute('PRAGMA query_only=ON')
        db.execute('PRAGMA cache_size=-3000')
        meta=dict(db.execute('SELECT key,value FROM meta'))
        root=int(code)
        row=db.execute('SELECT name FROM company WHERE code=?',(root,)).fetchone()
        result={'code':code,'found':bool(row),'sourceDate':meta.get('sourceDate',''),'count':int(meta.get('count','0')),'source':REGISTRY_URL}
        if not row:return result
        labels={1:'керівник',2:'засновник'}
        roles={}
        for name,kind in db.execute('SELECT name,kind FROM role WHERE code=? ORDER BY name,kind LIMIT 100',(root,)):
            roles.setdefault(name,[]).append(labels[kind])
        records=[]
        for name,kinds in roles.items():
            matches=[]
            if len(name.split())==3:
                count=db.execute('SELECT count(DISTINCT code) FROM role WHERE name=? AND code<>?',(name,root)).fetchone()[0]
                for other,company_name,joined in db.execute('SELECT r.code,c.name,group_concat(r.kind) FROM role r JOIN company c ON c.code=r.code WHERE r.name=? AND r.code<>? GROUP BY r.code ORDER BY r.code LIMIT 40',(name,root)):
                    matches.append({'code':f'{other:08d}','name':company_name,'roles':[labels[int(x)] for x in joined.split(',')]})
            else:count=0
            records.append({'name':name.upper(),'roles':kinds,'matches':matches,'matchCount':count})
        orgs=[]
        for owner,name,registered in db.execute('SELECT o.owner_code,o.name,c.name FROM org_founder o LEFT JOIN company c ON c.code=o.owner_code WHERE o.code=? LIMIT 100',(root,)):
            orgs.append({'code':f'{owner:08d}' if owner and registered else None,'name':registered or name})
        children=[{'code':f'{c:08d}','name':n} for c,n in db.execute('SELECT DISTINCT c.code,c.name FROM org_founder o JOIN company c ON c.code=o.code WHERE o.owner_code=? ORDER BY c.code LIMIT 40',(root,))]
        other=[n for n, in db.execute('SELECT name FROM other_founder WHERE code=? LIMIT 100',(root,))]
        result.update(name=row[0],roles=records,orgFounders=orgs,orgChildren=children,otherFounders=other)
        return result


# Public organization sources. No tokens, personal accounts or personal identifiers.
import io, zipfile, tempfile
GLEIF='https://api.gleif.org/api/v1/lei-records'
TREASURY_PAGE='https://www.treasury.gov.ua/unifie-register-search'
TREASURY_FILE='https://www.treasury.gov.ua/storage/app/sites/1/uploaded-files/er_changes_20261201.xlsx'
TREASURY_ZIP='https://data.gov.ua/dataset/8df43bdf-4417-42b4-bc50-bd296af4058e/resource/a74eda20-b993-4e12-a272-fa458d01038a/download/er_changes_20261201.zip'
TREASURY_DATE='2026-12-01'
LEI=re.compile(r'^[A-Z0-9]{20}$')
UA_AUTH={'RA000567','RA001027'}
def organization_exists(code):
    if not CODE.fullmatch(code) or not os.path.isfile(REGISTRY_PATH):return False
    with sqlite3.connect('file:'+REGISTRY_PATH+'?mode=ro&immutable=1',uri=True,timeout=2) as db:
        return db.execute('SELECT 1 FROM company WHERE code=?',(int(code),)).fetchone() is not None
def public_allowed(url):
    p=urlsplit(url)
    if p.scheme!='https' or p.port not in (None,443) or p.username or p.password:return False
    if p.hostname=='api.gleif.org':
        return bool(re.fullmatch(r'/api/v1/lei-records(?:/[A-Z0-9]{20}(?:/(?:direct-parent|ultimate-parent|direct-children))?)?',p.path))
    return url in (TREASURY_FILE,TREASURY_ZIP)
class PublicRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,hdrs,newurl):
        if not public_allowed(newurl):raise ValueError('Unexpected redirect')
        return super().redirect_request(req,fp,code,msg,hdrs,newurl)
public_opener=build_opener(PublicRedirect())
def public_bytes(url,limit,timeout=10):
    if not public_allowed(url):raise ValueError('Unexpected source')
    req=Request(url,headers={'User-Agent':'007-Graph/0.4 public corporate information','Accept':'*/*'})
    with public_opener.open(req,timeout=timeout) as response:
        data=response.read(limit+1)
        if len(data)>limit:raise ValueError('Source exceeds size limit')
        return data
def lei_json(url):
    return json.loads(public_bytes(url,1_500_000,8))
def safe_text(v,n=300):
    return clean(v)[:n] if isinstance(v,(str,int,float)) and not isinstance(v,bool) else ''
def lei_record(r):
    if not isinstance(r,dict) or r.get('type')!='lei-records':return None
    a=r.get('attributes') or {}; e=a.get('entity') or {}; reg=a.get('registration') or {}
    lei=a.get('lei','')
    if not LEI.fullmatch(lei) or r.get('id')!=lei:return None
    name=safe_text((e.get('legalName') or {}).get('name'),400)
    if not name:return None
    country=safe_text((e.get('legalAddress') or {}).get('country'),2)
    if not re.fullmatch('[A-Z]{2}',country):return None
    registered=safe_text(e.get('registeredAs'),50)
    edrpou=registered if country=='UA' and e.get('jurisdiction')=='UA' and (e.get('registeredAt') or {}).get('id') in UA_AUTH and CODE.fullmatch(registered) else ''
    addr=e.get('legalAddress') or {}; parts=[addr.get('postalCode'),addr.get('city'),*(addr.get('addressLines') or [])]
    address=', '.join(dict.fromkeys(safe_text(x) for x in parts if safe_text(x)))
    if len(address)>300 or HOUSE.search(address):address=''
    return {'lei':lei,'name':name,'country':country,'edrpou':edrpou,'registryId':registered,
            'address':address,'entityStatus':safe_text(e.get('status'),30),'leiStatus':safe_text(reg.get('status'),30),
            'date':safe_text(reg.get('lastUpdateDate'),10),'url':GLEIF+'/'+lei}
def gleif_query(code):
    out={'code':code,'status':'not_found','records':[],'relations':[],'checkedAt':date_now()}
    if not organization_exists(code):
        out['status']='not_in_company_index';return out
    d=lei_json(GLEIF+'?'+urlencode({'filter[entity.registeredAs]':code,'filter[entity.legalAddress.country]':'UA','page[size]':5}))
    if not isinstance(d.get('data'),list):raise ValueError('Unexpected LEI result')
    for raw in d['data'][:5]:
        rec=lei_record(raw)
        if not rec or rec['edrpou']!=code:continue
        out['records'].append(rec)
        # Do not assert current relationships from expired LEI registrations.
        if rec['leiStatus']!='ISSUED' or rec['entityStatus']!='ACTIVE':continue
        links=raw.get('relationships') or {}
        for field,rel,kind in [('direct-parent','direct-parent','parent'),('ultimate-parent','ultimate-parent','ultimate'),('direct-children','direct-children','child')]:
            l=(links.get(field) or {}).get('links') or {}
            p=GLEIF+'/'+rec['lei']+'/'+rel
            if l.get('lei-record' if kind!='child' else 'related')!=p:continue
            try:
                response=lei_json(p+('?page%5Bsize%5D=8' if kind=='child' else ''))
                values=response.get('data')
                if isinstance(values,dict):values=[values]
                if not isinstance(values,list):continue
                for v in values[:8]:
                    item=lei_record(v)
                    if item and item['lei']!=rec['lei'] and item['entityStatus']=='ACTIVE':
                        out['relations'].append({'kind':kind,'entity':item,'source':p,'date':out['checkedAt']})
            except Exception:out['partial']=True
        break
    if out['records']:out['status']='ok'
    return out
lei_cache,lei_events,lei_lock,lei_slots=OrderedDict(),deque(),threading.Lock(),threading.BoundedSemaphore(2)

# XLSX contents are processed once per service process, never downloaded for every query.
xlsx_ns='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
treasury_lock=threading.Lock()
treasury_state={'status':'idle','count':0,'retry':0,'columns':[],'addresses':0,'phones':0}
treasury_path=os.path.join(tempfile.gettempdir(),'007-treasury-20261201.sqlite')
def xlsx_col(ref):
    chars=re.match(r'[A-Z]+',ref or '')
    if not chars:return -1
    n=0
    for c in chars.group():n=n*26+ord(c)-64
    return n-1
def xlsx_text(elem):
    return ''.join(x.text or '' for x in elem.iter(xlsx_ns+'t'))
def xlsx_rows(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if 'xl/workbook.xml' not in z.namelist():raise ValueError('Not xlsx')
        if sum(i.file_size for i in z.infolist())>180_000_000:raise ValueError('Workbook too large')
        strings=[]
        if 'xl/sharedStrings.xml' in z.namelist():
            with z.open('xl/sharedStrings.xml') as stream:
                for _,elem in ET.iterparse(stream,events=('end',)):
                    if elem.tag==xlsx_ns+'si':
                        strings.append(xlsx_text(elem)[:500]);elem.clear()
                        if len(strings)>500_000:raise ValueError('String limit')
        for sheet in sorted(x for x in z.namelist() if re.fullmatch(r'xl/worksheets/sheet\d+\.xml',x)):
            with z.open(sheet) as stream:
                header=None
                for _,elem in ET.iterparse(stream,events=('end',)):
                    if elem.tag!=xlsx_ns+'row':continue
                    row={}
                    for cell in elem.findall(xlsx_ns+'c'):
                        idx=xlsx_col(cell.get('r'));v=cell.findtext(xlsx_ns+'v','');typ=cell.get('t')
                        if typ=='s':
                            try:v=strings[int(v)]
                            except (ValueError,IndexError):v=''
                        elif typ=='inlineStr':v=xlsx_text(cell)
                        if idx>=0:row[idx]=clean(v)
                    elem.clear()
                    if not header:
                        # Locate explicit headings rather than assuming fixed column positions.
                        cols={i:key(v) for i,v in row.items()}
                        def col(pred):return next((i for i,v in cols.items() if pred(v)),None)
                        c=col(lambda v:'єдрпоу' in v and ('рнокпп' in v or v in ('єдрпоу','код єдрпоу','код за єдрпоу')) and 'вищестоящ' not in v)
                        n=col(lambda v:'повне найменування' in v or v=='найменування')
                        if c is not None and n is not None:
                            with treasury_lock:treasury_state['columns']=list(cols.values())[:35]
                            header={'code':c,'name':n,'parent':col(lambda v:'єдрпоу' in v and 'вищестоящ' in v),
                                    'parentName':col(lambda v:('назва' in v or 'найменування' in v) and 'вищестоящ' in v),
                                    'address':col(lambda v:'адреса' in v or 'місцезнаходження' in v),
                                    'postal':col(lambda v:'поштовий індекс' in v),'area':col(lambda v:'міжміський' in v),
                                    'phone1':col(lambda v:bool(re.search(r'телефон(?:у)?\s*(?:№\s*)?1\b',v))),'phone2':col(lambda v:bool(re.search(r'телефон(?:у)?\s*(?:№\s*)?2\b',v))),
                                    'kind':col(lambda v:('розпорядник' in v and 'одержувач' in v) or v=='тип установи')}
                        continue
                    yield {k:row.get(i,'') for k,i in header.items()}
def organization_code(s):
    s=clean(s)
    return s.zfill(8) if re.fullmatch(r'\d{4,8}',s) and int(s)>0 else ''
def treasury_phone(area,number):
    d=re.sub(r'\D','',number)
    if len(d)<9 and area:d=re.sub(r'\D','',area)+d
    p=phone(d)
    # Only fixed-line corporate telephone numbers in the public register.
    return p if re.fullmatch(r'\+380(?:3[1-8]|4[1-8]|5[1-7]|6[12459])[0-9]{7}',p) else ''
def treasury_build():
    tmp=treasury_path+'.tmp'
    try:
        try:raw=public_bytes(TREASURY_FILE,35_000_000,20)
        except Exception:
            archive=public_bytes(TREASURY_ZIP,35_000_000,20)
            with zipfile.ZipFile(io.BytesIO(archive)) as z:
                item=next(i for i in z.infolist() if i.filename.lower().endswith('.xlsx') and i.file_size<=35_000_000)
                raw=z.read(item)
        if os.path.exists(tmp):os.unlink(tmp)
        count=0;addresses=0;phones=0
        with sqlite3.connect(tmp) as db:
            db.execute('CREATE TABLE t(code TEXT,name TEXT,parent TEXT,parent_name TEXT,address TEXT,phone1 TEXT,phone2 TEXT,kind TEXT)')
            batch=[]
            for r in xlsx_rows(raw):
                code=organization_code(r['code'])
                if not code or not r['name'] or re.match(r'^(?:ФОП|ФІЗИЧНА ОСОБА)',r['name'],re.I):continue
                addr=safe_text(r['address'])
                if HOUSE.search(addr) or len(addr)<10:addr=''
                if addr and r['postal'] and re.fullmatch(r'\d{4,5}',r['postal']) and r['postal'] not in addr:addr=r['postal'].zfill(5)+', '+addr
                p1=treasury_phone(r['area'],r['phone1']);p2=treasury_phone(r['area'],r['phone2'])
                addresses+=bool(addr);phones+=bool(p1 or p2)
                batch.append((code,safe_text(r['name'],400),organization_code(r['parent']),safe_text(r['parentName'],400),addr,p1,p2,safe_text(r['kind'],60)))
                count+=1
                if len(batch)>=1000:db.executemany('INSERT INTO t VALUES(?,?,?,?,?,?,?,?)',batch);batch=[]
                if count>260_000:raise ValueError('Row limit')
            if batch:db.executemany('INSERT INTO t VALUES(?,?,?,?,?,?,?,?)',batch)
            if count<100:raise ValueError('Unexpected treasury format')
            db.execute('CREATE INDEX t_code ON t(code)');db.execute('CREATE INDEX t_parent ON t(parent)')
        os.replace(tmp,treasury_path)
        with treasury_lock:treasury_state.update(status='ready',count=count,addresses=addresses,phones=phones)
    except Exception as e:
        # Report the stage, not the source records.
        print('Treasury import:',type(e).__name__,str(e)[:120],flush=True)
        try:os.unlink(tmp)
        except OSError:pass
        with treasury_lock:treasury_state.update(status='unavailable',count=0,retry=time.monotonic()+1200)
def treasury_query(code):
    out={'code':code,'status':'not_in_company_index','source':TREASURY_PAGE,'sourceDate':TREASURY_DATE,'records':[],'relations':[]}
    if not organization_exists(code):return out
    with treasury_lock:
        if treasury_state['status']=='idle' or (treasury_state['status']=='unavailable' and time.monotonic()>=treasury_state['retry']):
            treasury_state['status']='loading';threading.Thread(target=treasury_build,daemon=True).start()
        status=treasury_state['status']
    out['status']=status
    if status!='ready':return out
    with sqlite3.connect('file:'+treasury_path+'?mode=ro&immutable=1',uri=True) as db:
        rows=list(db.execute('SELECT name,parent,parent_name,address,phone1,phone2,kind FROM t WHERE code=? LIMIT 15',(code,)))
        for name,parent,pname,addr,p1,p2,kind in rows:
            out['records'].append({'name':name,'address':addr,'phones':list(dict.fromkeys(p for p in (p1,p2) if p)),'kind':kind})
            if parent and parent!=code and organization_exists(parent):
                out['relations'].append({'code':parent,'name':pname,'kind':'parent'})
        for c,n in db.execute('SELECT DISTINCT code,name FROM t WHERE parent=? AND code<>? ORDER BY code LIMIT 12',(code,code)):
            if organization_exists(c):out['relations'].append({'code':c,'name':n,'kind':'child'})
    out['status']='ok' if out['records'] or out['relations'] else 'not_found'
    return out

class Handler(BaseHTTPRequestHandler):
    server_version='GraphAPI'
    def log_message(self,*args):pass
    def reply(self,status,data):
        b=json.dumps(data,ensure_ascii=False,separators=(',',':')).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(b)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        if self.headers.get('Origin')==ORIGIN:
            self.send_header('Access-Control-Allow-Origin',ORIGIN);self.send_header('Vary','Origin')
        self.end_headers()
        try:self.wfile.write(b)
        except (BrokenPipeError,ConnectionResetError):pass
    def do_GET(self):
        p=urlsplit(self.path)
        if p.path in ('/','/health'):
            self.reply(200,{'ok':True,'service':'007-Graph-API','version':'0.2.4','registryAvailable':os.path.isfile(REGISTRY_PATH),'treasuryStatus':treasury_state['status'],'treasuryRows':treasury_state['count'],'treasuryColumns':treasury_state['columns'],'treasuryAddressRows':treasury_state['addresses'],'treasuryPhoneRows':treasury_state['phones']});return
        if p.path not in ('/api/smida','/api/registry','/api/gleif','/api/treasury'):
            self.reply(404,{'error':'not_found'});return
        if self.headers.get('Origin') not in (None,ORIGIN):
            self.reply(403,{'error':'origin_not_allowed'});return
        q=parse_qs(p.query);code=q.get('edrpou',[''])[0]
        if not CODE.fullmatch(code) or len(set(code))==1 or set(q)!= {'edrpou'} or len(q['edrpou'])!=1:
            self.reply(400,{'error':'invalid_edrpou'});return
        if p.path=='/api/treasury':
            try:self.reply(200,treasury_query(code))
            except Exception:self.reply(503,{'error':'treasury_unavailable'})
            return
        if p.path=='/api/gleif':
            now=time.monotonic()
            with lei_lock:
                item=lei_cache.get(code)
                if item and now-item[0]<21600:
                    lei_cache.move_to_end(code);self.reply(200,item[1]);return
                while lei_events and now-lei_events[0]>=3600:lei_events.popleft()
                if len(lei_events)>=30:self.reply(429,{'error':'hourly_limit'});return
                lei_events.append(now)
            if not lei_slots.acquire(blocking=False):self.reply(429,{'error':'busy'});return
            try:
                data=gleif_query(code)
                with lei_lock:
                    lei_cache[code]=(time.monotonic(),data)
                    while len(lei_cache)>80:lei_cache.popitem(last=False)
                self.reply(200,data)
            except Exception:self.reply(503,{'error':'gleif_unavailable'})
            finally:lei_slots.release()
            return
        if p.path=='/api/registry':
            if not os.path.isfile(REGISTRY_PATH):
                self.reply(503,{'error':'registry_unavailable'});return
            now=time.monotonic()
            with registry_lock:
                while registry_events and now-registry_events[0]>=3600:registry_events.popleft()
                if len(registry_events)>=90:
                    self.reply(429,{'error':'hourly_limit'});return
                registry_events.append(now)
            if not registry_slots.acquire(blocking=False):
                self.reply(429,{'error':'busy'});return
            try:self.reply(200,registry_query(code))
            except Exception:self.reply(503,{'error':'registry_unavailable'})
            finally:registry_slots.release()
            return
        now=time.monotonic()
        with lock:
            item=cache.get(code)
            if item and now-item[0]<TTL:
                data=item[1];cache.move_to_end(code)
            else:
                data=None
                while events and now-events[0]>=3600:events.popleft()
                if len(events)>=MAX_PER_HOUR:
                    self.reply(429,{'error':'hourly_limit'});return
                events.append(now)
        if data is not None:self.reply(200,data);return
        if not slots.acquire(blocking=False):
            self.reply(429,{'error':'busy'});return
        try:
            data=gather(code)
            if not data['profileOk'] and not data['indexOk']:
                self.reply(502,{'error':'smida_unavailable','code':code});return
            with lock:
                cache[code]=(time.monotonic(),data)
                while len(cache)>MAX_CACHE:cache.popitem(last=False)
            self.reply(200,data)
        except Exception:
            self.reply(502,{'error':'smida_unavailable','code':code})
        finally:slots.release()

if __name__=='__main__':
    ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','8080'))),Handler).serve_forever()
