from pathlib import Path
import pandas as pd
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
P=Path(__file__).parent
src=Path('/workspace/results_time_comparison_20261126')
d=pd.read_csv(src/'comparison40_data.csv')
s=d[(d.Scenario=='300C')&(d.End==2100)].set_index('Mineral')
items=[
('Li','Vehicles_t','車両 96％','車載リチウムイオン電池の材料','電池容量［kWh/台］×鉱物原単位［kg/kWh］×導入台数。採用した電池構成では車両の寄与が大きい。','LFP電池もLiを使う。車両96％は本計算の結果であり、実績の用途比率ではない。','IEA (2024), Batteries and Secure Energy Transitions','https://www.iea.org/reports/batteries-and-secure-energy-transitions/executive-summary'),
('Co','Vehicles_t','車両 82％','NMC・NCA系電池の正極材料','車両の電池容量と、Coを含む電池の採用割合が需要を決める。','LFP電池はCoを使わない。将来の電池構成を変えると、車両のCo需要も変わる。','IEA (2024), Batteries and Secure Energy Transitions','https://www.iea.org/reports/batteries-and-secure-energy-transitions/executive-summary'),
('Ir','Hydrogen_t','水素製造 87％','PEM水電解の陽極触媒','水電解設備の導入量×方式別鉱物原単位。本計算ではWeiの構成比に基づきPEM約46.6％を採用。','すべての水素製造でIrを使うわけではない。PEM割合・触媒使用量の将来低減を固定した影響がある。','US DOE, Technical Targets for PEM Electrolysis; Wei et al. (2025), 補足S11','https://www.energy.gov/cmei/fuels/technical-targets-proton-exchange-membrane-electrolysis'),
('Cu','Other_t','その他 52％・車両 26％','配線・モーター・電力設備などの導電材料','設備別需要に加え、送配電網とその他経済部門にも計上。送配電網10％、発電9％で複数部門に分散。','「送配電網が最大」とは言えない。その他52％の内訳は用途別に直接計算していない。','IEA (2021), The Role of Critical Minerals in Clean Energy Transitions','https://www.iea.org/files/ffd2a83b-8c30-4e9d-980a-52b6d9a86fdc/TheRoleofCriticalMineralsinCleanEnergyTransitions.pdf'),
('Se','Other_t','その他 93％','冶金・ガラス・農業などにも使用','その他経済部門は基準年供給から明示部門需要等を差し引き、将来へ延長。用途別の製造量は積み上げていない。','USGSの2024年用途は冶金40％、農業等20％、ガラス20％。非エネルギー用途の裏付けだが、将来93％の検証ではない。','USGS (2025), Mineral Commodity Summaries, Selenium','https://pubs.usgs.gov/periodicals/mcs2025/mcs2025.pdf')]
def text(sl,x,y,w,h,t,n=18,b=False,c='20313E'):
 sh=sl.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));tf=sh.text_frame;tf.word_wrap=True
 for i,line in enumerate(t.split('\n')):
  p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=line;p.font.name='Yu Gothic';p.font.size=Pt(n);p.font.bold=b;p.font.color.rgb=RGBColor.from_string(c)
 return sh
r=Presentation(src/'results_time_comparison_main3_appendix4.pptx')
# Add two evidence slides, then place after the sector chart.
for subset,title in [(items[:3],'部門別需要の理由①｜Li・Coは車載電池、IrはPEM水電解'),(items[3:],'部門別需要の理由②｜Cuは複数用途、Seはその他部門')]:
 sl=r.slides.add_slide(r.slide_layouts[6]);text(sl,.3,.18,12.7,.65,title,25,True)
 n=len(subset);w=(12.73-.22*(n-1))/n
 for j,(el,col,share,use,calc,note,cite,url) in enumerate(subset):
  x=.3+j*(w+.22)
  text(sl,x,1.02,w,.5,el+'｜'+share,22,True,'186B9C')
  text(sl,x,1.65,w,.72,use,20,True)
  text(sl,x,2.55,w,1.7,'計算で多くなる理由\n'+calc,18)
  text(sl,x,4.34,w,1.6,'解釈上の注意\n'+note,17,False,'765124')
  text(sl,x,6.15,w,.8,cite,11)
 sl.notes_slide.notes_text_frame.text='対象：300C、2020–2100累積。割合はリサイクル控除前の製造需要Product_tに対する部門列の比率。外部資料は材料用途を裏付けるもので、本計算の将来部門比率を実証するものではない。\n'+'\n\n'.join(el+'：'+use+'\n'+calc+'\n'+note+'\n'+cite+'\n'+url for el,col,share,use,calc,note,cite,url in subset)
 text(sl,.3,7.05,12.7,.25,'割合：本分析、300C・2020–2100累積、リサイクル控除前。外部文献は用途の根拠。',11)
ids=r.slides._sldIdLst
for pos,node in enumerate(list(ids)[-2:],3):
 ids.remove(node);ids.insert(pos,node)
r.save(P/'results_with_sector_evidence.pptx')
# Independent two-slide file for easy insertion.
b=Presentation(P/'results_with_sector_evidence.pptx')
for idx in reversed([0,1,2,5,6,7,8]):
 node=b.slides._sldIdLst[idx];b.part.drop_rel(node.rId);b.slides._sldIdLst.remove(node)
b.save(P/'sector_evidence_2slides.pptx')
rows=[]
for el,col,share,use,calc,note,cite,url in items:
 rows.append(dict(Mineral=el,Scenario='300C',Period='2020–2100',Dominant_sector=col,Share_percent=s.loc[el,col]/s.loc[el,'Product_t']*100,Material_use=use,Calculation_reason=calc,Limitation=note,Reference=cite,URL=url))
with pd.ExcelWriter(P/'sector_evidence.xlsx') as out:
 pd.DataFrame(rows).to_excel(out,sheet_name='Evidence',index=False)
 q=s.loc[[i[0] for i in items],['Power_t','Storage_t','Vehicles_t','Grid_t','Hydrogen_t','Other_t']].div(s.loc[[i[0] for i in items],'Product_t'],axis=0)*100
 q.to_excel(out,sheet_name='Sector_percent')
for path,count in [(P/'results_with_sector_evidence.pptx',9),(P/'sector_evidence_2slides.pptx',2)]:
 z=Presentation(path);assert len(z.slides)==count
 for sl in z.slides:
  for sh in sl.shapes:assert sh.left>=0 and sh.top>=0 and sh.left+sh.width<=z.slide_width+100 and sh.top+sh.height<=z.slide_height+100
 print(path.name,path.stat().st_size,len(z.slides))
print(q.round(2).to_string())
