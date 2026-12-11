import json,re,time,os,urllib.request
SEEDS={'凱基-台北','凱基-松山','凱基-市政','元大-土城永寧','元大-竹科','群益金鼎-大安','富邦-建國','富邦-南屯','康和-永和','美林'}
L=json.load(open('candidates.json'))
for p in ('in','out'):
    days=sorted({x['date'] for x in L if x['period']==p}); keep=set(days[::2])
    L=[x for x in L if x['period']!=p or x['date'] in keep]
CACHE='cache.jsonl'
done={}
if os.path.exists(CACHE):
    for line in open(CACHE):
        r=json.loads(line); done[r['key']]=r
def fetch(code,e,f):
    u=f'https://fubon-ebrokerdj.fbs.com.tw/z/zc/zco/zco.djhtm?a={code}&e={e}&f={f}'
    h=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read().decode('big5',errors='ignore')
    t=re.sub(r'<script[\s\S]*?</script>',' ',h); t=re.sub(r'<[^>]*>',' ',t); t=re.sub(r'\s+',' ',t)
    r=[(m[0],int(m[1].replace(',','')),int(m[2].replace(',','')),int(m[3].replace(',','')),float(m[4])) for m in re.findall(r'(\S+) ([\d,]+) ([\d,]+) ([\d,]+) ([\d.]+)%',t)]
    return r[0::2],r[1::2],len(r)
def put(rec):
    done[rec['key']]=rec
    with open(CACHE,'a') as f: f.write(json.dumps(rec,ensure_ascii=False)+'\n')
def call(key,code,e,f):
    if key in done: return done[key]
    try:
        b,s,n=fetch(code,e,f)
        valid=n==30 and all(x[1]-x[2]==x[3] for x in b) and all(x[2]-x[1]==x[3] for x in s)
        rec={'key':key,'valid':valid,'n':n,'buy':b,'sell':s}
    except Exception as ex:
        rec={'key':key,'valid':False,'n':0,'error':str(ex)[:120],'buy':[],'sell':[]}
    put(rec); time.sleep(3); return rec
total=len(L); i=0
for c in L:
    i+=1
    r=call(f"D|{c['stockId']}|{c['date']}",c['stockId'],c['date'],c['date'])
    if r['valid']:
        seeds=[x for x in r['buy'] if x[0] in SEEDS]
        if seeds: call(f"P|{c['stockId']}|{c['date']}",c['stockId'],c['prevStart'],c['prevEnd'])
    if i%50==0: print(time.strftime('%H:%M:%S'),f'{i}/{total}',flush=True)
print('完成',len(done),'筆快取',flush=True)
