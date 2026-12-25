"""QGIS atlas of verified 250 m expanded nearest-facility scenarios; outputs use public context layers only."""
from pathlib import Path
import json,csv,math
from qgis.core import *
from qgis.PyQt.QtGui import QColor,QFont
from qgis.PyQt.QtCore import Qt
P=Path(__file__).resolve().parent.parent
D=P/'Data/Turunan/Nearest Facility Routes';O=P/'QGIS/Nearest Facility Route Atlas';O.mkdir(exist_ok=True)
QgsApplication.setPrefixPath('/Applications/QGIS-final-4_4_0.app',True)
app=QgsApplication([],False);app.initQgis()
prj=QgsProject.instance();crs=QgsCoordinateReferenceSystem('EPSG:3857');prj.setCrs(crs);prj.setFilePathStorage(Qgis.FilePathType.Relative)
boundary=QgsVectorLayer(str(P/'QA/Public QGIS/North Maluku Open Boundaries Aggregated.geojson'),'Indicative district boundaries (2020)','ogr')
assert boundary.isValid()
boundary.renderer().setSymbol(QgsFillSymbol.createSimple({'color':'#f4f5ed','outline_color':'#8faaa8','outline_width':'0.20'}));prj.addMapLayer(boundary)
data=list(csv.DictReader((P/'Website/Public Release/data/Verified Study Locations.csv').open()))
fc={'type':'FeatureCollection','features':[{'type':'Feature','geometry':{'type':'Point','coordinates':[float(r['longitude']),float(r['latitude'])]},'properties':{'name':r['name'],'facility_id':r['id'],'kind':r['kind'],'district':r['district']}} for r in data if r['kind']!='Tourism destination']}
fpath=O/'Verified Facility Markers.geojson';fpath.write_text(json.dumps(fc,ensure_ascii=False))
print('Facility labels:',set(f['properties']['kind'] for f in fc['features']),flush=True)
def layer(path,name,expr):
 l=QgsVectorLayer(str(path),name,'ogr');assert l.isValid();assert l.setSubsetString(expr);prj.addMapLayer(l);return l
def label(lay,text,x,y,w,h,size=9,bold=False,color='#183c47'):
 q=QgsLayoutItemLabel(lay);q.setText(text);q.setFont(QFont('Arial',size,QFont.Weight.Bold if bold else QFont.Weight.Normal));q.setFontColor(QColor(color));q.setMargin(0);lay.addLayoutItem(q);q.attemptMove(QgsLayoutPoint(x,y));q.attemptResize(QgsLayoutSize(w,h));return q
def symbol_marker(color,shape,size):
 return QgsMarkerSymbol.createSimple({'name':shape,'color':color,'outline_color':'#ffffff','outline_width':'0.28','size':str(size)})
def color_routes(l):
 cats=[]
 for key,col in [('0–5','#0b766e'),('>5–10','#5179b5'),('>10–20','#d48b24'),('>20','#a64765')]:
  sym=QgsLineSymbol.createSimple({'line_color':col,'line_width':'.55','capstyle':'round','joinstyle':'round'});cats.append(QgsRendererCategory(key,sym,key+' km'))
 l.setRenderer(QgsCategorizedSymbolRenderer("CASE WHEN distance_km <= 5 THEN '0–5' WHEN distance_km <= 10 THEN '>5–10' WHEN distance_km <= 20 THEN '>10–20' ELSE '>20' END",cats))
def pt_label(l):
 s=QgsPalLayerSettings();s.fieldName='CASE WHEN distance_km IS NOT NULL THEN format_number(distance_km, 1) || \' km\' ELSE NULL END';s.isExpression=True
 fmt=QgsTextFormat();fmt.setFont(QFont('Arial',8));fmt.setSize(8);fmt.setColor(QColor('#173743'));b=QgsTextBufferSettings();b.setEnabled(True);b.setSize(.8);b.setColor(QColor('#ffffff'));fmt.setBuffer(b);s.setFormat(fmt);l.setLabeling(QgsVectorLayerSimpleLabeling(s));l.setLabelsEnabled(True)
def render(kind,title,dist=None):
 cond=f'"facility_class" = \'{kind}\''+(f' AND "district" = \'{dist}\'' if dist else '')
 scope=dist or 'North Maluku'
 origins=layer(D/'Destination Route Status.geojson',f'{scope} | destinations {title}',cond)
 routes=layer(D/'Nearest Facility Road Paths.geojson',f'{scope} | road paths {title}',cond)
 con=layer(D/'Model Attachment Connectors.geojson',f'{scope} | off-road model connectors {title}',cond)
 ids={str(f['facility_id']) for f in routes.getFeatures()}
 fexpr='"facility_id" IN ('+','.join("'"+i+"'" for i in sorted(ids))+')' if ids else '1=0'
 if dist=='Halmahera Utara':fexpr='"district" = \'Halmahera Utara\' AND "kind" = \' '+('General hospital' if kind=='hospital_general' else 'Puskesmas')+'\'';fexpr=fexpr.replace("' ","'")
 facilities=layer(fpath,f'{scope} | selected facilities {title}',fexpr)
 color_routes(routes)
 con.renderer().setSymbol(QgsLineSymbol.createSimple({'line_color':'#737f87','line_style':'dash','line_width':'.28'}))
 cats=[QgsRendererCategory('modeled_network_distance',symbol_marker('#0b766e','circle',2.8),'Modeled destination'),QgsRendererCategory('unresolved',QgsMarkerSymbol.createSimple({'name':'diamond','color':'#9ba7ad','outline_color':'#3b4f58','outline_width':'0.30','size':'2.6'}),'Unresolved destination')]
 origins.setRenderer(QgsCategorizedSymbolRenderer("CASE WHEN status = 'modeled_network_distance' THEN 'modeled_network_distance' ELSE 'unresolved' END",cats))
 facilities.renderer().setSymbol(symbol_marker('#1d3557','square',3.3))
 if dist:pt_label(origins)
 n=origins.featureCount();k=routes.featureCount();assert k==con.featureCount();assert n>0 or dist=='Halmahera Utara'
 lay=QgsPrintLayout(prj);lay.initializeDefaults();lay.pageCollection().page(0).setPageSize('A4',QgsLayoutItemPage.Landscape)
 fname=f'{scope} - {title}';lay.setName(fname)
 label(lay,'NORTH MALUKU | NEAREST HEALTH FACILITY ROUTE ATLAS',10,7,277,6,9,True,'#0b726b')
 label(lay,f'{scope}: {title}',10,15,277,14,17,True)
 m=QgsLayoutItemMap(lay);lay.addLayoutItem(m);m.attemptMove(QgsLayoutPoint(10,32));m.attemptResize(QgsLayoutSize(197,151));m.setCrs(crs)
 m.setLayers([facilities,origins,con,routes,boundary]);m.setKeepLayerSet(True)
 if not dist: ext=QgsCoordinateTransform(boundary.crs(),crs,prj).transformBoundingBox(boundary.extent());ext.scale(1.07)
 elif not n:
  district_feature=next(f for f in boundary.getFeatures() if f['district']==dist);ext=QgsCoordinateTransform(boundary.crs(),crs,prj).transformBoundingBox(district_feature.geometry().boundingBox());ext.scale(1.13)
 else:
  ext=QgsCoordinateTransform(origins.crs(),crs,prj).transformBoundingBox(origins.extent())
  if k:ext.combineExtentWith(QgsCoordinateTransform(routes.crs(),crs,prj).transformBoundingBox(routes.extent()))
  if ext.width()<4000 or ext.height()<4000:
   ext.grow(2000)
  ext.scale(1.18)
 m.zoomToExtent(ext);m.setBackgroundColor(QColor('#eaf4f7'));m.setFrameEnabled(True);m.setFrameStrokeColor(QColor('#91a9a9'))
 label(lay,'N ↑',13,35,18,8,14,True)
 sb=QgsLayoutItemScaleBar(lay);sb.setStyle('Single Box');sb.setLinkedMap(m);sb.applyDefaultSize();sb.setUnits(Qgis.DistanceUnit.Kilometers);sb.setUnitsPerSegment(50 if not dist else (10 if ext.width()>40000 else 2 if ext.width()>12000 else 1));sb.setNumberOfSegments(2);sb.setNumberOfSegmentsLeft(0);sb.setUnitLabel('km');sb.setFont(QFont('Arial',8));lay.addLayoutItem(sb);sb.attemptMove(QgsLayoutPoint(15,171))
 label(lay,f'{k} / {n}' if n else 'N/A',214,34,73,18,28,True,'#0b726b')
 label(lay,'origins with modeled routes' if n else 'Not assessed: no source origins',214,53,73,7,10,True)
 label(lay,f'{n-k} unresolved (not absence)' if n else f'{facilities.featureCount()} verified facility locations',214,62,73,8,9)
 leg=QgsLayoutItemLegend(lay);leg.setTitle('Route distance and status');leg.setAutoUpdateModel(False);tree=leg.model().rootGroup();tree.removeAllChildren()
 for l,nm in [(routes,'Total modeled distance'),(origins,'Origin status'),(facilities,'Selected facility' if n else 'Verified facility (context)'),(con,'Attachment gap (modeled)')]: node=tree.addLayer(l);node.setName(nm)
 leg.setStyleFont(QgsLegendStyle.SymbolLabel,QFont('Arial',8));leg.setStyleFont(QgsLegendStyle.Group,QFont('Arial',8));lay.addLayoutItem(leg);leg.attemptMove(QgsLayoutPoint(213,75))
 label(lay,'Expanded inventory | 250 m attachment.\nSame-land-part, undirected road model.\nNo ferry or maritime transport.\nNot observed journeys or clinical guidance.',213,158,77,24,8)
 label(lay,'Source: SISParnas and Kemenkes (2026); OSM road network © OpenStreetMap contributors, ODbL 1.0. Context: geoBoundaries IDN ADM2 (2020), CC BY 3.0 IGO.',10,187,277,6,7)
 label(lay,'QGIS native layout | Distances include endpoint attachment gaps. Unresolved origins must not be interpreted as absence of healthcare.',10,195,277,6,8)
 prj.layoutManager().addLayout(lay);ex=QgsLayoutExporter(lay);st=QgsLayoutExporter.ImageExportSettings();st.dpi=170
 out=O/(fname+'.png');assert ex.exportToImage(str(out),st)==QgsLayoutExporter.Success;print('EXPORT',out.name,n,k,flush=True)
 return {'file':out.name,'district':scope,'facility_class':kind,'origin_count':n,'modeled_count':k}
districts=sorted({r['district'] for r in data if r['kind']=='Tourism destination'}|{'Halmahera Utara'})
res=[]
for kind,title in [('hospital_general','Nearest General Hospital'),('puskesmas','Nearest Puskesmas')]:
 res.append(render(kind,title))
 for district in districts:res.append(render(kind,title,district))
(O/'Map Index.json').write_text(json.dumps(res,indent=2))
prj.setFileName(str(O/'Nearest Health Facility Route Atlas.qgz'));assert prj.write()
print('LAYOUTS',len(res),flush=True);prj.clear();app.exitQgis()
