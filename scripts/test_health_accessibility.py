"""Synthetic fixture tests; no simulated results enter manuscript."""
from health_accessibility import *
from shapely.geometry import Polygon
def gdf(rows):return gpd.GeoDataFrame(rows,geometry='geometry',crs=METRIC)
b=gdf([{'geometry':Polygon([(-10,-100),(1000,-100),(1000,100),(-10,100)])},{'geometry':Polygon([(2000,-100),(3000,-100),(3000,100),(2000,100)])}])
r=gdf([{'geometry':LineString([(0,0),(100,0),(200,0),(300,0)])},{'geometry':LineString([(500,0),(600,0)])},{'geometry':LineString([(2100,0),(2200,0)])}])
d=gdf([{'id':'A','geometry':Point(30,10)},{'id':'B','geometry':Point(550,0)},{'id':'C','geometry':Point(2150,0)},{'id':'D','geometry':Point(100,95)},{'id':'E','geometry':Point(1500,0)}])
f=gdf([{'id':'p1','cls':'PHC','geometry':Point(60,10)},{'id':'h1','cls':'Hospital','geometry':Point(280,0)}])
data,report=run(d,f,r,b,'id','id','cls',20)
x=data.set_index(['destination_id','facility_class'])
assert abs(x.loc[('A','PHC'),'network_m']-50)<1e-6
assert abs(x.loc[('A','PHC'),'geographic_m']-30)<1e-6
assert abs(x.loc[('A','Hospital'),'network_m']-260)<1e-6
assert x.loc[('B','PHC'),'status']=='disconnected_verified_network'
assert x.loc[('C','PHC'),'status']=='no_verified_facility_on_island'
assert x.loc[('D','PHC'),'status']=='destination_snap_unresolved'
assert x.loc[('E','PHC'),'status']=='island_unresolved'
assert report['distance_inequality_violations']==0
print("PASS 8 assertions; synthetic tests; not empirical results")
