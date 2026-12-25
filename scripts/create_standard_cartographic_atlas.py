"""JIA native cartographic layouts using a double frame and boxed right-side title, legend, scale, north and locator panels.
Muted offline OSM vector context (not a live tile screenshot), geographic graticule,
graphic north, representative scale ratio/bar, two locators, legible map symbols,
stable numbered source index. Analysis is unchanged; open indicative map boundary.
"""
from pathlib import Path
import csv,json,math,os,collections
from qgis.core import *
from qgis.PyQt.QtGui import QColor,QFont
from qgis.PyQt.QtCore import Qt
P=Path(__file__).resolve().parent.parent
O=Path(os.getenv('JIA_MAP_OUTPUT', str(P/'qgis-output')));O.mkdir(parents=True,exist_ok=True)
R=P/'data';H=R/'halut';M=R/'cartography';U=M/'North Maluku Open Boundaries Aggregated.geojson'
W=R;OSM=Path(os.environ['JIA_OSM_GPKG']);NAT=Path(os.environ['JIA_OSM_NATIONAL'])
if os.getenv('JIA_QGIS_PREFIX'):QgsApplication.setPrefixPath(os.environ['JIA_QGIS_PREFIX'],True)
app=QgsApplication([],False);app.initQgis()
prj=QgsProject.instance();crs=QgsCoordinateReferenceSystem('EPSG:4326');prj.setCrs(crs);prj.setFilePathStorage(Qgis.FilePathType.Relative)
def layer(p,name,ln=None,sql=None):
 l=QgsVectorLayer(str(p)+(f'|layername={ln}' if ln else ''),name,'ogr');assert l.isValid(),name
 if sql:assert l.setSubsetString(sql),(name,sql)
 prj.addMapLayer(l);return l
def fill(c,stroke='#859b9d',width='.18'):
 return QgsFillSymbol.createSimple({'color':c,'outline_color':stroke,'outline_width':width})
def line(c,w='.2',style='solid'):return QgsLineSymbol.createSimple({'line_color':c,'line_width':w,'line_style':style,'capstyle':'round','joinstyle':'round'})
def mark(c,shape='circle',size=2.6,stroke='#ffffff'):return QgsMarkerSymbol.createSimple({'name':shape,'color':c,'outline_color':stroke,'outline_width':'.25','size':str(size)})
def labelfeatures(l,field,size=8,c='#324b53',bold=False,expr=False):
 s=QgsPalLayerSettings();s.fieldName=field;s.isExpression=expr
 f=QgsTextFormat();f.setFont(QFont('Arial',size,QFont.Weight.Bold if bold else QFont.Weight.Normal));f.setSize(size);f.setColor(QColor(c))
 buf=QgsTextBufferSettings();buf.setEnabled(True);buf.setSize(.65);buf.setColor(QColor('#ffffff'));f.setBuffer(buf);s.setFormat(f);l.setLabeling(QgsVectorLayerSimpleLabeling(s));l.setLabelsEnabled(True)
def cat(l,field,items):l.setRenderer(QgsCategorizedSymbolRenderer(field,[QgsRendererCategory(k,s,n) for k,s,n in items]))
# Archived OSM-derived muted base. Only open-context geometry is used for display.
national=layer(NAT,'Indonesia (OSM context)');national.renderer().setSymbol(fill('#e8e5dc','#a5b2ad','.12'))
highlight=layer(NAT,'North Maluku locator',sql='"province" = \'Maluku Utara\'')
if highlight.featureCount()==0:
 highlight.setSubsetString('"code" = \'ID_MU\'')
assert highlight.featureCount()==1,highlight.featureCount()
highlight.renderer().setSymbol(fill('#0f766d','#224d4a','.35'))
boundary=layer(U,'Indicative district boundaries');district_colors=['#e7dbed','#f7e3c1','#dbead2','#d7e7f0','#eddce0','#dbe8e0','#e6e3c8','#d9dfeb','#f0dfc8','#dfebed']
district_names=sorted({str(f['district']) for f in boundary.getFeatures()})
cat(boundary,'district',[(n,fill(c,'#5e696c','.24'),n) for n,c in zip(district_names,district_colors)])
district_labels=boundary.clone();prj.addMapLayer(district_labels);district_labels.setName('District labels');district_labels.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({'color':'transparent','outline_style':'no'})));labelfeatures(district_labels,'district',8,'#315b58',True)
# The map base uses an openly licensed local render of OSM vector features, not downloaded web tiles.
landuse=layer(OSM,'OSM land cover','gis_osm_landuse_a_free',sql='"fclass" IN (\'forest\',\'scrub\',\'orchard\',\'grass\',\'residential\',\'farmland\',\'park\',\'industrial\',\'meadow\')')
cat(landuse,'fclass',[(k,fill(c,c,'0'),k) for k,c in {'forest':'#dbe6d2','scrub':'#e6ebd7','orchard':'#e0e8d3','grass':'#e8eddc','residential':'#e8e3db','farmland':'#f0e9d7','park':'#dce8d5','industrial':'#e7ddd9','meadow':'#e9efdc'}.items()])
water=layer(OSM,'OSM water features','gis_osm_water_a_free');water.renderer().setSymbol(fill('#d4e8ec','#c5dce3','.06'))
roads=layer(OSM,'OSM cartographic roads','gis_osm_roads_free',sql='"fclass" IN (\'primary\',\'secondary\',\'tertiary\',\'trunk\',\'residential\',\'unclassified\')')
cat(roads,'fclass',[(k,line(c,w),k) for k,(c,w) in {'primary':('#d4af85','.35'),'trunk':('#e2c4a1','.26'),'secondary':('#dfc6a0','.23'),'tertiary':('#d9cab2','.16'),'residential':('#d0d0c8','.09'),'unclassified':('#d0cbc1','.09')}.items()])
streams=layer(OSM,'OSM waterways','gis_osm_waterways_free',sql='"fclass" IN (\'river\',\'stream\')');streams.renderer().setSymbol(line('#bbd8e2','.12'))
towns=layer(OSM,'OSM towns','gis_osm_places_free',sql='"fclass" IN (\'city\',\'town\')');towns.renderer().setSymbol(mark('#9ba8a5','circle',.8,'#ffffff'));labelfeatures(towns,'name',8,'#6a7878')
villages=layer(OSM,'OSM villages','gis_osm_places_free',sql='"fclass" = \'village\'');villages.renderer().setSymbol(mark('#a7aca6','circle',.6,'#ffffff'));labelfeatures(villages,'name',6,'#8b9693')
# Use the province portion of open context outlines to provide ground fill underneath land use.
backland=boundary.clone();prj.addMapLayer(backland);backland.setName('Land surface context');backland.setRenderer(QgsSingleSymbolRenderer(fill('#f3f1e7','#9aafac','.10')));boundary.setOpacity(.52);backland.setOpacity(1)
# Index stable IDs by geographical ordering and original SISParnas IDs.
public=list(csv.DictReader((W/'Verified Study Locations.csv').open()))
orig=sorted([r for r in public if r['kind']=='Tourism destination'],key=lambda r:(r['district'],r['name'].casefold(),r['id']))
ids={r['id']:f'D{i:03d}' for i,r in enumerate(orig,1)};assert len(ids)==101
with (O/'Destination Map Index.csv').open('w',newline='') as f:
 wr=csv.DictWriter(f,fieldnames=['map_id','source_id','name','district','latitude','longitude','source_url']);wr.writeheader()
 for r in orig:wr.writerow({'map_id':ids[r['id']],'source_id':r['id'],**{x:r[x] for x in ('name','district','latitude','longitude','source_url')}})
def geo(name,features):p=O/name;p.write_text(json.dumps({'type':'FeatureCollection','features':features},ensure_ascii=False));return p
def tofeature(r):
 return {'type':'Feature','geometry':{'type':'Point','coordinates':[float(r['longitude']),float(r['latitude'])]},'properties':{**{k:r[k] for k in ('id','name','kind','district','source_url')},'map_id':ids.get(r['id'],'')}}
destpath=geo('Indexed Study Destinations.geojson',[tofeature(r) for r in orig])
facpath=geo('Verified Health Facility Context.geojson',[tofeature(r) for r in public if r['kind']!='Tourism destination'])
statusfc=json.loads((R/'Destination Route Status.geojson').read_text())['features']
for f in statusfc:f['properties']['map_id']=ids[f['properties']['destination_id']]
statuspath=geo('Indexed Destination Status.geojson',statusfc)
# Each service outcome retains exact statuses and symbols.
statuscolors={'modeled_network_distance':('#176d83','circle','Modeled distance'),'no_verified_facility_on_island':('#b99a4b','diamond','No matched facility on land part'),'disconnected_verified_network':('#8473a6','triangle','Network disconnected'),'destination_snap_unresolved':('#74858c','square','Origin attachment unresolved'),'facility_snap_unresolved':('#ae754e','diamond','Facility attachment unresolved'),'island_unresolved':('#555555','cross','Land-part assignment unresolved')}
faclabels={'General hospital':'#a74937','Puskesmas':'#285986'}
def facilities(name,kind=None,dist=None):
 where=[]
 if kind:where.append(f'"kind" = \'{kind}\'')
 if dist:where.append(f'"district" = \'{dist}\'')
 l=layer(facpath,name,sql=' AND '.join(where) if where else None)
 cat(l,'kind',[(k,mark(c,'triangle' if k=='General hospital' else 'square',3.1),k) for k,c in faclabels.items() if not kind or kind==k])
 return l
def dest_layer(name,labels=True):
 l=layer(destpath,name);l.renderer().setSymbol(mark('#166781','circle',2.5))
 if labels:labelfeatures(l,'map_id',7,'#0d5765',True)
 return l
def status_layer(kind,dist=None,route=False):
 sql=f'"facility_class" = \'{kind}\''+(f' AND "district" = \'{dist}\'' if dist else '')
 l=layer(statuspath,(dist or 'Province')+' | route status '+kind,sql=sql)
 if route:
  cat(l,"CASE WHEN status = 'modeled_network_distance' THEN 'matched' ELSE 'unresolved' END",[('matched',mark('#176d83','circle',2.8),'Modeled origin'),('unresolved',mark('#9ba7ad','diamond',2.7,'#4a5b61'),'Unresolved origin')])
 else:
  cat(l,'status',[(k,mark(c,shape,2.8),n) for k,(c,shape,n) in statuscolors.items() if k in l.uniqueValues(l.fields().indexFromName('status'))])
 if dist:labelfeatures(l,'map_id',7,'#204c55',True)
 return l
def roads_for(kind,dist=None):
 sql=f'"facility_class" = \'{kind}\''+(f' AND "district" = \'{dist}\'' if dist else '')
 l=layer(R/'Nearest Facility Road Paths.geojson',(dist or 'Province')+' | road paths '+kind,sql=sql)
 cat(l,"CASE WHEN distance_km <= 5 THEN '0–5' WHEN distance_km <= 10 THEN '>5–10' WHEN distance_km <= 20 THEN '>10–20' ELSE '>20' END",[(k,line(c,'.68'),k+' km') for k,c in [('0–5','#0b766e'),('>5–10','#5179b5'),('>10–20','#d48b24'),('>20','#a64765')]])
 c=layer(R/'Model Attachment Connectors.geojson',(dist or 'Province')+' | attachment gaps '+kind,sql=sql);c.renderer().setSymbol(line('#718089','.3','dash'))
 return l,c
def label(lay,text,x,y,w,h,size=9,bold=False,c='#173743'):
 q=QgsLayoutItemLabel(lay);q.setText(text);q.setFont(QFont('Arial',size,QFont.Weight.Bold if bold else QFont.Weight.Normal));q.setFontColor(QColor(c));q.setMargin(0);lay.addLayoutItem(q);q.attemptMove(QgsLayoutPoint(x,y));q.attemptResize(QgsLayoutSize(w,h));return q
def mapitem(lay,x,y,w,h,extent,layers,background='#e3f0f3'):
 m=QgsLayoutItemMap(lay);lay.addLayoutItem(m);m.attemptMove(QgsLayoutPoint(x,y));m.attemptResize(QgsLayoutSize(w,h));m.setCrs(crs);m.setLayers(layers);m.setKeepLayerSet(True);m.zoomToExtent(extent);m.setBackgroundColor(QColor(background));m.setFrameEnabled(True);m.setFrameStrokeColor(QColor('#9aafb0'));return m
def grid(m,step):
 g=m.grid();g.setEnabled(True);g.setCrs(crs);g.setIntervalX(step);g.setIntervalY(step);g.setStyle(QgsLayoutItemMapGrid.Solid);g.setLineSymbol(line('#a0b3b5','.12','dash'));g.setAnnotationEnabled(True);g.setAnnotationPrecision(0 if step>=1/60 else 1);g.setAnnotationFormat(QgsLayoutItemMapGrid.DegreeMinute);g.setAnnotationFont(QFont('Arial',8));g.setAnnotationFontColor(QColor('#45636b'))
 for side in [QgsLayoutItemMapGrid.Left,QgsLayoutItemMapGrid.Bottom]:g.setAnnotationPosition(QgsLayoutItemMapGrid.OutsideMapFrame if side==QgsLayoutItemMapGrid.Bottom else QgsLayoutItemMapGrid.InsideMapFrame,side);g.setAnnotationDirection(QgsLayoutItemMapGrid.Horizontal,side)
 for side in [QgsLayoutItemMapGrid.Right,QgsLayoutItemMapGrid.Top]:g.setAnnotationDisplay(QgsLayoutItemMapGrid.HideAll,side)
def scale(lay,m,extent):
 span=m.extent().width()*111; target=span*0.105; unit=max([v for v in [.1,.2,.5,1,2,5,10,20,25,50,100,200] if v<=target] or [.05])
 sb=QgsLayoutItemScaleBar(lay);sb.setStyle('Single Box');sb.setLinkedMap(m);sb.applyDefaultSize();sb.setUnits(Qgis.DistanceUnit.Kilometers);sb.setUnitsPerSegment(unit);sb.setNumberOfSegments(2);sb.setNumberOfSegmentsLeft(0);sb.setUnitLabel('km');sb.setFont(QFont('Arial',8));lay.addLayoutItem(sb);sb.attemptMove(QgsLayoutPoint(10,184));return sb
def legend(lay,items,top=52):
 # Native legend uses QGIS layer symbols, shortened display labels only.
 leg=QgsLayoutItemLegend(lay);leg.setTitle('');leg.setAutoUpdateModel(False);tree=leg.model().rootGroup();tree.removeAllChildren()
 for l,n in items:tree.addLayer(l).setName(n)
 leg.setStyleFont(QgsLegendStyle.SymbolLabel,QFont('Arial',7));leg.setStyleFont(QgsLegendStyle.Group,QFont('Arial',7,QFont.Weight.Bold));leg.setStyleFont(QgsLegendStyle.Subgroup,QFont('Arial',7,QFont.Weight.Bold));leg.setSymbolWidth(4);leg.setSymbolHeight(3);leg.setColumnCount(1);lay.addLayoutItem(leg);leg.attemptMove(QgsLayoutPoint(207,top));return leg
provext=QgsRectangle(boundary.extent());provext.scale(1.09)
district_geoms={f['district']:f.geometry().boundingBox() for f in boundary.getFeatures()}
arrowfile=os.getenv('JIA_NORTH_ARROW')
if not arrowfile:
 arrowfile=next((str(Path(d)/'arrows/NorthArrow_04.svg') for d in QgsApplication.svgPaths() if (Path(d)/'arrows/NorthArrow_04.svg').exists()),None)
assert arrowfile and Path(arrowfile).is_file(),'Specify JIA_NORTH_ARROW from QGIS SVG assets.'
def base_layers(detail=False):return [district_labels] + ([villages] if detail else [])+[towns,boundary,roads,streams,water,landuse,backland]
index=[]
def render(folder,fn,title,subtitle,top_layers,leg,metric,subline,extent=None,detail=False,source='SISParnas and Kemenkes (2026); OpenStreetMap contributors (archived December 2026).'):
 out=O/folder;out.mkdir(exist_ok=True)
 lay=QgsPrintLayout(prj);lay.initializeDefaults();lay.pageCollection().page(0).setPageSize('A4',QgsLayoutItemPage.Landscape);lay.setName(folder+' | '+fn)
 def pos(item,x,y,w,h):
  lay.addLayoutItem(item);item.attemptMove(QgsLayoutPoint(x,y));item.attemptResize(QgsLayoutSize(w,h));return item
 def rect(x,y,w,h,linew='.20',color='255,255,255,0'):
  q=QgsLayoutItemShape(lay);q.setShapeType(QgsLayoutItemShape.Rectangle);q.setSymbol(fill(color,'#353535',linew));return pos(q,x,y,w,h)
 def txt(t,x,y,w,h,sz=8,bold=False,center=False):
  q=QgsLayoutItemLabel(lay);q.setText(t);font=QFont('Arial');font.setPointSizeF(sz);font.setBold(bold);q.setFont(font);q.setFontColor(QColor('#202d31'));q.setMarginX(0);q.setMarginY(0);q.setHAlign(Qt.AlignmentFlag.AlignHCenter if center else Qt.AlignmentFlag.AlignLeft);q.setVAlign(Qt.AlignmentFlag.AlignVCenter);return pos(q,x,y,w,h)
 # Double outer frame and consistent right-side box hierarchy.
 rect(3,3,291,204,'.38');rect(4.3,4.3,288.4,201.4,'.18')
 m=mapitem(lay,18,10,194,191,extent or provext,top_layers+base_layers(detail and max((extent or provext).width(),(extent or provext).height())<.85), '#eaf3f6')
 m.setFrameStrokeColor(QColor('#353535'));m.setFrameStrokeWidth(QgsLayoutMeasurement(.23))
 span=m.extent().width();step=next((v for v in [1/600,1/300,1/120,1/60,2/60,3/60,5/60,10/60,.25,.5,1,2,5] if v>=span/6),5)
 g=m.grid();g.setEnabled(True);g.setCrs(crs);g.setIntervalX(step);g.setIntervalY(step);g.setStyle(QgsLayoutItemMapGrid.FrameAnnotationsOnly);g.setFrameStyle(QgsLayoutItemMapGrid.ExteriorTicks);g.setFrameWidth(.6);g.setAnnotationEnabled(True);g.setAnnotationPrecision(0 if step>=1/60 else 1);g.setAnnotationFormat(QgsLayoutItemMapGrid.DegreeMinute);g.setAnnotationFont(QFont('Arial',7));g.setAnnotationFontColor(QColor('#353535'));g.setAnnotationFrameDistance(.9)
 for side in [QgsLayoutItemMapGrid.Top,QgsLayoutItemMapGrid.Left]:
  g.setAnnotationPosition(QgsLayoutItemMapGrid.OutsideMapFrame,side);g.setAnnotationDirection(QgsLayoutItemMapGrid.Horizontal,side)
 for side in [QgsLayoutItemMapGrid.Bottom,QgsLayoutItemMapGrid.Right]:g.setAnnotationDisplay(QgsLayoutItemMapGrid.HideAll,side)
 X=216;W=73
 rect(X,7,W,196);rect(X,7,W,26)
 import textwrap
 scope,short=(title.split(': ',1) if ': ' in title else ('North Maluku',title))
 head='\n'.join(textwrap.wrap(short.upper(),29,break_long_words=False))
 txt(head,X+1,8,W-2,10,9.3 if len(short)<40 else 8.7,True,True)
 txt(scope.upper()+(' · INDONESIA' if scope=='North Maluku' else ' · NORTH MALUKU'),X+1,19,W-2,5,7.6,True,True)
 txt(metric,X+1,25,W-2,6,8,False,True)
 rect(X,33,W,24)
 pic=QgsLayoutItemPicture(lay);pos(pic,X+3,39,12,13);pic.setPicturePath(arrowfile);pic.setLinkedMap(m);txt('N',X+5,34,7,4,7.8,True,True)
 target=m.extent().width()*111*.09;unit=max([v for v in [.1,.2,.5,1,2,5,10,20,25,50,100,200] if v<=target] or [.05])
 sc=QgsLayoutItemScaleBar(lay);sc.setStyle('Single Box');sc.setLinkedMap(m);sc.applyDefaultSize();sc.setUnits(Qgis.DistanceUnit.Kilometers);sc.setUnitsPerSegment(unit);sc.setNumberOfSegments(2);sc.setNumberOfSegmentsLeft(0);sc.setUnitLabel(' km');sc.setFont(QFont('Arial',7));sc.setHeight(2);pos(sc,X+21,37,46,9)
 txt(f'Scale 1:{round(m.scale()):,}',X+21,46,W-24,5,7.5);txt('WGS 84 (EPSG:4326); geographic grid',X+21,51,W-23,5,6.3)
 # Same boxed legend and two locator panels as JKI, with explicit screening meaning.
 rect(X,57,W,64);txt('LEGEND',X+2,58,W-4,6,9,True)
 lg=QgsLayoutItemLegend(lay);lg.setTitle('');lg.setAutoUpdateModel(False);tree=lg.model().rootGroup();tree.removeAllChildren()
 for lyr,n in leg:tree.addLayer(lyr).setName(n)
 lg.setStyleFont(QgsLegendStyle.SymbolLabel,QFont('Arial',7));lg.setStyleFont(QgsLegendStyle.Group,QFont('Arial',7,QFont.Weight.Bold));lg.setStyleFont(QgsLegendStyle.Subgroup,QFont('Arial',7,QFont.Weight.Bold));lg.setSymbolWidth(4);lg.setSymbolHeight(2.2);lg.setBoxSpace(1)
 for style in [QgsLegendStyle.Symbol,QgsLegendStyle.SymbolLabel,QgsLegendStyle.Group,QgsLegendStyle.Subgroup]:
  lg.setStyleMargin(style,QgsLegendStyle.Top,.55);lg.setStyleMargin(style,QgsLegendStyle.Bottom,.25)
 lay.addLayoutItem(lg);lg.attemptMove(QgsLayoutPoint(X+2,64))
 if folder=='Manuscript' and fn.startswith('01'):
  txt('Administrative districts (indicative)',X+2,84,W-4,5,7.2,True)
  for j,(name,color) in enumerate(zip(district_names,district_colors)):
   col=j//5;row=j%5; xx=X+2+col*35;yy=90+row*4.25
   rect(xx,yy,4,2.6,'.12',color);txt(name,xx+5,yy-.7,29,4,6.1)

 txt('\n'.join(textwrap.wrap(subline,48,break_long_words=False)),X+2,112,W-4,8,6.4)
 rect(X,121,W,25);txt('LOCATION WITHIN INDONESIA',X+1,122,W-2,4,7.3,True,True);ins=mapitem(lay,X+3,127,W-6,17,QgsRectangle(95,-11,141,6.5),[highlight,national],'#eaf3f6');ins.setFrameStrokeColor(QColor('#353535'))
 rect(X,146,W,25);txt('LOCATION WITHIN NORTH MALUKU',X+1,147,W-2,4,7.3,True,True);loc=mapitem(lay,X+3,152,W-6,17,provext,[boundary,backland],'#eaf3f6');loc.setFrameStrokeColor(QColor('#353535'))
 overview=QgsLayoutItemMapOverview('Map extent',loc);overview.setLinkedMap(m);overview.setFrameSymbol(QgsFillSymbol.createSimple({'color':'0,0,0,0','outline_color':'#b7483a','outline_width':'.48'}));loc.overviews().addOverview(overview)
 rect(X,171,W,32);txt('DATA SOURCES AND NOTES',X+2,172,W-4,5,8.3,True)
 src=source.replace(' (2026);',' (2026);').replace('analytical land mask: archived BIG.','analytic mask: archived BIG.')
 note=src+' Boundary: geoBoundaries 2020, CC BY 3.0 IGO (indicative). Basemap and locator: archived OSM vectors, © contributors, ODbL 1.0.'
 txt('\n'.join(textwrap.wrap(note,55,break_long_words=False)),X+2,178,W-4,23,6.4)
 prj.layoutManager().addLayout(lay);st=QgsLayoutExporter.ImageExportSettings();st.dpi=int(os.getenv('JIA_MAP_DPI','185'));target=out/(fn+'.png')
 assert QgsLayoutExporter(lay).exportToImage(str(target),st)==QgsLayoutExporter.Success
 print('EXPORT',folder,fn,'scale',round(m.scale()),'legend height',lg.sizeWithUnits().height(),flush=True)
 index.append({'folder':folder,'filename':target.name,'title':title,'scale':m.scale(),'data_source':source,'grid_step':step})
# Manuscript's three maps; status maps show the original categorical analytical states.
de=dest_layer('Numbered SISParnas tourism origins');f=facilities('Expanded reconciled health facility points')
render('Manuscript','01 Study Area and Verified Inventory','North Maluku: Study Area and Verified Inventory','SISParnas source inventory and expanded health-facility locations',[f,de],[(de,'Tourism origin (D001–D101)'),(f,'Health facilities')],'101 origins · 81 facilities','18 hospitals; 63 Puskesmas. IDs link to index.',source='SISParnas and Kemenkes/SIRS, OSM and Overture (2026); analytical land mask: archived BIG.')
if os.getenv('JIA_TEST_ONLY')=='1':
 prj.clear();app.exitQgis();raise SystemExit
for kind,title,stname,modeled in [('hospital_general','General Hospital Accessibility Screening','02 Modeled Hospital Accessibility Status',40),('puskesmas','Puskesmas Accessibility Screening','03 Modeled Puskesmas Accessibility Status',57)]:
 l=status_layer(kind);render('Manuscript',stname,'North Maluku: '+title,'Expanded health-facility inventory | 250 m road attachment | 101 validated tourism origins',[l],[(l,'Model status')],f'{modeled} / 101 modeled origins','Unresolved status is not absence of healthcare.',source='SISParnas and Kemenkes/SIRS, OSM and Overture (2026); analytical land mask: archived BIG.')
# Three district summary maps with the same public aggregates.
palette={'N/A':'#dedfe0','0':'#f7f7f3','1–5':'#cde7de','6–10':'#75bcb0','11+':'#13776e'}
for field,fn,title,total,sub in [('origins','01 Validated Tourism Origins','Validated Tourism Destination Origins',101,'Validated inventory count.'),('hospitals','02 General Hospital Screening','Modeled General-Hospital Origins',40,'Expanded inventory, 250 m attachment.'),('puskesmas','03 Puskesmas Screening','Modeled Puskesmas Origins',57,'Expanded inventory, 250 m attachment.')]:
 l=layer(U,'District count '+field);cat(l,field+'_class',[(k,fill(c,'#416a6e','.25'),'Not assessed' if k=='N/A' else k+' origins') for k,c in palette.items()]);labelfeatures(l,'concat("district", \'\\n\', coalesce(to_string("'+field+'"), \'N/A\'))',7,'#183c47',True,True)
 render('Public District',fn,'North Maluku: '+title,'District aggregate map | indicative boundaries | descriptive origin counts',[l],[(l,'District count')],str(total)+' origins',sub)
# Province and all ten districts for each service, including explicitly unassessed Halmahera Utara.
for rr in json.loads((M/'Route Map Specifications.json').read_text()):
 scope=rr['district'];kind=rr['facility_class'];n=rr['origin_count'];k=rr['modeled_count'];dist=scope if scope!='North Maluku' else None
 l=status_layer(kind,dist,True);r,c=roads_for(kind,dist)
 fkind='General hospital' if kind=='hospital_general' else 'Puskesmas'
 f=facilities(scope+' | facility context '+kind,fkind,dist if dist and not n else None)
 # Subset to actually selected endpoints for route cases; N/A district shows all verified context points.
 if n:
  selected=sorted({str(x['facility_id']) for x in r.getFeatures()})
  f.setSubsetString('"id" IN ('+','.join("'"+x+"'" for x in selected)+')' if selected else '1=0')
 if dist:
  if n:
   ext=QgsRectangle(l.extent())
   if k:ext.combineExtentWith(r.extent())
   if ext.width()<.04 or ext.height()<.04:ext.grow(.02)
   ext.scale(1.22)
  else:ext=QgsRectangle(district_geoms[dist]);ext.scale(1.15)
 else:ext=provext
 legend_items=[(r,'Total route distance'),(l,'Destination status'),(f,'Selected facility'),(c,'Modeled attachment')] if n else [(f,'Verified facility context')]
 render('Routes',rr['file'][:-4],scope+': Nearest '+fkind.title(),'Expanded inventory | 250 m attachment | modeled terrestrial distance',[f,l,c,r],legend_items,f'{k} / {n} modeled origins' if n else 'N/A – not assessed',f'{n-k} unresolved origins' if n else 'No 2026 SISParnas origins; verified facilities shown.',ext,bool(dist),source='SISParnas and Kemenkes (2026); road paths derived from OSM (ODbL 1.0), not navigation.')
# Separate Halmahera Utara supplement, never pooled with primary study.
qa=json.loads((H/'Supplement QA.json').read_text());n=qa['coordinate_status']['matched_route_screen_candidate']
for kind,fn,title in [(None,'Halmahera Utara - Local Tourism Inventory','Local Tourism Inventory'),('hospital_general','Halmahera Utara - Supplement Hospital Routes','Supplementary General-Hospital Routes'),('puskesmas','Halmahera Utara - Supplement Puskesmas Routes','Supplementary Puskesmas Routes')]:
 l=layer(H/'Supplement Study Locations.geojson',title+' | candidates and context')
 cat(l,'coordinate_status',[('matched_route_screen_candidate',mark('#0b766e','circle',3.1),'Matched road-screen candidate'),('context_only_not_route_origin',mark('#9ba7ad','diamond',2.8,'#4a5b61'),'Context only; no route')]);labelfeatures(l,'destination_id',8,'#24575a',True)
 ls=[l];items=[(l,'Destination status')];k=0;ext=QgsRectangle(district_geoms['Halmahera Utara']);ext.scale(1.15)
 if kind:
  r=layer(H/'Supplement Road Paths.geojson',title+' | route paths',sql=f'"facility_class" = \'{kind}\'');r.renderer().setSymbol(line('#ad4b69','.7'));k=r.featureCount()
  c=layer(H/'Supplement Attachment Connectors.geojson',title+' | attachment',sql=f'"facility_class" = \'{kind}\'');c.renderer().setSymbol(line('#718089','.32','dash'))
  f=facilities(title+' | facility context','General hospital' if kind=='hospital_general' else 'Puskesmas','Halmahera Utara');ls=[l,f,c,r];items.extend([(f,'Verified facility'),(r,'Modeled road route'),(c,'Modeled attachment')])
 render('Halut Supplement',fn,'Halmahera Utara: '+title,'Separate Dispar local-government list (2022) | not pooled with SISParnas 2026',ls,items,f'{k} / {n} modeled routes' if kind else '73 official listed records','3 matched candidates; 8 context; 62 unresolved.',ext,True,source='Dispar Halmahera Utara (2022); OSM; Overture Places/Meta (Dec 2026); Kemenkes (2026).')
(O/'Standard Map Index.json').write_text(json.dumps(index,indent=2,ensure_ascii=False));prj.setFileName(str(O/'JIA Standard Cartographic Atlas.qgz'));assert prj.write()
print('LAYOUTS',len(index),'LAYERS',len(prj.mapLayers()),flush=True);prj.clear();app.exitQgis()
