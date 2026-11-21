from pathlib import Path
from html import escape
import json
import xml.etree.ElementTree as E

OUT = Path(__file__).parent
nodes = []
edges = []
def node(id, kind, x, y, w, h, lines):
    nodes.append(dict(id=id,kind=kind,x=x,y=y,w=w,h=h,lines=lines))
def action(id,x,y,lines,w=320,h=64): node(id,'action',x,y,w,h,lines)
def diamond(id,x,y,lines): node(id,'diamond',x,y,130,76,lines)
def edge(source,target,points,label='',labelpos=None,dashed=False):
    edges.append(dict(source=source,target=target,points=points,label=label,labelpos=labelpos,dashed=dashed))
node('start','start',198,100,24,24,[])
action('access',80,185,['Truy cập','“Nhu cầu nguyên liệu”'],260)
action('list',490,240,['Hiển thị danh sách','các lần dự báo đã lưu'])
action('select',80,320,['Chọn lần dự báo'],260)
action('check_forecast',490,420,['Kiểm tra kết quả dự báo'])
diamond('forecast_ok',585,510,['Kết quả dự báo','hợp lệ?'])
action('forecast_error',905,516,['Thông báo lỗi'],250)
action('get',490,630,['Lấy kết quả dự báo','và công thức/BOM'])
action('check_bom',490,730,['Kiểm tra BOM, khối lượng,','hệ số thu hồi và tỷ lệ phối trộn'],320,76)
diamond('bom_ok',585,840,['Dữ liệu BOM','hợp lệ?'])
action('bom_error',905,840,['Hiển thị sản phẩm cần kiểm tra,','yêu cầu điều chỉnh'],250,76)
node('bom_end','end',1015,950,30,30,[])
action('convert',490,960,['Quy đổi sang kg và tổng hợp','nhu cầu theo nguyên liệu'])
action('inventory',490,1060,['Lấy và kiểm tra','dữ liệu tồn kho'])
diamond('inventory_ok',585,1160,['Dữ liệu tồn kho','hợp lệ?'])
action('inventory_error',905,1160,['Hiển thị nguyên liệu','cần kiểm tra'],250)
node('inventory_end','end',1015,1260,30,30,[])
action('calculate',490,1280,['Tính lượng thiếu và lượng cần mua','theo tồn khả dụng, tồn an toàn,','hàng đang về và tồn tối đa'],320,90)
action('table',490,1410,['Hiển thị bảng','nhu cầu nguyên liệu'])
node('note','note',905,1397,275,90,['Cần mua > 0: Cần nhập','Cần mua = 0: Bình thường'])
action('view',80,1500,['Xem kết quả'],260)
diamond('choice',145,1600,['Lựa chọn của','người dùng?'])
action('supplier_click',70,1730,['Chọn “Xem nhà cung cấp”','tại dòng có lượng cần mua > 0'],280,76)
action('open',490,1815,['Mở Gợi ý nhà cung cấp; truyền','mã lần dự báo, nguyên liệu','và lượng cần mua'],320,90)
node('view_end','end',195,1950,30,30,[])
node('open_end','end',635,1950,30,30,[])
edge('start','access',[(210,124),(210,160)])
edge('access','list',[(340,217),(650,217),(650,240)])
edge('list','select',[(650,304),(650,312),(380,312),(380,352),(340,352)])
edge('select','check_forecast',[(210,384),(210,452),(490,452)])
edge('check_forecast','forecast_ok',[(650,484),(650,510)])
edge('forecast_ok','forecast_error',[(715,548),(905,548)],'[Không hợp lệ]',(810,535))
edge('forecast_error','select',[(1030,516),(1030,352),(340,352)])
edge('forecast_ok','get',[(650,586),(650,630)],'[Hợp lệ]',(700,611))
edge('get','check_bom',[(650,694),(650,730)])
edge('check_bom','bom_ok',[(650,806),(650,840)])
edge('bom_ok','bom_error',[(715,878),(905,878)],'[Không hợp lệ]',(810,864))
edge('bom_error','bom_end',[(1030,916),(1030,950)])
edge('bom_ok','convert',[(650,916),(650,960)],'[Hợp lệ]',(700,942))
edge('convert','inventory',[(650,1024),(650,1060)])
edge('inventory','inventory_ok',[(650,1124),(650,1160)])
edge('inventory_ok','inventory_error',[(715,1198),(905,1198)],'[Không hợp lệ]',(810,1184))
edge('inventory_error','inventory_end',[(1030,1224),(1030,1260)])
edge('inventory_ok','calculate',[(650,1236),(650,1280)],'[Hợp lệ]',(700,1262))
edge('calculate','table',[(650,1370),(650,1410)])
edge('table','note',[(810,1442),(905,1442)],dashed=True)
edge('table','view',[(650,1474),(650,1490),(380,1490),(380,1532),(340,1532)])
edge('view','choice',[(210,1564),(210,1600)])
edge('choice','view_end',[(145,1638),(40,1638),(40,1965),(195,1965)],'[Chỉ xem kết quả]',(110,1665))
edge('choice','supplier_click',[(210,1676),(210,1730)],'[Xem nhà cung cấp]',(300,1705))
edge('supplier_click','open',[(350,1768),(650,1768),(650,1815)])
edge('open','open_end',[(650,1905),(650,1950)])

svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="2020" viewBox="0 0 1240 2020">',
 '<title>Xem nhu cầu nguyên liệu từ kết quả dự báo</title>',
 '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="black"/></marker></defs>',
 '<rect width="1240" height="2020" fill="white"/>',
 '<g font-family="Arial, sans-serif" fill="black" font-size="18">',
 '<text x="620" y="32" text-anchor="middle" font-size="25" font-weight="bold">Xem nhu cầu nguyên liệu từ kết quả dự báo</text>',
 '<rect x="20" y="65" width="1200" height="1940" fill="white" stroke="black" stroke-width="2"/>',
 '<path d="M400 65V2005 M20 125H1220" fill="none" stroke="black" stroke-width="2"/>',
 '<text x="210" y="103" text-anchor="middle" font-size="23" font-weight="bold">Người dùng</text>',
 '<text x="810" y="103" text-anchor="middle" font-size="23" font-weight="bold">Hệ thống</text>']
# Start node sits below the lane heading.
nodes[0]['y']=135
edges[0]['points']=[(210,159),(210,185)]
for e in edges:
 p=' '.join(('M' if i==0 else 'L')+str(x)+' '+str(y) for i,(x,y) in enumerate(e['points']))
 svg.append(f'<path d="{p}" fill="none" stroke="black" stroke-width="1.8"'+(' stroke-dasharray="6 5"' if e['dashed'] else ' marker-end="url(#arrow)"')+'/>')
for n in nodes:
 x,y,w,h=n['x'],n['y'],n['w'],n['h']; kind=n['kind']
 if kind=='action': svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="13" fill="#DAE8FC" stroke="black" stroke-width="1.7"/>')
 elif kind=='diamond': svg.append(f'<polygon points="{x+w/2},{y} {x+w},{y+h/2} {x+w/2},{y+h} {x},{y+h/2}" fill="white" stroke="black" stroke-width="1.7"/>')
 elif kind in ['start','end']:
  if kind=='end': svg.append(f'<circle cx="{x+w/2}" cy="{y+h/2}" r="{w/2}" fill="white" stroke="black" stroke-width="1.7"/>')
  svg.append(f'<circle cx="{x+w/2}" cy="{y+h/2}" r="{w/2 if kind=="start" else w/2-5}" fill="black"/>')
 elif kind=='note': svg.append(f'<path d="M{x} {y}H{x+w-16}L{x+w} {y+16}V{y+h}H{x}Z M{x+w-16} {y}V{y+16}H{x+w}" fill="white" stroke="black" stroke-width="1.3"/>')
 for i,line in enumerate(n['lines']):
  yy=y+h/2+(i-(len(n['lines'])-1)/2)*23+6
  svg.append(f'<text x="{x+w/2}" y="{yy}" text-anchor="middle" font-size="{16 if kind=="diamond" else 18}">{escape(line)}</text>')
for e in edges:
 if e['label']:
  x,y=e['labelpos']; width=len(e['label'])*8.1+10
  svg.append(f'<rect x="{x-width/2}" y="{y-16}" width="{width}" height="22" fill="white"/><text x="{x}" y="{y}" text-anchor="middle" font-size="16">{escape(e["label"])}</text>')
svg.extend(['</g>','</svg>'])
svg_path=OUT/'Activity_Xem_nhu_cau_nguyen_lieu.svg'
svg_path.write_text('\n'.join(svg),encoding='utf-8')

model=E.Element('mxGraphModel',{'background':'#FFFFFF','adaptiveColors':'none','page':'1','pageWidth':'1240','pageHeight':'2020'})
root=E.SubElement(model,'root'); E.SubElement(root,'mxCell',id='0'); E.SubElement(root,'mxCell',id='1',parent='0')
def cell(id,value,style,x,y,w,h,parent='1'):
 c=E.SubElement(root,'mxCell',id=id,value=value,style=style,vertex='1',parent=parent)
 E.SubElement(c,'mxGeometry',x=str(x),y=str(y),width=str(w),height=str(h),attrib={'as':'geometry'})
base='html=1;fontFamily=Arial;fontColor=#000000;strokeColor=#000000;strokeWidth=1.7;whiteSpace=wrap;'
cell('title','Xem nhu cầu nguyên liệu từ kết quả dự báo',base+'text;strokeColor=none;fontSize=25;fontStyle=1;',20,5,1200,40)
for id,label,x,w in [('user','Người dùng',20,380),('system','Hệ thống',400,820)]:
 cell(id,label,base+'swimlane;horizontal=1;startSize=60;fillColor=#FFFFFF;swimlaneFillColor=#FFFFFF;fontSize=23;fontStyle=1;collapsible=0;pointerEvents=0;',x,65,w,1940)
for n in nodes:
 kind=n['kind']; parent='user' if n['x']<400 else 'system'; origin=20 if parent=='user' else 400
 style=base+'fontSize=18;'
 style+= {'action':'rounded=1;arcSize=20;fillColor=#DAE8FC;', 'diamond':'rhombus;fillColor=#FFFFFF;fontSize=16;', 'start':'ellipse;fillColor=#000000;', 'end':'ellipse;shape=endState;fillColor=#000000;', 'note':'shape=note;size=16;fillColor=#FFFFFF;'}[kind]
 cell(n['id'],'<br>'.join(escape(s) for s in n['lines']),style,n['x']-origin,n['y']-65,n['w'],n['h'],parent)
for i,e in enumerate(edges):
 style=base+'edgeStyle=orthogonalEdgeStyle;rounded=0;endArrow=classic;endFill=1;fontSize=16;labelBackgroundColor=#FFFFFF;'
 if e['dashed']: style+='dashed=1;endArrow=none;'
 c=E.SubElement(root,'mxCell',id='e'+str(i),value=e['label'],style=style,edge='1',parent='1',source=e['source'],target=e['target'])
 g=E.SubElement(c,'mxGeometry',relative='1',attrib={'as':'geometry'})
 if len(e['points'])>2:
  a=E.SubElement(g,'Array',attrib={'as':'points'})
  for x,y in e['points'][1:-1]: E.SubElement(a,'mxPoint',x=str(x),y=str(y))
mxfile=E.Element('mxfile',host='app.diagrams.net'); diagram=E.SubElement(mxfile,'diagram',name='Nhu cầu nguyên liệu',id='activity-demand'); diagram.append(model)
drawio_path=OUT/'Activity_Xem_nhu_cau_nguyen_lieu.drawio'
E.ElementTree(mxfile).write(drawio_path,encoding='utf-8',xml_declaration=True)
for path in [svg_path,drawio_path]: E.parse(path)
assert len([e for e in edges if e['source']=='choice'])==2
print(svg_path.resolve()); print(drawio_path.resolve())
