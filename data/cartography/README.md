# QGIS cartographic input notes

The standardized double-frame QGIS maps with boxed right-hand information panels use the public data in this repository, plus separately obtained archived OSM cartographic context. Run with QGIS Python bindings (tested with QGIS 4.4) and a headless Qt platform where appropriate. This rendering script does not re-run the accessibility model or require the archived BIG analytical land mask.

- `North Maluku Open Boundaries Aggregated.geojson`: ten district boundaries derived from geoBoundaries gbOpen IDN ADM2 (2020), BPS/WFP/OCHA, CC BY 3.0 IGO. Filtered by district name and joined to public summary counts. See the detailed map-source note for links and license.
- `Route Map Specifications.json`: map scope/facility class, verified origin count, and modeled count for all 22 primary route layouts.
- `Standard Map Index.json`: exported cartographic layout names, source notes, scale ratios and graticule intervals.
- `../Destination Map Index.csv`: D001–D101 as derived from the 101 validated SISParnas origins.

External inputs (not redistributed here): provide `JIA_OSM_GPKG` as the path to the archived December 2026 Maluku regional OSM-derived GeoPackage, prepared from Geofabrik Indonesia, with the layers `gis_osm_landuse_a_free`, `gis_osm_water_a_free`, `gis_osm_roads_free`, `gis_osm_waterways_free` and `gis_osm_places_free`; provide `JIA_OSM_NATIONAL` as the path to the archived OSM-derived Indonesian province GeoJSON with province field `Maluku Utara` (or code `ID_MU`). Source: © OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright. To reproduce exact appearance, use the same archived snapshots. Data from different dates will change the base context. The analysis itself remains unchanged.

Example (adapt QGIS paths to your installation):

```sh
export QT_QPA_PLATFORM=offscreen
export JIA_OSM_GPKG=/path/to/archived-maluku.gpkg
export JIA_OSM_NATIONAL=/path/to/archived-indonesia-provinces.geojson
export JIA_NORTH_ARROW=/path/to/qgis/svg/arrows/NorthArrow_04.svg
python scripts/create_standard_cartographic_atlas.py
```

The default output directory is `qgis-output/` beside the public site files; set `JIA_MAP_OUTPUT` to override. Set `JIA_QGIS_PREFIX` if needed for your installation. The rendering script and input data are provided for methodological transparency, not a medical-navigation system.
