import json,math,sys
# 依 docs/BRANCH_BACKTEST_PLAN.md 預先登記的標準；--counts-only 只印樣本數，不印比例（抓取中不看結果）。
COUNTS_ONLY='--counts-only' in sys.argv
SEEDS={'凱基-台北','凱基-松山','凱基-市政','元大-土城永寧','元大-竹科','群益金鼎-大安','富邦-建國','富邦-南屯','康和-永和','美林'}
MIN_N,MIN_DIFF,MIN_Z=50,0.10,2.50
L=json.load(open('candidates.json'))
for p in ('in','out'):
    days=sorted({x['date'] for x in L if x['period']==p}); keep=set(days[::2])
    L=[x for x in L if x['period']!=p or x['date'] in keep]
cache={}
for line in open('cache.jsonl'):
    r=json.loads(line); cache[r['key']]=r
rows=[];invalid=[];missing=0
for c in L:
    d=cache.get(f"D|{c['stockId']}|{c['date']}")
    if d is None: missing+=1; continue
    if not d['valid']: invalid.append(d['key']); continue
    seeds=[x for x in d['buy'] if x[0] in SEEDS]
    row={'period':c['period'],'weak':c['nextClose']<c['nextOpen'],'gapup':c['nextOpen']>c['close'],'S':bool(seeds)}
    if seeds:
        top=max(seeds,key=lambda x:x[3]); row['share']=top[4]
        p=cache.get(f"P|{c['stockId']}|{c['date']}")
        net=None
        if p and p['valid']:
            b=next((x for x in p['buy'] if x[0]==top[0]),None); s=next((x for x in p['sell'] if x[0]==top[0]),None)
            net=b[3] if b else (-s[3] if s else None)
        row['prior_net']=net
    rows.append(row)
print(f'候選股日 {len(L)}｜已抓 {len(rows)}｜尚未抓 {missing}｜無效頁面 {len(invalid)}',invalid[:5])
def ztest(a,b,key):
    n1,n2=len(a),len(b)
    if n1==0 or n2==0: return None
    k1,k2=sum(x[key] for x in a),sum(x[key] for x in b)
    p1,p2=k1/n1,k2/n2; pp=(k1+k2)/(n1+n2); se=math.sqrt(pp*(1-pp)*(1/n1+1/n2))
    return {'n1':n1,'n2':n2,'p1':p1,'p2':p2,'diff':p1-p2,'z':0 if se==0 else (p1-p2)/se}
H={
 'H4 S=1 對 S=0（走弱）':(lambda r:r['S'],lambda r:not r['S'],'weak',lambda r:True),
 'H5 S=1 對 S=0（開高）':(lambda r:r['S'],lambda r:not r['S'],'gapup',lambda r:True),
 'H6 佔比>=5% 對 <5%（走弱，僅S=1）':(lambda r:r['S'] and r['share']>=5,lambda r:r['S'] and r['share']<5,'weak',lambda r:True),
 'H7 前4日淨買<=0 對 >0（走弱，僅S=1）':(lambda r:r['S'] and r.get('prior_net') is not None and r['prior_net']<=0,lambda r:r['S'] and r.get('prior_net') is not None and r['prior_net']>0,'weak',lambda r:True),
}
for name,(g1,g2,key,_) in H.items():
    res={};ok=True
    for per in ('in','out'):
        A=[r for r in rows if r['period']==per]
        res[per]=ztest([r for r in A if g1(r)],[r for r in A if g2(r)],key)
        if res[per] is None or res[per]['n1']<MIN_N or res[per]['n2']<MIN_N: ok=False
    print(name)
    for per,lab in (('in','樣本內'),('out','樣本外')):
        c=res[per]
        if c is None: print(f'  {lab}：無資料'); continue
        if COUNTS_ONLY: print(f"  {lab}：n={c['n1']} / {c['n2']}")
        else: print(f"  {lab}：n={c['n1']} / {c['n2']}｜{c['p1']*100:.1f}% 對 {c['p2']*100:.1f}%｜差 {c['diff']*100:+.1f} 個百分點｜z={c['z']:.2f}")
    if COUNTS_ONLY: continue
    a,b=res['in'],res['out']
    passed=ok and all(abs(c['diff'])>=MIN_DIFF and abs(c['z'])>=MIN_Z for c in (a,b)) and (a['diff']>0)==(b['diff']>0)
    print('  判定：', '通過' if passed else '不通過（無法判斷，不代表沒有效果）')
