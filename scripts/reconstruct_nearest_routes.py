"""Reconstruct exact selected facility routes from the unchanged 250 m expanded scenario.
Route costs include both straight-line attachment gaps. Geometric coordinates are rounded
at graph vertices to 0.1 m (as in the screening); route shapes are illustrative, not navigation.
Road graph derived from OSM, ODbL. No restricted boundary geometry is exported.
"""
from health_accessibility import *
from shapely.geometry import MultiLineString, mapping
from shapely.ops import transform
from pyproj import Transformer
P=Path(__file__).resolve().parent.parent
D=P/'Data/Turunan/Destinasi dan Jaringan/Maluku_Utara_Destinasi_Jaringan.gpkg'
H=P/'Data/Turunan/Fasilitas Kesehatan'
O=P/'Data/Turunan/Nearest Facility Routes';O.mkdir(exist_ok=True)
base=pd.read_csv(P/'Data/Turunan/Accessibility Verified Screening/Destination Accessibility Screening.csv',dtype={'destination_id':str,'network_facility_id':str})
base=base[(base.facility_inventory_tier=='expanded')&(base.snap_limit_m==250)].copy()
assert len(base)==202 and base.network_m.notna().sum()==97
dest=read(D,'sisparnas_strict');fac=read(H/'Health Facilities Expanded.geojson')
print('Rebuilding audited graph',flush=True)
polys,island_names,itree,G,segments,counters,strees=prepare_network(read(D,'roads_osm_motor_eligible'),read(D,'islands_BIG'))
d={str(r.destination_id):r for _,r in dest.iterrows()};f={str(r.facility_id):r for _,r in fac.iterrows()}
features=[];connectors=[];origins=[];qa=[]
tx=Transformer.from_crs(METRIC,'EPSG:4326',always_xy=True).transform
def prop(r,dr,fr=None):
 return {'destination_id':r.destination_id,'destination_name':str(dr['name']),'district':r.district,'facility_class':r.facility_class,'facility_id':str(r.network_facility_id) if fr is not None else None,'facility_name':str(fr['name']) if fr is not None else None,'distance_km':float(r.network_m)/1000 if fr is not None else None,'status':r.status,'inventory_tier':'expanded','snap_limit_m':250}
def feature(g,p):return {'type':'Feature','geometry':mapping(transform(tx,g)),'properties':p}
for _,r in base.iterrows():
 dr=d[r.destination_id];p=dr.geometry
 if not pd.notna(r.network_m):
  origins.append(feature(p,prop(r,dr)));continue
 fr=f[r.network_facility_id];fp=fr.geometry;pr=prop(r,dr,fr);origins.append(feature(p,pr))
 i=island_id(p,itree,polys);assert i==island_id(fp,itree,polys)
 a=attachment(p,i,segments,strees,250);b=attachment(fp,i,segments,strees,250);assert a and b
 di=int(strees[i].nearest(p));fi=int(strees[i].nearest(fp))
 dl=segments[i][di][0];fl=segments[i][fi][0]
 dp=dl.interpolate(dl.project(p));fq=fl.interpolate(fl.project(fp))
 options=[]
 if di==fi:options.append((abs(dl.project(p)-dl.project(fp))+a[-1]+b[-1],[],True))
 for start,sa in [(a[0],a[2]),(a[1],a[3])]:
  for end,ea in [(b[0],b[2]),(b[1],b[3])]:
   try:
    dd,path=nx.bidirectional_dijkstra(G[i],start,end,weight='weight')
    options.append((dd+sa+ea+a[-1]+b[-1],path,False))
   except nx.NetworkXNoPath:pass
 dist,path,direct=min(options,key=lambda v:v[0]);err=abs(dist-r.network_m)
 assert err<.00001,(r.destination_id,r.facility_class,dist,r.network_m)
 coords=[dp.coords[0],*path,fq.coords[0]]
 if len(set(coords))==1:coords.append(coords[-1])
 pr.update({'origin_connector_m':a[-1],'facility_connector_m':b[-1],'recomputed_distance_m':dist})
 features.append(feature(LineString(coords),pr))
 connectors.append(feature(MultiLineString([[p.coords[0],dp.coords[0]],[fq.coords[0],fp.coords[0]]]),pr))
 qa.append({**pr,'absolute_cost_difference_m':err,'road_geometry_length_m':LineString(coords).length,'direct_same_segment':direct})
 print(r.facility_class,r.destination_id,round(dist/1000,3),flush=True)
def write(fn,items):
 (O/fn).write_text(json.dumps({'type':'FeatureCollection','features':items},ensure_ascii=False,separators=(',',':')))
write('Nearest Facility Road Paths.geojson',features);write('Model Attachment Connectors.geojson',connectors);write('Destination Route Status.geojson',origins)
pd.DataFrame(qa).to_csv(O/'Nearest Facility Route Verification.csv',index=False)
print('Verified',len(qa),'routes; max cost difference m:',max(q['absolute_cost_difference_m'] for q in qa),flush=True)
