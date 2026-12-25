(async function(){
 const $=id=>document.getElementById(id);
 const get=async name=>{const r=await fetch('data/'+encodeURIComponent(name));if(!r.ok)throw Error(name+' '+r.status);return r.json()};
 const statusLabel={modeled_network_distance:'Modeled route',no_verified_facility_on_island:'No verified facility in study island inventory',destination_snap_unresolved:'Origin road attachment unresolved',facility_snap_unresolved:'Facility road attachment unresolved',disconnected_verified_network:'Disconnected modeled network',island_unresolved:'Land-part assignment unresolved'};
 const fmt=x=>x==null?'—':Number(x).toFixed(3)+' km';
 const color=x=>x<=5?'#0b766e':x<=10?'#5179b5':x<=20?'#d48b24':'#a64765';
 const safe=(tag,txt)=>{const e=document.createElement(tag);e.textContent=txt;return e};
 try{
 const [origins,paths,connectors]=await Promise.all(['Destination Route Status.geojson','Nearest Facility Road Paths.geojson','Model Attachment Connectors.geojson'].map(get));
 if(origins.features.length!==202||paths.features.length!==97||connectors.features.length!==97)throw Error('Unexpected route inventory');
 const map=L.map('route-map',{scrollWheelZoom:false}).setView([0.25,128.05],7);
 L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:18,attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'}).addTo(map);
 let group=L.featureGroup().addTo(map);
 const sourceById=new Map(publicStudyPoints.map(p=>[p.id,p]));
 const selected=()=>[...origins.features].filter(f=>f.properties.facility_class===$('route-kind').value && (!$('route-district').value||f.properties.district===$('route-district').value));
 const details=(p)=>{
  const box=document.createElement('div');const origin=sourceById.get(p.destination_id),fac=sourceById.get(p.facility_id);
  box.append(safe('strong',(destinationMapIDs[p.destination_id]?destinationMapIDs[p.destination_id]+' · ':'')+p.destination_name),safe('p',p.district),safe('p',statusLabel[p.status]||p.status),safe('p','Nearest modeled facility: '+(p.facility_name||'Unresolved')),safe('p','Total modeled distance: '+fmt(p.distance_km)));
  if(origin)box.append(safe('p','Origin: '+origin.latitude.toFixed(6)+', '+origin.longitude.toFixed(6)));
  if(fac)box.append(safe('p','Facility: '+fac.latitude.toFixed(6)+', '+fac.longitude.toFixed(6)));
  box.append(safe('small','Expanded inventory · 250 m attachment · same-land-part road screen; not current navigation'));
  return box;
 };
 function setDetail(p){$('route-detail').replaceChildren(details(p))}
 function populate(){
  const sel=$('route-origin'),old=sel.value;sel.replaceChildren(new Option('All destinations',''));
  for(const f of selected().sort((a,b)=>a.properties.destination_name.localeCompare(b.properties.destination_name)))sel.add(new Option((destinationMapIDs[f.properties.destination_id]?destinationMapIDs[f.properties.destination_id]+' · ':'')+f.properties.destination_name,f.properties.destination_id));
  if([...sel.options].some(o=>o.value===old))sel.value=old;
 }
 function update(){
  group.clearLayers();const all=selected(),id=$('route-origin').value,filtered=all.filter(f=>!id||f.properties.destination_id===id),ids=new Set(filtered.map(f=>f.properties.destination_id));
  const isNotAssessed=$('route-district').value==='Halmahera Utara';
  const matches=f=>f.properties.facility_class===$('route-kind').value&&ids.has(f.properties.destination_id);
  const rp=paths.features.filter(matches),rc=connectors.features.filter(matches),facIds=new Set(rp.map(f=>f.properties.facility_id));
  L.geoJSON(rp,{style:f=>({color:color(f.properties.distance_km),weight:id?4:2.5,opacity:0.9}),onEachFeature:(f,l)=>{l.bindPopup(()=>details(f.properties));l.on('click',()=>setDetail(f.properties))}}).addTo(group);
  L.geoJSON(rc,{style:{color:'#687c89',weight:2,dashArray:'4 4'}}).addTo(group);
  if(isNotAssessed){for(const p of publicStudyPoints.filter(p=>p.district==='Halmahera Utara'&&p.kind===($('route-kind').value==='hospital_general'?'General hospital':'Puskesmas')))facIds.add(p.id)}
  for(const i of facIds){const p=sourceById.get(i);if(p)L.circleMarker([p.latitude,p.longitude],{radius:6,color:'#fff',weight:1.5,fillColor:'#1d3557',fillOpacity:1}).bindPopup(safe('strong',p.name)).addTo(group)}
  L.geoJSON(filtered,{pointToLayer:(f,ll)=>L.circleMarker(ll,{radius:5,color:'#fff',weight:1.5,fillColor:f.properties.distance_km==null?'#8e9aa1':color(f.properties.distance_km),fillOpacity:1}),onEachFeature:(f,l)=>{l.bindPopup(()=>details(f.properties));l.on('click',()=>setDetail(f.properties))}}).addTo(group);
  $('route-count').textContent=isNotAssessed?'Not assessed — no SISParnas origin records':rp.length+' / '+filtered.length+' modeled origins';
  $('route-detail').replaceChildren(safe('p',id?'Selected destination details appear below.':'Select a destination, route, or marker to see the modeled distance and facility.'));
  if(id&&filtered[0])setDetail(filtered[0].properties);
  if(isNotAssessed)$('route-detail').replaceChildren(safe('p','The archived 2026 district query returned no SISParnas destination records. '+facIds.size+' verified facility locations are shown for context only; no route distance can be calculated. This is not evidence that tourism destinations or services are absent.'));
  const table=$('route-rows');table.replaceChildren();if(isNotAssessed){const tr=document.createElement('tr'),td=safe('td','No recorded origins in archived SISParnas inventory; not assessed.');td.colSpan=4;tr.append(td);table.append(tr)}
  for(const f of filtered){const p=f.properties,tr=document.createElement('tr'),td=document.createElement('td'),b=safe('button',(destinationMapIDs[p.destination_id]?destinationMapIDs[p.destination_id]+' · ':'')+p.destination_name);b.type='button';b.className='route-pick';b.addEventListener('click',()=>{$('route-origin').value=p.destination_id;update()});td.append(b);tr.append(td,safe('td',p.facility_name||'—'),safe('td',fmt(p.distance_km)),safe('td',statusLabel[p.status]||p.status));table.append(tr)}
  if(group.getBounds().isValid())map.fitBounds(group.getBounds(),{padding:[20,20],maxZoom:13});
  $('route-map').dataset.routeCount=String(rp.length);$('route-map').dataset.originCount=String(filtered.length);
 }
 for(const d of [...new Set([...origins.features.map(f=>f.properties.district),'Halmahera Utara'])].sort())$('route-district').add(new Option(d,d));
 $('route-kind').addEventListener('change',()=>{populate();update()});$('route-district').addEventListener('change',()=>{populate();update()});$('route-origin').addEventListener('change',update);
 $('route-reset').addEventListener('click',()=>{$('route-kind').value='hospital_general';$('route-district').value='';$('route-origin').value='';populate();update()});
 populate();update();$('route-loading').hidden=true;window.jiaRouteQA={origins:origins.features.length,paths:paths.features.length,connectors:connectors.features.length};
 }catch(err){$('route-loading').textContent='Route data could not load. Download the source files below.';console.error(err)}
})();
