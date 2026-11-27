"""Explicit assumption cases for 32 minerals, product / recycling / primary accounts.
All references and unobserved shares are assumptions, not fitted or optimized forecasts.
"""
from pathlib import Path
import sys,json,hashlib,copy
import pandas as pd,numpy as np
W=Path('/workspace');R=W/'mineral2100';O=Path(__file__).resolve().parent
V=W/'vehicle_allsector_extension_20261111';sys.path.insert(0,str(V));import build as veh
M='Ag Al B C Cd Ce Co Cr Cu Dy Fe Ga Ge Hf In Ir La Li Mg Mn Mo Nb Nd Ni Pb Pr Pt Sc Se Si Sn Ta Tb Te Ti V W Y Zn Zr'.split();K=len(M);J={m:i for i,m in enumerate(M)}
Y=np.arange(2020,2101);N=len(Y);ALPHA=.5
BASE=dict(name='S1_working',chem='NMC622',large='DAY',li_factor=1.,battery_life=8,storage_hours=12.,vrfb_share=.0,pv_factor=1.,pv_mix='reference',ccs_factor=1.,grid_transformer_Cu=.2,grid_HV_Al=.05,grid_lead_cable_Cu=.01,bus_fcv_pack_kWh=20.,bus_fcv_pack_Whkg=100.,brass_Cu=.7,magnet_Nd=.30,magnet_Dy=.01,legacy=.5,collection_interpretation=False,reuse_fraction=1.,other_future='legacy_intensity',yield_case='source',unreported_recycling_zero=False)
CASES=[BASE,dict(BASE,name='S2_Li_LCE',li_factor=2*6.94/(2*6.94+12.011+3*15.999)),dict(BASE,name='S3_equipment_A',chem='NMC811',battery_life=12,storage_hours=6.,pv_factor=1/1.2,pv_mix='cSi_Cu',ccs_factor=0.,grid_transformer_Cu=.1,grid_HV_Al=.02,grid_lead_cable_Cu=.005,bus_fcv_pack_kWh=10.),dict(BASE,name='S4_equipment_B',large='SLEEP',battery_life=6,vrfb_share=.2,pv_factor=1.2,grid_transformer_Cu=.3,grid_HV_Al=.15,grid_lead_cable_Cu=.05,bus_fcv_pack_kWh=30.,magnet_Nd=.28,magnet_Dy=.03),dict(BASE,name='S5_recovery_alternative',legacy=.25,collection_interpretation=True,reuse_fraction=.8,unreported_recycling_zero=True),dict(BASE,name='S6_other_GDP',other_future='GDP_only'),dict(BASE,name='S7_other_flat',other_future='flat2050'),dict(BASE,name='S8_ideal_yield',yield_case='perfect')]
DATA=R/'update_comparison_20261110/results_updated_native_all_sectors'
old=pd.read_csv(V/'all_sectors_extended_CONDITIONAL.csv.gz');old=old[old['case'].eq('F_E_plus_steel_Fe_proxy')&old.mineral.isin(M)]
inv=pd.read_csv(V/'vehicle_inventory_40_PARTIAL.csv.gz');inv=inv[inv['case'].eq('F_E_plus_steel_Fe_proxy')&inv.mineral.isin(M)]
acts=pd.read_csv(V/'road_activity_annual.csv')
co=pd.read_csv(DATA/'coefficients.csv');co=co[co.statistic.eq('average')&co.mineral.isin(M)]
pa=pd.read_csv(DATA/'power_activity.csv');ba=pd.read_csv(DATA/'battery_native_activity.csv');ha=pd.read_csv(DATA/'hydrogen_native_activity.csv')
pv=pd.read_csv(W/'pv_storage_revision_20261111/PV_technology_coefficients_t_per_GW.csv',index_col=0).reindex(columns=M)
pen=next((R/'originals').glob('Pelotte*/Data'));book=pen/'EV_MI_MS_Recycling.xlsx'
bmi=pd.read_excel(book,sheet_name='MI_Battery',index_col=0);cs=pd.read_csv(R/'input/imported/battery_chemistry_shares_2020_2100_ASSUMPTION.csv')
names={'Al': 'Aluminum', 'B': 'Boron', 'Cd': 'Cadmium', 'Cr': 'Chromium', 'Co': 'Cobalt', 'Cu': 'Copper', 'Dy': 'Dysprosium', 'Ga': 'Gallium', 'Ge': 'Germanium', 'Hf': 'Hafnium', 'In': 'Indium', 'Fe': 'Iron', 'Pb': 'Lead', 'Li': 'Lithium', 'Mn': 'Manganese', 'Mo': 'Molybdenum', 'Nd': 'Neodymium', 'Ni': 'Nickel', 'Nb': 'Niobium', 'Pr': 'Praesodymium', 'Se': 'Selenium', 'Si': 'Silicon', 'Ag': 'Silver', 'Ta': 'Tantalum', 'Te': 'Tellurium', 'Tb': 'Terbium', 'Sn': 'Tin', 'W': 'Tungsten', 'V': 'Vanadium', 'Y': 'Yttrium', 'Zn': 'Zinc', 'Zr': 'Zirconium'}
names.update(C='Carbon',Ce='Cerium',La='Lanthanum',Mg='Magnesium',Ti='Titanium',Sc='Scandium',Pt='Platinum',Ir='Iridium')
mi_names={m:names[m] for m in M}
parts=pd.read_csv(R/'input/road_vehicle_extension/bus_BEV_selected_materials.csv')
components=pd.read_csv(R/'output/vehicle_completion_v4/component_inventory.csv')
fcvmat=pd.read_csv(R/'output/vehicle_completion_v4/FCV_materials_NOT_elements.csv')
rr=pd.read_excel(pen/'Prod&Demand_Other_Sectors.xlsx',sheet_name='Recovery_Rates',index_col=0).RR_Reserve.reindex([names[m] for m in M]).fillna(1.).to_numpy(float)
P0=pd.read_csv(W/'penelope_constraints2050_20261111/production_original_formula.csv',index_col=0).reindex(M)['2020'].to_numpy(float)
extra_supply=pd.read_csv(R/'output/extra8_scope/supply_scope_candidates.csv').set_index('mineral')
for _m in extra_supply.index:
 P0[J[_m]]=float((extra_supply.loc[_m,'low_t']+extra_supply.loc[_m,'high_t'])/2)
rr0=pd.read_excel(book,sheet_name='Recycling_2020_Rates',index_col=0).Initial_Recycling_Rate
rre=pd.read_excel(book,sheet_name='Recycling_Evolution',index_col=0)
# Missing recycling rates are explicit working assumptions, not claims of measured world values.
def recycle_rates():
 out=np.empty((N,K));records=[]
 bulk={'C':.2,'Ce':.15,'La':.15,'Mg':.5,'Ti':.4,'Sc':0.,'Pt':.8,'Ir':.8,'Al':.5,'Fe':.7,'Pb':.6,'Zn':.4,'Sn':.4,'Cr':.4,'Mn':.3,'Mo':.4,'W':.4,'Ni':.4}
 for k,m in enumerate(M):
  name=names[m];initial=float(rr0.get(name,bulk.get(m,.2)));e=rre[(rre.index==name)&rre.SSPs.eq('SSP2')]
  pts={2020:initial,2050:initial};kind='Pene initial' if name in rr0.index else 'analyst assumption'
  if len(e)==1:
   for year in [2028,2032,2050]:pts[year]=float(e.iloc[0][year if year in e.columns else str(year)])
  out[:,k]=np.interp(Y,sorted(pts),[pts[t] for t in sorted(pts)])
  records.append(dict(mineral=m,rate2020=initial,rate2050=float(out[30,k]),source=kind,future='Pene SSP2 where reported; otherwise constant; hold2050 to2100'))
 return out,pd.DataFrame(records)
RATES,RATE_AUDIT=recycle_rates()
def vec(d):return np.array([float(d.get(m,0.)) for m in M])
def matrix(frame,col):return frame.pivot(index='year',columns='mineral',values=col).reindex(index=Y,columns=M).to_numpy(float)
def delayed_retirement(flow,life,legacy):
 """Uniform-age initial stock: historical annual manufacturing=legacy*2020 flow."""
 out=np.zeros_like(flow)
 for i in range(N):out[i]=flow[i-life] if i>=life else legacy*flow[0]
 return out

def _compute_pack(cls,pt,year,c):
 y=min(2100,max(2020,int(year)))
 if cls=='LDV' and pt in ['BEV','PHV']:
  w=cs[cs.year.eq(y)].set_index('Battery_type').share
  kwh=62.5 if pt=='BEV' else 21.8
  v=vec({m:kwh*sum(float(weight)*float(bmi.loc[names[m],chem]) for chem,weight in w.items())/1000 if names[m] in bmi.index else 0. for m in M})
  v[J['Li']]*=c['li_factor'];v[J['C']]=kwh*1.0;return v
 if cls=='LDV' and pt=='HEV':
  g=components[components.case.eq('HEV4_sedan_teardown')&components.scope.str.startswith('vehicle.traction_battery')&components.mineral.isin(M)]
  return vec(g.groupby('mineral').quantified_kg_per_vehicle.sum(min_count=1).fillna(0).to_dict())
 if cls in ['TRUCK_SMALL','TRUCK_LARGE'] and pt in ['HEV','BEV','FCV']:
  cl='C6' if cls=='TRUCK_SMALL' else c['large'];d=veh.ANL['classes'][cl];r=d[c['chem']]
  kg=(d['battery_energy_kWh'] if pt=='BEV' else d['battery_power_kW'][pt])*1000/r['specific'][pt]
  vals=veh.battery_recipe(kg,r['recipe'][pt],c['chem'],1.)
  f=.1 if pt=='BEV' else (.7 if cl=='C6' or (pt=='HEV' and c['chem']=='NMC811') else .6)
  vals['Fe']=kg*f/100*.9786;return vec(vals)
 if cls=='BUS' and pt=='BEV':
  r=veh.ANL['classes']['C6'][c['chem']];kg=395*1000/r['specific']['BEV']
  return vec(veh.battery_recipe(kg,r['recipe']['BEV'],c['chem'],1.))
 if cls=='BUS' and pt in ['HEV','FCV']:
  # High-power NMC111 surrogate, separate auxiliary battery belongs to the body side.
  kg=c['bus_fcv_pack_kWh']*1000/c['bus_fcv_pack_Whkg']
  return vec(veh.battery_recipe(kg,[19,18,18,1,10],'NMC111',1.))
 return np.zeros(K)

_PACK_CACHE={}
def pack(cls,pt,year,c):
 key=(cls,pt,min(2100,max(2020,int(year))),c['chem'],c['large'],c['li_factor'],c['bus_fcv_pack_kWh'],c['bus_fcv_pack_Whkg'])
 if key not in _PACK_CACHE:_PACK_CACHE[key]=_compute_pack(cls,pt,year,c)
 return _PACK_CACHE[key]

def bus_additions(pt,c):
 selected=parts if pt in ['BEV','FCV','HEV'] else parts[parts.scope.isin(['body','chassis'])]
 # F already has body/chassis; transfer BEV drive/aux/gearbox exactly once for FCV/HEV.
 b=veh.bus_inventory(pt,dict(veh.PROFILE if hasattr(veh,'PROFILE') else next(p for p in veh.CASE_PROFILES if p['case']=='F_E_plus_steel_Fe_proxy')),parts)
 vals={}
 if pt in ['FCV','HEV']:
  full=veh.bus_inventory('BEV',dict(next(p for p in veh.CASE_PROFILES if p['case']=='F_E_plus_steel_Fe_proxy')),parts)
  # Full BEV minus its traction pack leaves a common electric body/drive surrogate.
  pc=pack('BUS','BEV',2020,dict(BASE)).copy();pc[J['C']]=0. # legacy bus inventory had no graphite; all old buses are replaced below
  vals={m:full.get(m,0)-pc[k]-b.get(m,0) for k,m in enumerate(M)}
  if min(v for m,v in vals.items() if m!='Pt') < -1e-7:raise ValueError(('Bus surrogate ownership overlap',[(m,v) for m,v in vals.items() if v < -1e-7]))
 if pt in ['BEV','FCV','HEV']:
  magnet=float(selected.loc[selected.material.eq('Nd_Dy_Fe_B_unsplit'),'kg_per_vehicle'].sum())
  for m,f in {'Nd':c['magnet_Nd'],'Dy':c['magnet_Dy'],'B':.01,'Fe':1-c['magnet_Nd']-c['magnet_Dy']-.01}.items():vals[m]=vals.get(m,0)+magnet*f
  st=float(selected.loc[selected.material.eq('Stainless'),'kg_per_vehicle'].sum())
  for m,f in {'Fe':.74,'Cr':.18,'Ni':.08}.items():vals[m]=vals.get(m,0)+st*f
 if pt in ['FCV','HEV']:
  # Passenger stack+BOP known elements scaled by stack output; only FCV has a stack.
  if pt=='FCV':
   g=components[components.case.eq('FCV_sedan_300_Pt_SFA2019_30g_transfer')&components.scope.eq('vehicle.powertrain.fuel_cell_stack_BOP')&components.mineral.isin(M)]
   for m,v in g.groupby('mineral').quantified_kg_per_vehicle.sum(min_count=1).fillna(0).items():vals[m]=vals.get(m,0)+v*70/114
 # Resolve previously unassigned Cu+brass pools; no second addition of known Cu.
 brass=float(selected.loc[selected.material.isin(['Cu_Brass_unsplit','Brass']),'kg_per_vehicle'].sum())
 vals['Cu']=vals.get('Cu',0)+brass*c['brass_Cu'];vals['Zn']=vals.get('Zn',0)+brass*(1-c['brass_Cu'])
 return vec(vals)

def _compute_vehicle_vectors(c):
 profile=dict(next(p for p in veh.CASE_PROFILES if p['case']=='F_E_plus_steel_Fe_proxy'),graphite_fraction=1.,chem=c['chem'],large=c['large'])
 vectors={};bodies={};flags=[]
 for cls in ['LDV','BUS','TRUCK_SMALL','TRUCK_LARGE']:
  for pt in ['ICE','HEV','PHV','BEV','FCV']:
   life=12 if cls=='LDV' else 15
   vs=[];bs=[]
   for y in Y:
    whole=_INV_LOOKUP.get((cls,pt,int(y)),np.zeros(K)).copy()
    if cls=='LDV' and pt in ['BEV','PHV']:
     whole[J['Li']]*=c['li_factor'];whole[J['C']]=pack(cls,pt,y,c)[J['C']]
    if cls.startswith('TRUCK') and pt in ['ICE','HEV','BEV','FCV']:
     cl='C6' if cls=='TRUCK_SMALL' else c['large'];whole=vec(veh.truck_inventory(cl,pt,profile)[0]);d=veh.ANL['classes'][cl];i=veh.ANL['powertrains'].index(pt)
     kg=(sum(d['fixed_component_lb'])+sum(d['variable_component_lb'][i]))*veh.LB
     pool=kg*d['Cu_brass_pct'][i]/100;whole[J['Cu']]+=pool*c['brass_Cu'];whole[J['Zn']]+=pool*(1-c['brass_Cu'])
    if cls=='BUS' and pt in ['ICE','HEV','BEV','FCV']:
     whole+=bus_additions(pt,c)
     if pt=='BEV':
      whole+=pack(cls,pt,y,c)-pack(cls,pt,y,BASE);whole[J['C']]=pack(cls,pt,y,c)[J['C']]
     elif pt in ['HEV','FCV']:whole+=pack(cls,pt,y,c)
    battery=pack(cls,pt,y,c);body=whole-battery
    if body.min() < -1e-6:raise ValueError(('Battery exceeds whole vehicle',cls,pt,y,M[body.argmin()],body.min()))
    vs.append(whole);bs.append(np.maximum(body,0))
   vectors[cls,pt]=np.array(vs);bodies[cls,pt]=np.array(bs)
 return vectors,bodies

_INV_LOOKUP={(cl,pt,int(y)):vec(g.set_index('mineral').known_kg_per_vehicle.fillna(0).to_dict()) for (cl,pt,y),g in inv.groupby(['vehicle_class','powertrain','year'])}
_VECTOR_CACHE={}
def vehicle_vectors(c):
 key=tuple(c[k] for k in ['chem','large','li_factor','bus_fcv_pack_kWh','bus_fcv_pack_Whkg','brass_Cu','magnet_Nd','magnet_Dy'])
 if key not in _VECTOR_CACHE:_VECTOR_CACHE[key]=_compute_vehicle_vectors(c)
 return _VECTOR_CACHE[key]

_VEHICLE_INITIAL_STOCK={}
def vehicle_flows(sc,c):
 whole,body=vehicle_vectors(c);gross=np.zeros((N,K));retired=np.zeros_like(gross);pack_extra=np.zeros_like(gross)
 initial_stock=np.zeros(K)
 sales=acts[acts.Sc.eq(sc)].set_index(['year','vehicle_class','powertrain']).new_vehicles_year
 for key in whole:
  cls,pt=key;life=12 if cls=='LDV' else 15
  def count(v):return float(sales.get((2020 if v<2020 else v,cls,pt),0))*(c['legacy'] if v<2020 else 1.)
  for vintage in range(2020-life,2101):
   n=count(vintage)
   if not n:continue
   vi=max(0,vintage-2020);b=body[key][vi]
   if vintage>=2020:gross[vintage-2020]+=n*b/1000
   death=vintage+life
   if vintage<2020<=death:initial_stock+=n*b/1000
   if 2020<=death<=2100:retired[death-2020]+=n*b/1000
   initialpack=pack(cls,pt,vintage,c)
   if not initialpack.any():continue
   for installed in range(vintage,death,c['battery_life']):
    # Keep the battery system's capacity fixed; chemistry follows installation-year reference.
    bp=pack(cls,pt,installed,c)
    if 2020<=installed<=2100:
     gross[installed-2020]+=n*bp/1000
     if installed>vintage:pack_extra[installed-2020]+=n*bp/1000
    end=min(installed+c['battery_life'],death)
    if installed<2020<=end:initial_stock+=n*bp/1000
    if 2020<=end<=2100:retired[end-2020]+=n*bp/1000
 _VEHICLE_INITIAL_STOCK[c['name'],sc]=initial_stock
 return gross,retired,pack_extra

def grid(sc,c):
 t=old[old.Sc.eq(sc)];cu=matrix(t,'grid_CuAl_t_year')[:,J['Cu']];al=matrix(t,'grid_CuAl_t_year')[:,J['Al']]
 out=np.zeros((N,K));out[:,J['Cu']]=cu;out[:,J['Al']]=al
 transformer=cu*c['grid_transformer_Cu']/47.5 # t Cu/unit, midpoint of source45–50t
 sea=cu*c['grid_lead_cable_Cu']/27. # cable km with source27tCu/km
 land=cu*(1-c['grid_transformer_Cu']-c['grid_lead_cable_Cu'])/27.
 hv=al*c['grid_HV_Al']/5. # source5tAl/route-km
 remainder=al-hv*5-land*3
 if remainder.min() < -1e-6:raise ValueError('Grid Cu/Al design allocation infeasible')
 galv=hv*97+sea*18
 out[:,J['Zn']]=galv*.005
 out[:,J['Fe']]=galv*.995*.9786+transformer*(130*.97+50*.9786)
 out[:,J['Si']]=transformer*130*.03
 out[:,J['Pb']]=sea*11
 # The remaining Al is an Al land-cable surrogate (16t/km); no added known32 components.
 assert np.allclose(land*27+sea*27+transformer*47.5,cu)
 assert np.allclose(hv*5+land*3+remainder,al)
 return out

def nonvehicle(sc,c):
 flows={};ret=[]
 for tech,g in pa[pa.Sc.eq(sc)].groupby('technology'):
  coeff=co[co.sector.eq('power')&co.technology.eq(tech)].set_index('mineral').intensity.reindex(M).to_numpy()
  rate=g.set_index('year').addition_GW_year.reindex(Y).to_numpy()
  if tech=='SolarPV':
   coeff=(pv.loc['c-Si_Cu'].to_numpy() if c['pv_mix']=='cSi_Cu' else coeff)*c['pv_factor']
  if tech.startswith('CCS_'):coeff=coeff*c['ccs_factor']
  f=rate[:,None]*coeff[None,:];flows['power:'+tech]=f
 storecoef=co[co.sector.eq('stationary_battery')].set_index('mineral').intensity.reindex(M).to_numpy().copy()*c['storage_hours']/12
 for m in ['Li','Co','Mn','Ni']:storecoef[J[m]]*=1-c['vrfb_share']
 # Two V atoms (both half-cells) per transferred electron. Parameters are electrochemical design assumptions.
 vkg_kWh=2*.0509415*3.6e6/(96485.33212*1.26*.8*.85)
 storecoef[J['V']]+=c['storage_hours']*1000*c['vrfb_share']*vkg_kWh
 flows['stationary_battery']=ba[ba.Sc.eq(sc)].set_index('year').addition_GW_year.reindex(Y).to_numpy()[:,None]*storecoef
 hco=co[co.sector.eq('hydrogen')].set_index('mineral').intensity.reindex(M).to_numpy()
 flows['hydrogen']=ha[ha.Sc.eq(sc)].set_index('year').addition_GW_year.reindex(Y).to_numpy()[:,None]*hco
 flows['grid']=grid(sc,c)
 for name,f in flows.items():
  life=30 if name.startswith('power:') else {'stationary_battery':10,'hydrogen':20,'grid':40}[name]
  ret.append(delayed_retirement(f,life,c['legacy']))
 agg={'power':sum(f for k,f in flows.items() if k.startswith('power:')),'stationary_battery':flows['stationary_battery'],'hydrogen':flows['hydrogen'],'grid':flows['grid']}
 stock0=sum((30 if name.startswith('power:') else {'stationary_battery':10,'hydrogen':20,'grid':40}[name])*c['legacy']*f[0] for name,f in flows.items())
 return agg,sum(ret),stock0

