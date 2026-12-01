"""Retrospective fixed-header analysis; python -I analyse.py source_project new_output_dir"""
from pathlib import Path
import sys,json,hashlib,math,datetime as dt
from collections import Counter
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent; src=Path(sys.argv[1]); O=Path(sys.argv[2]); O.mkdir(exist_ok=False); old=P.parent/'aqi_reanalysis/run1';raw=src/'data/raw/sonoma2020'; sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest(); js=lambda f:json.loads(f.read_bytes()); wr=lambda p,v:p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf8'); fld=['PM2.5 (ATM)','PM2.5_b (ATM)','PM2.5 (CF=1)','PM2.5_b (CF=1)','Humidity']; names=['a1','b1','a2','b2','rh'];qc=Counter();frames=[]; meta=js(old/'input_hashes.json');rf=raw/'AirNow_hourly_Sebastopol_2020.csv';assert sha(rf)==meta['station_input'];ref=pd.read_csv(rf);ll=ref[['lat','lon']].drop_duplicates().to_numpy();assert ll.shape==(1,2);lat,lon=ll[0];ref['ts']=pd.to_datetime(ref['Date (UTC)'],utc=True,format='%Y%m%d %H:%M');ref['PM2.5']=pd.to_numeric(ref['PM2.5'],errors='coerce');ref=ref.loc[ref['PM2.5'].ge(0),['ts','PM2.5']].rename(columns={'PM2.5':'reference'}).drop_duplicates();assert ref.ts.is_unique
prior=pd.read_csv(old/'daily_reclassified.csv',dtype={'sid':str},usecols=['sid','day']);assert not prior.duplicated().any();ids=set();
for f in sorted(raw.glob('PurpleAir_*.csv')):
 h=sha(f);v=f.stem.split('_');sid=v[1];assert meta['hourly_sensor_files'][sid+'-'+h[:12]]==h and sid not in ids;ids.add(sid);g=pd.read_csv(f,usecols=['date (UTC)']+fld);qc['source_rows']+=len(g)
 if len(g)<100:qc['short_file_rows']+=len(g);continue
 g=g.rename(columns=dict(zip(fld,names))|{'date (UTC)':'ts'});g['ts']=pd.to_datetime(g.ts,utc=True,errors='raise');assert g.ts.dt.floor('h').equals(g.ts);g[names]=g[names].apply(pd.to_numeric,errors='coerce');g=g.drop_duplicates(['ts']+names);bad=g.ts.duplicated(keep=False);qc['conflicting_duplicate_rows']+=int(bad.sum());g=g[~bad].copy();g['day']=g.ts.dt.tz_convert('America/Los_Angeles').dt.strftime('%Y-%m-%d');g=g[g.day.between('2020-08-01','2020-11-06')].copy();qc['season_unique_nonconflict']+=len(g); valid=np.isfinite(g[names]).all(axis=1)&g[names[:4]].gt(0).all(axis=1)&g.rh.between(0,100);g=g[valid].copy();qc['four_fields_rh_valid']+=len(g)
 g['H1']=(g.a1+g.b1)/2;g['H2']=(g.a2+g.b2)/2;g=g[g[['H1','H2']].le(1500).all(axis=1)&g[['H1','H2']].gt(.3).any(axis=1)].copy();qc['range_valid']+=len(g)
 keep=np.ones(len(g),bool)
 for c in ('1','2'):
  diff=(g['a'+c]-g['b'+c]).abs();keep &= ((diff<=5)|(diff<=.30*g['H'+c])).to_numpy()
 g=g[keep].copy();qc['channel_qc_valid']+=len(g);y,x=map(float,v[-2:]);rad=math.pi/180;g['km']=12742*math.asin(math.sqrt(math.sin((y-lat)*rad/2)**2+math.cos(lat*rad)*math.cos(y*rad)*math.sin((x-lon)*rad/2)**2));g['sid']=sid;frames.append(g[['sid','ts','day','km','H1','H2','rh']]);
assert len(ids)==len(meta['hourly_sensor_files']);g=pd.concat(frames,ignore_index=True).merge(prior,on=['sid','day'],how='inner',validate='many_to_one');assert not g.duplicated(['sid','ts']).any();qc['in_prior_eligible_days']=len(g)
def cf(x,r):
 a=.524*x-.0862*r+5.75;b=.000421*x*x+.392*x+3.44;t=.0244*x-13.9;return np.maximum(0,np.where(x<570,a,np.where(x<611,t*b+(1-t)*a,b)))
def atm(x,r):
 lo=.524*x-.0862*r+5.75;mid=.786*x-.0862*r+5.75;hi=.000884*x*x+.69*x+2.966;w=(x-30)/20;t=(x-210)/50;return np.maximum(0,np.select([x<30,x<50,x<210,x<260],[lo,lo*(1-w)+mid*w,mid,mid*(1-t)+hi*t],default=hi))
for c in ('H1','H2'):g['cf_'+c]=cf(g[c],g.rh);g['atm_'+c]=atm(g[c],g.rh)
vs=['H1','H2','cf_H1','atm_H2','atm_H1','cf_H2'];pairs={'raw':('H1','H2'),'assigned':('cf_H1','atm_H2'),'reversed':('atm_H1','cf_H2'),'same_cf':('cf_H1','cf_H2')}
def daily(frame,cols):
 a=frame.groupby(['sid','day'],as_index=False).agg(n=('ts','count'),**{k:(k,'mean') for k in cols});a=a[(a.n>=18)&a.H1.le(1000)&a.H2.le(1000)].copy()
 for ed,starts in [('era',[121,355,555,1505,2505]),('2024',[91,355,555,1255,2255])]:
  for c in cols:a[ed+'_'+c]=np.searchsorted(starts,np.floor(np.round(a[c]*10,9)).astype(int),side='right')
 return a
D=daily(g,vs);D.to_csv(O/'network_daily.csv',index=False);stat={}; n=len(D);assert n and D.n.min()>=18
for ed in ['era','2024']:
 counts={};inds={}
 for k,(a,b) in pairs.items():
  s=D[ed+'_'+a];t=D[ed+'_'+b];ind=(s!=t).astype(int);inds[k]=ind;counts[k]={'disagreed':int(ind.sum()),'pct':float(100*ind.mean()),'first_higher':int((s>t).sum()),'second_higher':int((s<t).sum())}
 diff=inds['assigned']-inds['raw'];weight=pd.DataFrame({'sid':D.sid,'day':pd.to_datetime(D.day),'delta':diff,'n':1});sites=weight.groupby('sid')[['delta','n']].sum().to_numpy();dd=weight.groupby('day')[['delta','n']].sum();dd=dd.reindex(pd.date_range(dd.index.min(),dd.index.max()),fill_value=0).to_numpy();rng=np.random.default_rng(20261121);bi=sites[rng.integers(len(sites),size=(5000,len(sites)))].sum(axis=1);di=((rng.integers(len(dd),size=(5000,math.ceil(len(dd)/7),1))+np.arange(7))%len(dd)).reshape(5000,-1)[:,:len(dd)];bj=dd[di].sum(axis=1); ci=lambda v:np.percentile(100*v[:,0]/v[:,1],[2.5,97.5]).tolist();stat[ed]=dict(counts=counts,delta_pp=float(100*diff.mean()),delta_ci_site=ci(bi),delta_ci_block=ci(bj),raw_only=int(((inds['raw']==1)&(inds['assigned']==0)).sum()),assigned_only=int(((inds['raw']==0)&(inds['assigned']==1)).sum()))
joined=g.merge(ref,on='ts',validate='many_to_one');rs={};tails={};
for radius in [5,10]:
 j=joined[joined.km<=radius].copy();dd=daily(j,vs+['reference']).merge(D[['sid','day']],on=['sid','day'],validate='one_to_one');assert len(dd)>0;dd.to_csv(O/f'reference_{radius}km_daily.csv',index=False);rr={}
 for c in vs:
  err=dd[c]-dd.reference;rr[c]=dict(mae=float(err.abs().mean()),mean_error=float(err.mean()),era_match=int((dd['era_'+c]==dd.era_reference).sum()),retro_match=int((dd['2024_'+c]==dd['2024_reference']).sum()))
 rs[radius]=dict(n=len(dd),sensors=int(dd.sid.nunique()),dates=int(dd.day.nunique()),series=rr)
 # All qualifying matched hours on prior eligible days, not restricted by subsequent daily RH/channel completeness.
 per=[];sub=[]
 for sid,f in j.groupby('sid'):
  low=f[f.reference.ge(10)&f.reference.lt(35)];hi=f[f.reference.gt(100)];
  if len(low)<20 or len(hi)<10:continue
  qa=[float((low[c]/low.reference).median()) for c in ['H1','H2']];x=[float((hi[c]/hi.reference).median()/l) for c,l in zip(['H1','H2'],qa)];per.append([sid,len(low),len(hi),*qa,*x,x[1]-x[0]]);sub.append(hi)
 pp=pd.DataFrame(per,columns=['sid','n_low','n_high','gain_H1','gain_H2','ratio_H1','ratio_H2','delta']);pp.to_csv(O/f'tail_{radius}km.csv',index=False)
 if per:
  hi=pd.concat(sub);ar=pp.delta.to_numpy();rng=np.random.default_rng(20261121);boot=np.median(ar[rng.integers(len(ar),size=(5000,len(ar)))],axis=1);tails[radius]=dict(sensors=len(pp),sensor_hours=int(pp.n_high.sum()),distinct_reference_hours=int(hi.ts.nunique()),dates=int(hi.day.nunique()),ratio_H1=float(pp.ratio_H1.median()),ratio_H2=float(pp.ratio_H2.median()),paired_diff=float(pp.delta.median()),ci=np.percentile(boot,[2.5,97.5]).tolist())
 else:tails[radius]={'sensors':0}
ans=dict(time_utc=dt.datetime.now(dt.timezone.utc).isoformat(),qc=dict(qc),n=n,sensors=int(D.sid.nunique()),dates=int(D.day.nunique()),stat=stat,reference=rs,high_response=tails,script=sha(Path(__file__)),plan=sha(P/'protocol.md'),source_manifest=sha(old/'input_hashes.json'),prior_daily=sha(old/'daily_reclassified.csv'),paper_xml=sha(P.parents[1]/'research/searches/bark22_retry/response.xml'),map_faq=sha(P.parent/'aqi_reanalysis/epa_map/source.pdf'),outputs={f.name:sha(f) for f in sorted(O.glob('*.csv'))});wr(O/'results.json',ans);print(json.dumps(ans,indent=1))
