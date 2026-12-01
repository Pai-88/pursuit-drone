import csv,json,glob,math,collections,numpy as np
D={int(float(d['k'])):d for d in csv.DictReader(open('draws.csv'))}
R=collections.defaultdict(dict)
for f in glob.glob('runs/*.csv'):
    for r in csv.reader(open(f),quotechar='"'):
        if len(r)==8 and int(r[0])>0:
            j=json.loads(r[7].replace("'",'"')); j['_p']=r[2]=='1'; j['_a']=r[5]=='1'; R[r[1]][int(r[0])]=j
def g(k,p): return float(D[k][p])
wN=lambda k:g(k,'wmag')*math.cos(g(k,'wdir'))
print('s01@clr hold_max_err by rsig x vib half')
for c in ['s01_gate3_go@clr','s01_gate3_b@clr','s05_dropout_go']:
    for a,b in [(0.02,.03),(.03,.04)]:
        for u,v in [(1.5,2.5),(2.5,3.5)]:
            ks=[k for k in R[c] if a<=g(k,'rsig')<b and u<=g(k,'vib')<v]
            key='hold_max_err' if 's01' in c else 'max_dev'
            e=[R[c][k][key] for k in ks if R[c][k].get(key) is not None]
            lim=0.1 if 's01' in c else 0.15
            print(c,'rsig',a,b,'vib',u,v,'n',len(ks),'over %d'%sum(x>lim for x in e),'med %.3f max %.3f'%(np.median(e),max(e)) if e else '')
for c in ['s06_failsafe_flow_go','s13_walkat_norear_go','s11_follow_go','s05_dropout_go','s01_gate3_go']:
    print(c)
    for a,b in [(-.3,-.1),(-.1,0),(0,.05),(.05,.1),(.1,.15),(.15,.2),(.2,.3)]:
        ks=[k for k in R[c] if a<=wN(k)<b]
        kl=[k for k in ks if R[c][k].get('lv_reason')==22 or R[c][k].get('landed')]
        x=[R[c][k].get('range_min') for k in ks if R[c][k].get('range_min') is not None]
        print('  wN %.2f..%.2f n %d keepout/landed %d'%(a,b,len(ks),len(kl)), 'range_min %.2f'%min(x) if x else '')
for c in ['s11_follow_go','s11_follow_b']:
    f=np.array([j['frac_inside'] for j in R[c].values()]);m=np.array([j['range_min'] for j in R[c].values()])
    print(c,'frac p5/50/95/max',np.percentile(f,[5,50,95,100]).round(3),'range_min p0/5/50',np.percentile(m,[0,5,50]).round(2),'under2',(m<2).sum(),len(m))
for c in ['s14_charge_go','s14_charge_b']:
    q=[(j['wall_clear_min'],k) for k,j in R[c].items() if j['_a']]; q.sort()
    print(c,'clear min/p5/p50',np.percentile([x[0] for x in q],[0,5,50]).round(3),'fail',[(k,round(x,3),round(wN(k),2)) for x,k in q if x<.35])
    for a,b in [(-.3,0),(0,.1),(.1,.3)]:
        z=[x for x,k in q if a<=wN(k)<b]; print('   wN',a,b,'n',len(z),'fail',sum(x<.35 for x in z))
for c in ['s12_draft_go','s12_draft_b']:
    for a,b in [(.05,.08),(.08,.1),(.1,.12),(.12,.15)]:
        z=[j['speed_last3'] for k,j in R[c].items() if a<=g(k,'drag')<b and j.get('speed_last3') is not None]; print(c,'drag',a,b,len(z),'fail',sum(x>=.1 for x in z),'max %.3f'%max(z) if z else '')
for c in R:
    if 's12_fastclr' in c:
        z=[(round(j['lean_max_deg'],3),round(j['speed_last3'],3),k) for k,j in R[c].items() if not j['_p']]; print(c,sorted(z)[-8:])
    if 's04' in c:
        z=[j['hold_after']+j['hold_s'] for j in R[c].values() if j.get('hold_s')]; h=[j['hold_after'] for j in R[c].values() if j.get('hold_after')]; print(c,'hold_after',min(h),max(h),'land start',min(z),max(z),'td max',max(j['touchdown_speed'] for j in R[c].values() if j.get('touchdown_speed') is not None),'noair',[k for k,j in R[c].items() if not j['_a']])
    if 's05' in c: print(c,'fails on max_dev',sum(1 for j in R[c].values() if j.get('max_dev') and j['max_dev']>.15),'landed',sum(1 for j in R[c].values() if j['landed']))
I=max(j['I_peak_A'] for c in R for j in R[c].values()); print('I peak',I, 'motor',max(j['I_motor_peak_A'] for c in R for j in R[c].values()))
print('td max',{c:round(max([j['touchdown_speed'] for j in R[c].values() if j.get('touchdown_speed') is not None] or [0]),2) for c in R})
print('off floor / h: noair by case',{c:[k for k,j in R[c].items() if not j['_a']][:14] for c in R if any(not j['_a'] for j in R[c].values())})
