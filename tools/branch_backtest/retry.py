import json,re,time,urllib.request
SEEDS={'凱基-台北','凱基-松山','凱基-市政','元大-土城永寧','元大-竹科','群益金鼎-大安','富邦-建國','富邦-南屯','康和-永和','美林'}
cands={}
for c in json.load(open('candidates.json')): cands[f"{c['stockId']}|{c['date']}"]=c
last={}
for l in open('cache.jsonl'):
    r=json.loads(l); last[r['key']]=r
def fetch(code,e,f):
    u=f'https://fubon-ebrokerdj.fbs.com.tw/z/zc/zco/zco.djhtm?a={code}&e={e}&f={f}'
    h=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read().decode('big5',errors='ignore')
    t=re.sub(r'<script[\s\S]*?</script>',' ',h); t=re.sub(r'<[^>]*>',' ',t); t=re.sub(r'\s+',' ',t)
    r=[(m[0],int(m[1].replace(',','')),int(m[2].replace(',','')),int(m[3].replace(',','')),float(m[4])) for m in re.findall(r'(\S+) ([\d,]+) ([\d,]+) ([\d,]+) ([\d.]+)%',t)]
    return r[0::2],r[1::2],len(r)
def call(key,code,e,f):
    try:
        b,s,n=fetch(code,e,f); valid=n==30 and all(x[1]-x[2]==x[3] for x in b) and all(x[2]-x[1]==x[3] for x in s)
        rec={'key':key,'valid':valid,'n':n,'buy':b,'sell':s}
    except Exception as ex:
        rec={'key':key,'valid':False,'n':0,'error':str(ex)[:120],'buy':[],'sell':[]}
    with open('cache.jsonl','a') as fh: fh.write(json.dumps(rec,ensure_ascii=False)+'\n')
    time.sleep(3); return rec
todo=[k for k,v in last.items() if v.get('error')]
print('重試',todo)
for key in todo:
    kind,code,date=key.split('|')
    c=cands[f'{code}|{date}']
    if kind=='D':
        r=call(key,code,date,date); print(key,'有效' if r['valid'] else '仍無效',r.get('error'))
        if r['valid'] and any(x[0] in SEEDS for x in r['buy']):
            p=call(f'P|{code}|{date}',code,c['prevStart'],c['prevEnd']); print(' P',p['valid'])
    else:
        r=call(key,code,c['prevStart'],c['prevEnd']); print(key,'有效' if r['valid'] else '仍無效',r.get('error'))
