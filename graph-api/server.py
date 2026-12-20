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
            self.reply(200,{'ok':True,'service':'007-Graph-API','version':'0.2.1','registryAvailable':os.path.isfile(REGISTRY_PATH)});return
        if p.path not in ('/api/smida','/api/registry'):
            self.reply(404,{'error':'not_found'});return
        if self.headers.get('Origin') not in (None,ORIGIN):
            self.reply(403,{'error':'origin_not_allowed'});return
        q=parse_qs(p.query);code=q.get('edrpou',[''])[0]
        if not CODE.fullmatch(code) or len(set(code))==1 or set(q)!= {'edrpou'} or len(q['edrpou'])!=1:
            self.reply(400,{'error':'invalid_edrpou'});return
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
