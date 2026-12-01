import csv,json,glob,sys,collections
D={int(float(d['k'])):d for d in csv.DictReader(open('draws.csv'))}
keys={'s06_failsafe_flow_go':['lv_t','lv_mode','lv_reason','lv_x','lv_y','modes'],'s11_follow_go':['lv_t','lv_reason','lv_x','frac_inside','range_min','takeoff_peak_z','walk_mean'],
's01_gate3_go@clr':['lv_t','hold_max_err','hold_rms','peak_z','t_handover','thr_at_cap_frac','lv_reason','complete'],'s01_gate3_b@clr':['hold_max_err','hold_rms','peak_z','t_handover','thr_at_cap_frac'],
's05_dropout_go':['max_dev','landed','lv_t','lv_reason','modes'],'s12_fastclr_go':['hold_s','lean_max_deg','speed_last3'],'s17_range_frozen_go':['lv_t','lv_reason','rise'],'s18_front_dead_go':['v_forward_max','t_blind','lv_t']}
for c,ks in keys.items():
    if len(sys.argv)>1 and c not in sys.argv[1:]: continue
    n=0
    for f in glob.glob('runs/*.csv'):
        for r in csv.reader(open(f),quotechar='"'):
            if len(r)==8 and r[1]==c and (r[2]=='0' or r[5]=='0'):
                j=json.loads(r[7].replace("'",'"'));d=D.get(int(r[0]))
                if d is None: continue
                n+=1
                if n<=9: print(c,r[0],r[4],[ (k,round(j[k],3) if isinstance(j[k],float) else j[k]) for k in ks if k in j],'wN %.2f wE %.2f rb %.3f vb %.2f drag %.2f ts %.2f'%(float(d['wmag'])*__import__('math').cos(float(d['wdir'])),float(d['wmag'])*__import__('math').sin(float(d['wdir'])),float(d['rbias']),float(d['vbat']),float(d['drag']),float(d['ts'])))
