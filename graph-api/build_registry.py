"""Build a read-only corporate-role index from the official UO (legal entities) archive.
No FOP, personal ID numbers, personal addresses, contact information, or raw XML is retained.
"""
import os, re, sqlite3, tempfile, urllib.request, zipfile, unicodedata, sys
from pathlib import Path
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree as ET
REGISTER="https://data.gov.ua/dataset/03cc1239-3988-4451-aa0d-aadb77448714/resource/d40cc921-39bb-44fd-be06-dc02589f45c6/download/uo.zip"
SOURCE="https://data.gov.ua/dataset/a1799820-195b-4982-8141-6e84f58103e7"
ORGANIZATION=re.compile(r'товариств|підприємств|організаці|компані|корпораці|фонд|відділенн|відділ|управлін|державн|міськ|сільськ|обласн|районн|виконавч|комітет|банк|рада|кооператив|асоціац|спілк|університет|інститут|академі|установ|акціонерн|об[’\x27]єднан|заклад|профспілк|благодійн|релігійн|^(?:ТОВ|ПП|АТ|ДП|ФОП|КП|ПРАТ|ВАТ|ГО|ТДВ)\s',re.I)
PATRONYMIC=re.compile(r'(?:ович|евич|євич|йович|ич|івна|ївна|овна|евна|євна|ична|огли|кызы|кизи)$',re.I)
PERSON_ROLE=re.compile(r'(.+?)\s+[–—-]\s+(?:керівник|директор)(?:\b|$)',re.I)
CODE=re.compile(r'^\d{8}$')
def clean(v):
    return ' '.join(unicodedata.normalize('NFKC',v or '').split())
def name_key(v):
    return clean(v).casefold().replace('’',"'").replace('ʼ',"'")
def codeint(v):
    v=clean(v)
    return int(v) if CODE.fullmatch(v) and len(set(v))>1 else 0
def human(name,founder=False):
    name=clean(name).split(';')[0].strip()
    w=name.split()
    if ORGANIZATION.search(name) or not 2<=len(w)<=5 or not 5<=len(name)<=100 or not all(c.isalpha() or c in " -'’ʼ." for c in name):return ''
    # A founder without a structured person marker is only classified from a conventional full name.
    if founder and (len(w)!=3 or not PATRONYMIC.search(w[-1])):return ''
    return name_key(name)
def local(tag):return tag.rsplit('}',1)[-1]
def children(el,name):return [e for e in el if local(e.tag)==name]
def one(el,name):return next(iter(children(el,name)),None)
def val(el,name):
    e=one(el,name);return clean(e.text) if e is not None else ''
def records(subject):
    code=codeint(val(subject,'EDRPOU'))
    name=val(subject,'NAME')[:450]
    if not code or not name:return None
    roles=set();orgs=set();unknown=set()
    for group in children(subject,'SIGNERS'):
        for item in children(group,'SIGNER'):
            raw=clean(item.text)
            m=PERSON_ROLE.match(raw)
            if m:
                k=human(m.group(1))
                if k:roles.add((code,k,1))
    for group in children(subject,'FOUNDERS'):
        for item in children(group,'FOUNDER'):
            raw=clean(val(item,'NAME') or item.text).split(';')[0].strip()
            if not raw or len(raw)>400 or re.search(r'адреса:|місце проживання|паспорт|рнокпп',raw,re.I):continue
            oc=codeint(val(item,'EDRPOU') or val(item,'CODE') or val(item,'EDRPOU_CODE'))
            if oc and oc!=code:
                orgs.add((code,oc,raw[:350]));continue
            k=human(raw,True)
            if k:roles.add((code,k,2))
            elif ORGANIZATION.search(raw) and not re.search(r'\b\d{9,}\b',raw):
                orgs.add((code,0,raw[:350]))
            elif len(raw)>3 and not re.search(r'\d',raw) and len(raw.split())<=6:
                # Preserve ambiguous founder names only in the company card, never reverse-match them.
                unknown.add((code,raw[:100]))
    return (code,name),roles,orgs,unknown
SCHEMA="""
PRAGMA journal_mode=OFF;
PRAGMA synchronous=OFF;
PRAGMA temp_store=FILE;
PRAGMA cache_size=-24000;
CREATE TABLE company(code INTEGER PRIMARY KEY,name TEXT NOT NULL);
CREATE TABLE role(code INTEGER NOT NULL, name TEXT NOT NULL, kind INTEGER NOT NULL,PRIMARY KEY(code,name,kind)) WITHOUT ROWID;
CREATE TABLE org_founder(code INTEGER NOT NULL,owner_code INTEGER NOT NULL,name TEXT NOT NULL,PRIMARY KEY(code,owner_code,name)) WITHOUT ROWID;
CREATE TABLE other_founder(code INTEGER NOT NULL,name TEXT NOT NULL,PRIMARY KEY(code,name)) WITHOUT ROWID;
CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
"""
def build(archive_path,db_path,source_date):
    db=sqlite3.connect(db_path);db.executescript(SCHEMA);total=0;found=set()
    batch=[];roles=[];orgs=[];other=[]
    def flush():
        db.executemany('INSERT OR REPLACE INTO company VALUES(?,?)',batch)
        db.executemany('INSERT OR IGNORE INTO role VALUES(?,?,?)',roles)
        db.executemany('INSERT OR IGNORE INTO org_founder VALUES(?,?,?)',orgs)
        db.executemany('INSERT OR IGNORE INTO other_founder VALUES(?,?)',other)
        db.commit();batch.clear();roles.clear();orgs.clear();other.clear()
    with zipfile.ZipFile(archive_path) as z:
        members=[x for x in z.infolist() if x.filename.lower().endswith('.xml') and not x.is_dir()]
        if not members:raise ValueError("Archive missing XML")
        for member in members:
            if member.file_size>7_000_000_000:raise ValueError('XML exceeds build limit')
            with z.open(member) as src:
                context=ET.iterparse(src,events=('start','end'));_,root=next(context)
                for event,node in context:
                    if event!='end' or local(node.tag)!='SUBJECT' or node is root:continue
                    result=records(node)
                    if result:
                        row,rr,oo,uu=result;batch.append(row);roles.extend(rr);orgs.extend(oo);other.extend(uu);total+=1
                        if row[0] in (186542,39625877):found.add(row[0])
                        if len(batch)>=2500:flush()
                        if total%100000==0:print('Processed legal entities:',total,flush=True)
                    try:root.remove(node)
                    except ValueError:pass
                    node.clear()
        if batch:flush()
    db.executescript('CREATE INDEX role_reverse ON role(name,code,kind); CREATE INDEX org_reverse ON org_founder(owner_code,code);')
    db.executemany('INSERT INTO meta VALUES(?,?)',[('source',SOURCE),('sourceDate',source_date),('count',str(total))]);db.commit()
    db.close()
    print('Indexed legal entities:',total,'size:',os.path.getsize(db_path),'sample codes present:',len(found),flush=True)
    return total,found

def main():
    target=Path(sys.argv[1] if len(sys.argv)>1 else '/app/registry.sqlite')
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/'uo.zip';size=0
        request=urllib.request.Request(REGISTER,headers={'User-Agent':'007-Graph legal entities open data index'})
        with urllib.request.urlopen(request,timeout=90) as response,path.open('wb') as dst:
            try:source_date=parsedate_to_datetime(response.headers.get('Last-Modified')).astimezone(timezone.utc).date().isoformat()
            except Exception:source_date=''
            while chunk:=response.read(1024*1024):
                size+=len(chunk)
                if size>450*1024*1024:raise ValueError('Archive beyond free-build budget')
                dst.write(chunk)
        n,found=build(path,target,source_date)
        if n<100_000 or len(found)!=2 or target.stat().st_size>900*1024*1024:raise ValueError('Archive index failed coverage or storage validation')
if __name__=='__main__':main()
