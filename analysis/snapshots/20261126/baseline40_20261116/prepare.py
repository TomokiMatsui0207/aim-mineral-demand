from pathlib import Path
P=Path(__file__).parent
s=Path('/workspace/scenario32_20261111/calculate.py').read_text()
s=s.replace("M=['Al'", "M=['Al'",1)
a=s.index("M=['Al'");b=s.index(';K=len(M)',a)
s=s[:a]+"M='Ag Al B C Cd Ce Co Cr Cu Dy Fe Ga Ge Hf In Ir La Li Mg Mn Mo Nb Nd Ni Pb Pr Pt Sc Se Si Sn Ta Tb Te Ti V W Y Zn Zr'.split()"+s[b:]
s=s.replace("mi_names={m:names[m] for m in M}","names.update(C='Carbon',Ce='Cerium',La='Lanthanum',Mg='Magnesium',Ti='Titanium',Sc='Scandium',Pt='Platinum',Ir='Iridium')\nmi_names={m:names[m] for m in M}")
s=s.replace(".loc[[names[m] for m in M],'RR_Reserve']", ".RR_Reserve.reindex([names[m] for m in M]).fillna(1.)")
s=s.replace(".loc[M,'2020'].to_numpy(float)", ".reindex(M)['2020'].to_numpy(float)\nextra_supply=pd.read_csv(R/'output/extra8_scope/supply_scope_candidates.csv').set_index('mineral')\nfor _m in extra_supply.index:\n P0[J[_m]]=float((extra_supply.loc[_m,'low_t']+extra_supply.loc[_m,'high_t'])/2)")
s=s.replace("bulk={'Al':.5", "bulk={'C':.2,'Ce':.15,'La':.15,'Mg':.5,'Ti':.4,'Sc':0.,'Pt':.8,'Ir':.8,'Al':.5")
s=s.replace("graphite_fraction=0.","graphite_fraction=1.") # profile is overridden below as well
s=s.replace("dict(next(p for p in veh.CASE_PROFILES if p['case']=='F_E_plus_steel_Fe_proxy'),chem=", "dict(next(p for p in veh.CASE_PROFILES if p['case']=='F_E_plus_steel_Fe_proxy'),graphite_fraction=1.,chem=")
s=s.replace("veh.battery_recipe(kg,r['recipe'][pt],c['chem'],0)","veh.battery_recipe(kg,r['recipe'][pt],c['chem'],1.)")
s=s.replace("veh.battery_recipe(kg,r['recipe']['BEV'],c['chem'],0)","veh.battery_recipe(kg,r['recipe']['BEV'],c['chem'],1.)")
s=s.replace("veh.battery_recipe(kg,[19,18,18,1,10],'NMC111',0)","veh.battery_recipe(kg,[19,18,18,1,10],'NMC111',1.)")
# LDV tables use Carbon where present; no fictitious graphite replacement for unavailable fields.
s=s.replace("c['chem'],0)","c['chem'],1.)")
# Only expose definitions; new runner supplies output and provenance.
s=s[:s.index('def calculate():')]
(P/'accounts40.py').write_text(s)
b=Path('/workspace/bus32_completion_20261111/calculate.py').read_text()
b=b.replace("'/workspace/scenario32_20261111/calculate.py'",repr(str(P/'accounts40.py')))
b=b.replace("Path(__file__).parent","Path('/workspace/bus32_completion_20261111')",1)
b=b.replace("if n.startswith('lithium hexafluorophosphate'):","if n.startswith(('anode, graphite','graphite')):return mix({'C':1.}),'graphite_element_proxy'\n if n.startswith('platinum'):return mix({'Pt':1.}),'platinum_element_input'\n if n.startswith('titanium dioxide'):return formula({'Ti':1,'O':2}),'titanium_dioxide_stoichiometry'\n if n.startswith('magnesium'):return mix({'Mg':1.}),'magnesium_metal_proxy'\n if n.startswith('lithium hexafluorophosphate'):")
b=b[:b.index('def run():')]
(P/'bus40.py').write_text(b)
