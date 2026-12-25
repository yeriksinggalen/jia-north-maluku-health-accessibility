from pathlib import Path
import json,csv
from qgis.core import *
from qgis.PyQt.QtGui import QColor,QFont
P=Path(__file__).resolve().parent.parent;D=P/'Data/Turunan/Halmahera Utara Supplement';O=P/'QGIS/Halmahera Utara Supplement';O.mkdir(exist_ok=True)
QgsApplication.setPrefixPath('/Applications/QGIS-final-4_4_0.app',True);app=QgsApplication([],False);app.initQgis();prj=QgsProject.instance();crs=QgsCoordinateReferenceSystem('EPSG:3857');prj.setCrs(crs);prj.setFilePathStorage(Qgis.FilePathType.Relative)
def load(p,n,filt=None):
 l=QgsVectorLayer(str(p),n,'ogr');assert l.isValid(),n
 if filt:assert l.setSubsetString(filt)
 prj.addMapLayer(l);return l
bound=load(P/'QA/Public QGIS/North Maluku Open Boundaries Aggregated.geojson','Indicative context boundaries')
bound.renderer().setSymbol(QgsFillSymbol.createSimple({'color':'#f4f5ed','outline_color':'#8faaa8','outline_width':'0.2'}))
f=next(f for f in bound.getFeatures() if f['district']=='Halmahera Utara');ext=QgsCoordinateTransform(bound.crs(),crs,prj).transformBoundingBox(f.geometry().boundingBox());ext.scale(1.12)
qa=json.loads((D/'Supplement QA.json').read_text());base=qa['official_list_count'];counts=qa['coordinate_status'];n=counts['matched_route_screen_candidate'];context=counts['context_only_not_route_origin'];missing=counts['unresolved_exact_location']
def label(lay,text,x,y,w,h,size=9,bold=False):
 q=QgsLayoutItemLabel(lay);q.setText(text);q.setFont(QFont('Arial',size,QFont.Weight.Bold if bold else QFont.Weight.Normal));q.setFontColor(QColor('#183c47'));q.setMargin(0);lay.addLayoutItem(q);q.attemptMove(QgsLayoutPoint(x,y));q.attemptResize(QgsLayoutSize(w,h));return q
def marker(name,col,size):return QgsMarkerSymbol.createSimple({'name':name,'color':col,'outline_color':'#35474f','outline_width':'.2','size':str(size)})
selected_ids={r['network_facility_id'] for r in csv.DictReader((D/'Halmahera Utara Supplement Route Results.csv').open()) if r['network_facility_id']}
facs=[r for r in csv.DictReader((P/'Website/Public Release/data/Verified Study Locations.csv').open()) if (r['district']=='Halmahera Utara' or r['id'] in selected_ids) and r['kind']!='Tourism destination']
facfile=O/'Facility Context.geojson';facfile.write_text(json.dumps({'type':'FeatureCollection','features':[{'type':'Feature','geometry':{'type':'Point','coordinates':[float(r['longitude']),float(r['latitude'])]},'properties':{'facility_id':r['id'],'name':r['name'],'kind':r['kind']}} for r in facs]}))
for key,title in [(None,'Halmahera Utara - Local Tourism Inventory'),('hospital_general','Halmahera Utara - Supplement Hospital Routes'),('puskesmas','Halmahera Utara - Supplement Puskesmas Routes')]:
 pts=load(D/'Supplement Study Locations.geojson',title+' | matched and context points')
 pts.setRenderer(QgsCategorizedSymbolRenderer('coordinate_status',[QgsRendererCategory('matched_route_screen_candidate',marker('circle','#0b766e',3.4),'Matched road-screen candidate'),QgsRendererCategory('context_only_not_route_origin',marker('diamond','#a4a7a7',2.8),'Context location; no route')]))
 s=QgsPalLayerSettings();s.fieldName='destination_id';fmt=QgsTextFormat();fmt.setFont(QFont('Arial',9));fmt.setSize(9);fmt.setColor(QColor('#183c47'));b=QgsTextBufferSettings();b.setEnabled(True);b.setSize(.8);b.setColor(QColor('#ffffff'));fmt.setBuffer(b);s.setFormat(fmt);pts.setLabeling(QgsVectorLayerSimpleLabeling(s));pts.setLabelsEnabled(True)
 layers=[pts,bound];leglayers=[(pts,'Destination record status')];k=0
 if key:
  routes=load(D/'Supplement Road Paths.geojson',title+' | modeled route paths',f'"facility_class" = \'{key}\'')
  routes.renderer().setSymbol(QgsLineSymbol.createSimple({'line_color':'#a64765','line_width':'.65'}))
  con=load(D/'Supplement Attachment Connectors.geojson',title+' | attachment gaps',f'"facility_class" = \'{key}\'');con.renderer().setSymbol(QgsLineSymbol.createSimple({'line_color':'#687c89','line_width':'.3','line_style':'dash'}))
  fac=load(facfile,title+' | hospital or Puskesmas context',f'"kind" = \'{"General hospital" if key=="hospital_general" else "Puskesmas"}\'');fac.renderer().setSymbol(marker('square','#24416a',3.2))
  layers=[pts,fac,con,routes,bound];leglayers.extend([(fac,'Verified facility context'),(routes,'Modeled road route'),(con,'Modeled endpoint gap')]);k=routes.featureCount()
 lay=QgsPrintLayout(prj);lay.initializeDefaults();lay.pageCollection().page(0).setPageSize('A4',QgsLayoutItemPage.Landscape);lay.setName(title)
 label(lay,'HALMAHERA UTARA | SEPARATE LOCAL-GOVERNMENT SUPPLEMENT',10,7,277,6,9,True)
 label(lay,title.replace(' - ',': '),10,15,277,14,17,True)
 m=QgsLayoutItemMap(lay);lay.addLayoutItem(m);m.attemptMove(QgsLayoutPoint(10,32));m.attemptResize(QgsLayoutSize(197,151));m.setCrs(crs);m.setLayers(layers);m.setKeepLayerSet(True);extent=QgsRectangle(ext)
 if key and k:extent.combineExtentWith(QgsCoordinateTransform(routes.crs(),crs,prj).transformBoundingBox(routes.extent()));extent.scale(1.05)
 m.zoomToExtent(extent);m.setBackgroundColor(QColor('#eaf4f7'));m.setFrameEnabled(True)
 label(lay,'N ↑',13,35,18,8,14,True)
 sb=QgsLayoutItemScaleBar(lay);sb.setStyle('Single Box');sb.setLinkedMap(m);sb.applyDefaultSize();sb.setUnits(Qgis.DistanceUnit.Kilometers);sb.setUnitsPerSegment(10);sb.setNumberOfSegments(2);sb.setNumberOfSegmentsLeft(0);sb.setUnitLabel('km');sb.setFont(QFont('Arial',8));lay.addLayoutItem(sb);sb.attemptMove(QgsLayoutPoint(15,171))
 label(lay,str(base)+' listed records',214,34,73,12,15,True);label(lay,f'{n} road-screen candidates\n{context} mapped context only\n{missing} unresolved exact positions',214,49,74,20,10)
 if key:label(lay,f'{k} / {n} modeled routes (250 m)',214,72,73,9,10,True)
 leg=QgsLayoutItemLegend(lay);leg.setTitle('Map key');leg.setAutoUpdateModel(False);tree=leg.model().rootGroup();tree.removeAllChildren()
 for l,name in leglayers:node=tree.addLayer(l);node.setName(name)
 leg.setStyleFont(QgsLegendStyle.SymbolLabel,QFont('Arial',8));lay.addLayoutItem(leg);leg.attemptMove(QgsLayoutPoint(213,86))
 label(lay,'Context dots are not destination\nentrances. No routes assigned to\nunresolved or offshore points.\nIDs match the supplementary register.\nNot pooled with SISParnas 2026.',213,153,77,29,8)
 label(lay,'Dispar Halmahera Utara (7 Oct 2022); OSM © contributors (ODbL), Overture Places December 2026 (Meta, CDLA Permissive 2.0); Kemenkes 2026.',10,187,277,6,7)
 label(lay,'Indicative context: geoBoundaries IDN ADM2 (2020), CC BY 3.0 IGO. Separate exploratory screening, no current navigation or service-readiness inference.',10,195,277,6,7)
 prj.layoutManager().addLayout(lay);st=QgsLayoutExporter.ImageExportSettings();st.dpi=170;assert QgsLayoutExporter(lay).exportToImage(str(O/(title+'.png')),st)==QgsLayoutExporter.Success;print('Export',title,k,flush=True)
prj.setFileName(str(O/'Halmahera Utara Supplement.qgz'));assert prj.write();prj.clear();app.exitQgis()
