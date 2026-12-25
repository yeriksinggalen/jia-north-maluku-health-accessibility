"""Auditable same-island road-distance screening.
Run with QGIS bundled Python or Python environment with geopandas/shapely>=2, scipy, networkx.
No observed travel time, medical referral eligibility, emergency response, or service adequacy is inferred.
Input point IDs and class labels must be audited before execution. Road eligibility is explicitly
selected upstream; this script does not assume road-class names, nor invent missing geometries.
"""
import argparse, json, heapq, math, hashlib
from pathlib import Path
from collections import defaultdict
import pandas as pd
import numpy as np
import geopandas as gpd
import networkx as nx
from shapely import STRtree, prepare
from shapely.geometry import Point, LineString
from shapely.ops import unary_union
from pyproj import CRS, Geod

METRIC=CRS.from_proj4("+proj=aeqd +lat_0=0.5 +lon_0=128.3 +datum=WGS84 +units=m +no_defs")
GEOD=Geod(ellps="WGS84")

def iter_parts(g):
    if g is None or g.is_empty:return
    if g.geom_type in ('Polygon','LineString','Point'):yield g
    elif hasattr(g, 'geoms'):
        for p in g.geoms:yield from iter_parts(p)

def read(path, layer=None):
    d=gpd.read_file(path,layer=layer) if layer else gpd.read_file(path)
    if d.crs is None:raise ValueError(f'Missing CRS: {path}')
    return d.to_crs(METRIC)

def island_inventory(boundaries):
    """Dissolve verified terrestrial boundaries into contiguous island polygons.
    The IDs are deterministic geometry-based analytical units, not official island names."""
    if 'island_id' in boundaries.columns and boundaries['island_id'].notna().all() and boundaries['island_id'].is_unique and (boundaries.geometry.geom_type=='Polygon').all():
        return list(boundaries.geometry), boundaries['island_id'].astype(str).tolist()
    merged=unary_union([g for g in boundaries.geometry if g is not None and not g.is_empty])
    polys=[p for p in iter_parts(merged) if p.geom_type=='Polygon']
    polys.sort(key=lambda p:(-p.area,round(p.centroid.x),round(p.centroid.y)))
    return polys,[f'MU{i+1:04d}' for i in range(len(polys))]

def island_id(point,tree,polys):
    ix=tree.query(point,predicate='covered_by')
    if len(ix)!=1:return None
    return int(ix[0])

def quant(pt):
    # 0.1 m node quantization, no planar noding at arbitrary line crossings.
    return (round(pt[0],1),round(pt[1],1))

def build_graph(roads,polys,tree):
    # Each source line is broken at its documented vertices only. Intersecting lines without
    # a shared source vertex remain separate; this avoids false grade-separated junctions.
    graphs=defaultdict(nx.Graph); segments=defaultdict(list)
    counters=defaultdict(int)
    buffered = {}
    for geom in roads.geometry:
        for ln in iter_parts(geom):
            if ln.geom_type!='LineString':continue
            coords=list(ln.coords)
            for a,b in zip(coords,coords[1:]):
                u,v=quant(a),quant(b)
                if u==v:continue
                line=LineString([a[:2],b[:2]])
                i=island_id(line.interpolate(.5, normalized=True),tree,polys)
                if i is not None and i not in buffered:
                    buffered[i] = polys[i].buffer(20)
                    prepare(buffered[i])
                if i is None or not buffered[i].covers(line):
                    counters['shoreline_or_outside_segments']+=1;continue
                G=graphs[i];w=float(line.length)
                if not G.has_edge(u,v) or w<G[u][v]['weight']:
                    G.add_edge(u,v,weight=w)
                segments[i].append((line,u,v))
                counters['accepted_segments']+=1
    return graphs,segments,counters

def attachment(p,i,segments,trees,max_snap):
    if i is None or i not in trees:return None
    k=int(trees[i].nearest(p))
    line,u,v=segments[i][k]
    gap=float(line.distance(p))
    if gap>max_snap:return None
    along=float(line.project(p))
    return (u,v,along,float(line.length)-along,gap)

def multi_source(G,seeds):
    """Distance + source label per reachable node; stable deterministic tie handling."""
    dist={}; ids={}; q=[]
    for node,cost,label in seeds:
        prev=(dist.get(node,math.inf),ids.get(node,'\uffff'))
        if (cost,label)<prev:
            dist[node]=cost;ids[node]=label;heapq.heappush(q,(cost,label,node))
    while q:
        d,label,u=heapq.heappop(q)
        if (d,label)!=(dist[u],ids[u]):continue
        for v,attrs in G[u].items():
            nd=d+attrs['weight']
            if (nd,label)<(dist.get(v,math.inf),ids.get(v,'\uffff')):
                dist[v]=nd;ids[v]=label;heapq.heappush(q,(nd,label,v))
    return dist,ids

def prepare_network(roads,boundaries):
    polys,island_names=island_inventory(boundaries);itree=STRtree(polys)
    G,segments,counters=build_graph(roads,polys,itree)
    strees={i:STRtree([r[0] for r in seg]) for i,seg in segments.items()}
    return polys,island_names,itree,G,segments,counters,strees

def run(dest,fac,roads,boundaries,id_col,fac_id_col,kind_col,max_snap,prepared=None):
    assert dest[id_col].notna().all() and dest[id_col].astype(str).is_unique
    assert fac[fac_id_col].notna().all() and fac[fac_id_col].astype(str).is_unique
    assert fac[kind_col].notna().all()
    for d in (dest,fac):
        assert (d.geometry.geom_type=='Point').all()
    polys,island_names,itree,G,segments,counters,strees=prepared if prepared is not None else prepare_network(roads,boundaries)
    frows=defaultdict(list);seedmap=defaultdict(list);counts=defaultdict(int)
    for _,row in fac.iterrows():
        p=row.geometry;i=island_id(p,itree,polys)
        kind=str(row[kind_col]);name=str(row[fac_id_col])
        if i is None:counts['facility_unassigned_island']+=1;continue
        a=attachment(p,i,segments,strees,max_snap)
        frows[i,kind].append((name,p,a))
        if a:
            u,v,x,y,gap=a
            seedmap[i,kind].extend(((u,x+gap,name),(v,y+gap,name)))
        else:counts['facility_no_road_snap']+=1
    distances={key:multi_source(G[key[0]],seeds) for key,seeds in seedmap.items()}
    result=[];kinds=sorted(fac[kind_col].astype(str).unique())
    for _,row in dest.iterrows():
        p=row.geometry;i=island_id(p,itree,polys);a=attachment(p,i,segments,strees,max_snap)
        for kind in kinds:
            r={'destination_id':str(row[id_col]),'facility_class':kind,'island_id':None if i is None else island_names[i],
               'same_island_inventory_count':len(frows[i,kind]),'snap_limit_m':max_snap,
               'destination_snap_m':None if not a else a[-1],
               'nearest_geographic_facility_id':None,'geographic_m':None,
               'network_facility_id':None,'network_m':None,'status':None}
            if i is None:r['status']='island_unresolved'
            elif not frows[i,kind]:r['status']='no_verified_facility_on_island'
            else:
                nearest=min((float(p.distance(f)),fid) for fid,f,_ in frows[i,kind])
                r['geographic_m'],r['nearest_geographic_facility_id']=nearest
                if not a:r['status']='destination_snap_unresolved'
                elif (i,kind) not in distances:r['status']='facility_snap_unresolved'
                else:
                    dist,ids=distances[i,kind];u,v,x,y,gap=a;options=[]
                    for n,along in ((u,x),(v,y)):
                        if n in dist:options.append((dist[n]+along+gap,ids[n]))
                    # Correct same-edge case: connecting two projected endpoints via an intervening vertex
                    # overestimates distance when both lie on same segment; compare direct segment traversal.
                    destseg=int(strees[i].nearest(p))
                    line=segments[i][destseg][0]
                    for fid,fp,fa in frows[i,kind]:
                        if fa and int(strees[i].nearest(fp))==destseg:
                            options.append((abs(line.project(p)-line.project(fp))+gap+fa[-1],fid))
                    if options:
                        r['network_m'],r['network_facility_id']=min(options);r['status']='modeled_network_distance'
                    else:r['status']='disconnected_verified_network'
            result.append(r)
    df=pd.DataFrame(result)
    # Triangle-inequality check for the same-island inventory: graph distance including connectors
    # must not be materially shorter than geographic minimum. Rounding of source vertices can introduce
    # sub-meter numerical error. Do not silently clamp or discard violations.
    valid=df.network_m.notna() & df.geographic_m.notna()
    violations=df.loc[valid & (df.network_m+1 < df.geographic_m)]
    if len(violations):raise RuntimeError(f'{len(violations)} distance inequality violations')
    report={'island_polygons':len(polys),'destinations':len(dest),'facilities':len(fac),
            'classes':kinds,'network_nodes':sum(g.number_of_nodes() for g in G.values()),
            'network_edges':sum(g.number_of_edges() for g in G.values()),
            **counters,**counts,'distance_inequality_violations':len(violations),
            'status_counts':df.status.value_counts().to_dict(),
            'metric_crs':METRIC.to_string(),'shoreline_tolerance_m':20,'quantization_m':0.1,
            'graph_direction':'undirected screening; not navigation or emergency service time'}
    return df,report

def main():
    p=argparse.ArgumentParser()
    for field in ('dest','fac','roads','boundaries'):
        p.add_argument('--'+field,required=True);p.add_argument('--'+field+'-layer')
    p.add_argument('--dest-id',required=True);p.add_argument('--fac-id',required=True)
    p.add_argument('--fac-class',required=True);p.add_argument('--snap',type=float,nargs='+',default=[100,250,500])
    p.add_argument('--out',required=True)
    a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    frames=[read(getattr(a,f),getattr(a,f+'_layer')) for f in ('dest','fac','roads','boundaries')]
    all_rows=[];reports=[]
    prepared=prepare_network(frames[2],frames[3])
    for s in a.snap:
        data,report=run(*frames,a.dest_id,a.fac_id,a.fac_class,s,prepared=prepared)
        all_rows.append(data);reports.append({'snap_m':s,**report})
    pd.concat(all_rows,ignore_index=True).to_csv(out/'Destination Accessibility.csv',index=False)
    (out/'Accessibility QA.json').write_text(json.dumps(reports,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
