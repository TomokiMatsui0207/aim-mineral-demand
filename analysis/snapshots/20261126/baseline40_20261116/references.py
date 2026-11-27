from pathlib import Path
import pandas as pd,numpy as np
P=Path(__file__).parent;R=Path('/workspace/mineral2100')
new=pd.read_csv(R/'reserve40_complete_20261111/40鉱物_埋蔵量と推計参照値.csv').set_index('mineral')
wei=pd.read_csv(R/'wei_style_reserves_20261110/40鉱物_Wei方式の埋蔵量参照値.csv').set_index('mineral')
old=pd.read_excel('/workspace/scenario32_20261111/scenario32_results.xlsx',sheet_name='埋蔵量等の参照候補').set_index('鉱物')
M=list(new.index);rows=[]
for m in M:
 nr=new.loc[m];wr=wei.loc[m]
 pr=old.loc[m,'Penelope_Reserves_t'] if m in old.index else np.nan
 ps=old.loc[m,'Penelope_Resources_t'] if m in old.index else np.nan
 reserve=float(pr) if pd.notna(pr) else float(nr.comparison_reference_t_element)
 rb='Penelope_provided' if pd.notna(pr) else str(nr.reference_class)
 rs='Bieuville provided: Prod&Demand_Other_Sectors.xlsx / Reserves_Resources' if pd.notna(pr) else str(nr.source_url)
 resource=ps;basis='Penelope_provided';rsource='Bieuville provided: Prod&Demand_Other_Sectors.xlsx / Reserves_Resources'
 if pd.isna(resource) and pd.notna(wr.resources_t_element):resource=float(wr.resources_t_element);basis='literature_or_USGS_resource';rsource=str(wr.resources_source)
 if m=='C':resource=8e8;basis='USGS_lower_bound_natural_graphite';rsource='https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-graphite.pdf'
 if m=='Sc':resource=5e5;basis='unclassified_literature_estimate_PROXY';rsource='https://geophys.univ.kiev.ua/docs/library/2023_Strategic%20minerals%20of%20Ukraine%20and%20their%20investment%20attractiveness.pdf'
 # A missing total is not fabricated: use the adopted reserve reference as a numerical lower-bound proxy.
 resource_total=resource
 if pd.isna(resource):resource=reserve;basis='reserve_reference_as_resource_lower_bound_PROXY';rsource=rs
 conditional=m in ['C','Ge','Hf','Mg','Sc','Si','Ta'] or 'proxy' in rb.lower() or '公表済み国別' in rb
 note=str(nr.scope) if pd.isna(pr) or m in ['C','Mg','Sc'] else 'Pénélope提供値を継承。最終論文補足表との全数値一致は未照合。'
 if basis.endswith('PROXY'):note+=' 資源総量の公表値ではない。参照用の採用値。'
 rows.append(dict(Mineral=m,Reserve_reference_t=reserve,Reserve_class=rb,Reserve_source=rs,Resource_reference_t=float(resource),Resource_reported_t=resource_total,Resource_class=basis,Resource_source=rsource,Reserve_scope_conditional=bool(conditional),Scope_note=note))
d=pd.DataFrame(rows);assert len(d)==40 and d[['Reserve_reference_t','Resource_reference_t']].notna().all().all()
d.to_csv(P/'reserves_resources40.csv',index=False)
notes=[
('埋蔵量 Reserves','評価時点で経済的に採掘・生産可能と判断された部分。価格・技術・評価により変動する。年間生産量ではない。','https://pubs.usgs.gov/periodicals/mcs2026/mcs2026.pdf'),
('資源量 Resources','現在または将来に経済的採掘の可能性がある濃集。既知・推定等の区分は原典に従う。','https://pubs.usgs.gov/periodicals/mcs2026/mcs2026.pdf'),
('含有量 Contained element','鉱石・化合物等に含まれる対象元素の質量。可採量・回収可能な製品量と同一ではない。','USGS Appendix C; source-specific'),
('資源量と埋蔵量','同じ区分体系の資源量には埋蔵量が含まれる。両者を足さない。異なる年代・地域の表同士では単純な大小関係を保証しない。','https://www.ga.gov.au/aimr2025/appendices'),
('採用参照値','不足分には文献値、国限定値、随伴含有量等の代理を採用。値が一つに決まっていても正式な世界埋蔵量・資源量へ分類変更しない。','this study, adopted-value rule'),
('資源総量欠損の処理','既往数値がない場合は、埋蔵量参照を資源側の下限代理として使用。資源の増分を根拠なく足さない。Resource_reported_tは空欄のまま保持。','subset/lower-bound assumption; not a new geological estimate'),
('黒鉛の物質範囲','需要・供給は天然＋合成黒鉛。地下資源の参照値は天然黒鉛のみ。総黒鉛需要との直接の不足判定は行わない。','USGS graphite definition; synthetic is manufactured'),
('用途限定の注意','Mgはマグネサイト由来の参照、Siは金属Si用石英限定、Scは国限定埋蔵量等。これらを全世界・全供給経路の上限と扱わない。','see scope columns'),
('不足評価','本成果物は需要と参照量をそろえる段階。物質範囲・地域・回収係数が整合しない行から確定的な枯渇年・不足判定を作らない。','this study')]
pd.DataFrame(notes,columns=['Term','Definition','Source']).to_csv(P/'reference_definitions.csv',index=False)
print('Reference totals',len(d),'resource bounds',d.Resource_class.value_counts().to_dict())
