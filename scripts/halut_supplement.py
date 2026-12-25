"""Separate local-government (2022) destination inventory; do not pool with SISParnas 2026.
Eligible point candidates require an on-land, name/type-consistent OSM tourism marker
or exact Overture beach feature with recorded confidence >= .65. No settlement centroids
or water/island centroids are used as visitor road origins. All 73 records retained.
"""
from health_accessibility import *
import csv
P=Path(__file__).resolve().parent.parent;D=P/'Data/Turunan/Halmahera Utara Supplement'
src=P/'Data/Turunan/Destinasi dan Jaringan/Maluku_Utara_Destinasi_Jaringan.gpkg';H=P/'Data/Turunan/Fasilitas Kesehatan'
district=gpd.read_file(src,layer='districts_BIG');poly=district[district.district=='Halmahera Utara'].geometry.iloc[0]
# OSM point records inspected via public OSM node endpoint and archived source. 
selected={
'HU035':(127.8534644,1.8215244,'OSM node 8849719118','https://www.openstreetmap.org/node/8849719118','Tanjung Bongo','Named tourism=attraction point; official alternate name Tj. Bongo.'),
'HU044':(127.8420249,1.5329565,'OSM node 5211606134','https://www.openstreetmap.org/node/5211606134','Lina crocodile lake','Named tourism=attraction point; geographic lake polygon is not used.'),
'HU045':(127.9464916,1.569529,'OSM node 5211606136','https://www.openstreetmap.org/node/5211606136','Paca lake recreation','Named tourism=attraction point; official 2022 launch corroborates identity.'),
'HU030':(128.01024281,1.73602546,'Overture Places 2026-12-16.0 / Meta','https://docs.overturemaps.org/guides/places/','Tanjung Pilawang','Overture ID e468bf0c-bb3b-4a40-af0c-890a5f1bd33d; exact headland name; beach class; confidence 0.698; second lower-confidence Pantai Pilawang pin not used.'),
}
# Other mapped named geographic features are context only; not known access points.
mall=Path('/Volumes/Data/DATA GIS/02 Geoplanning - Maluku Utara/Data Sumber/Vektor/maluku.gpkg')
ctx={}
for l,lookup in [('gis_osm_places_a_free',{'HU003':'Pulau Tagalaya','HU004':'Pulau Kakara Lamo','HU015':'Pulau Bobale','HU022':'Pulau Tuakara','HU023':'Pulau Doi'}),('gis_osm_water_a_free',{'HU046':'Danau Galela'})]:
 d=gpd.read_file(mall,layer=l,bbox=poly.bounds)
 for id,n in lookup.items():
  hits=d[d.name==n];assert len(hits)==1
  row=hits.iloc[0];pt=row.geometry.representative_point()
  ctx[id]=(pt.x,pt.y,'OSM geographic area',f'https://www.openstreetmap.org/{"relation" if str(row.osm_id) in {"12173415","22059154","7426292"} else "way"}/{row.osm_id}',n,'Context representative point only; not a verified visitor entrance or road origin.')
ctx['HU035']=(*selected.pop('HU035')[:5],'Named Tanjung Bongo attraction point is 4.43 m outside the archived district-land mask; no correction or route assigned.')
ctx['HU072']=(127.8791239,1.698949,'OSM volcano summit','https://www.openstreetmap.org/node/546079687','Gunung Dukono','Summit only, not verified tracking access point; no road route.')
# Candidate coordinates are disclosed in register with distinct non-computable status.
pending={'HU027':'Named Kupa-Kupa beach resort/cottages is not equivalent to public beach access; separate Overture beach pin conflicts with resort location.',
'HU028':'Overture named Pitu Beach confidence 0.610 below predeclared 0.65 screen; independent precise point not established.',
'HU034':'Candidate Lopon Beach spelling/identity uncertain and locality not independently reconciled.',
'HU032':'Candidate Pantai Pasir Panjang Ruko differs from official label Pantai Pasir Putih Panjang; no automatic join.'}
recs=list(csv.DictReader((D/'Official Halmahera Utara Destination Register.csv').open()));assert len(recs)==73
for r in recs:
 i=r['destination_id'];r.update({'coordinate_status':'unresolved_exact_location','longitude':None,'latitude':None,'coordinate_source':None,'coordinate_url':None,'mapped_name':None,'qa_note':pending.get(i,'No sufficiently specific matched point; no village coordinate substitution.')})
 if i in selected or i in ctx:
  x,y,s,u,n,note=(selected if i in selected else ctx)[i]
  if i in selected:assert poly.covers(Point(x,y)),(i,x,y)
  r.update({'coordinate_status':'matched_route_screen_candidate' if i in selected else 'context_only_not_route_origin','longitude':x,'latitude':y,'coordinate_source':s,'coordinate_url':u,'mapped_name':n,'qa_note':note})
df=pd.DataFrame(recs);df.to_csv(D/'Halmahera Utara Destination Coordinate Register.csv',index=False)
orig=gpd.GeoDataFrame([r for r in recs if r['coordinate_status']=='matched_route_screen_candidate'],geometry=[Point(r['longitude'],r['latitude']) for r in recs if r['coordinate_status']=='matched_route_screen_candidate'],crs='EPSG:4326').to_crs(METRIC)
roads=read(src,'roads_osm_motor_eligible');bound=read(src,'islands_BIG');fac=read(H/'Health Facilities Expanded.geojson')
print('Route-screen candidates',len(orig),'of',len(df),flush=True);prep=prepare_network(roads,bound)
results,report=run(orig,fac,roads,bound,'destination_id','facility_id','type',250,prepared=prep)
results=results.merge(df[['destination_id','name','coordinate_source','source_url']],on='destination_id',validate='many_to_one');results['inventory_tier']='expanded';results['district']='Halmahera Utara';results.to_csv(D/'Halmahera Utara Supplement Route Results.csv',index=False)
# Reconstruct selected path exactly as in primary atlas, including attachment gaps.
from shapely.geometry import mapping,MultiLineString
from shapely.ops import transform
from pyproj import Transformer
polylist,island_names,itree,G,segments,counters,strees=prep
tx=Transformer.from_crs(METRIC,'EPSG:4326',always_xy=True).transform
d={str(r.destination_id):r for _,r in orig.iterrows()};f={str(r.facility_id):r for _,r in fac.iterrows()};paths=[];connectors=[]
for _,r in results.iterrows():
 if not pd.notna(r.network_m):continue
 dr=d[r.destination_id];fr=f[r.network_facility_id];p=dr.geometry;fp=fr.geometry;i=island_id(p,itree,polylist)
 a=attachment(p,i,segments,strees,250);b=attachment(fp,i,segments,strees,250)
 di=int(strees[i].nearest(p));fi=int(strees[i].nearest(fp));dl=segments[i][di][0];fl=segments[i][fi][0];dp=dl.interpolate(dl.project(p));fq=fl.interpolate(fl.project(fp));opts=[]
 if di==fi:opts.append((abs(dl.project(p)-dl.project(fp))+a[-1]+b[-1],[]))
 for st,sa in [(a[0],a[2]),(a[1],a[3])]:
  for en,ea in [(b[0],b[2]),(b[1],b[3])]:
   try:
    cost,path=nx.bidirectional_dijkstra(G[i],st,en,weight='weight');opts.append((cost+sa+ea+a[-1]+b[-1],path))
   except nx.NetworkXNoPath:pass
 cost,path=min(opts,key=lambda z:z[0]);assert abs(cost-r.network_m)<1e-5
 pr={'destination_id':r.destination_id,'destination_name':dr['name'],'facility_class':r.facility_class,'facility_id':r.network_facility_id,'facility_name':fr['name'],'distance_km':r.network_m/1000,'status':r.status,'coordinate_source':dr.coordinate_source}
 paths.append({'type':'Feature','geometry':mapping(transform(tx,LineString([dp.coords[0],*path,fq.coords[0]]))),'properties':pr})
 connectors.append({'type':'Feature','geometry':mapping(transform(tx,MultiLineString([[p.coords[0],dp.coords[0]],[fq.coords[0],fp.coords[0]]]))),'properties':pr})
for name,features in [('Supplement Road Paths.geojson',paths),('Supplement Attachment Connectors.geojson',connectors)]:
 (D/name).write_text(json.dumps({'type':'FeatureCollection','features':features},ensure_ascii=False))
points=[]
for r in recs:
 if r['longitude'] is not None:points.append({'type':'Feature','geometry':mapping(Point(r['longitude'],r['latitude'])),'properties':r})
(D/'Supplement Study Locations.geojson').write_text(json.dumps({'type':'FeatureCollection','features':points},ensure_ascii=False))
(D/'Supplement QA.json').write_text(json.dumps({'official_list_count':73,'coordinate_status':df.coordinate_status.value_counts().to_dict(),'route_status_by_class':results.groupby(['facility_class','status']).size().to_dict().__str__(),'modeled_paths':len(paths),'note':'Separate exploratory supplement. Not pooled with 101 SISParnas origins; no current operation/clinical readiness claims.'},indent=2))
print(results[['destination_id','name','facility_class','network_facility_id','network_m','status']].to_string(index=False),flush=True)
