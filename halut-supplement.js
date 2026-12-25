(async()=>{
 const e=id=>document.getElementById(id),mk=(tag,t)=>{const n=document.createElement(tag);n.textContent=t;return n;};
 const get=async name=>{const r=await fetch('data/halut/'+encodeURIComponent(name));if(!r.ok)throw Error('Missing '+name);return r.json()};
 const labels={matched_route_screen_candidate:'Matched route-screen candidate',context_only_not_route_origin:'Mapped context only; no route',unresolved_exact_location:'Location unresolved'};
 try{
 const [points,paths,connectors]=await Promise.all(['Supplement Study Locations.geojson','Supplement Road Paths.geojson','Supplement Attachment Connectors.geojson'].map(get));
 const map=L.map('halut-supp-map',{scrollWheelZoom:false}).setView([1.92,127.89],9);
 L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:18,attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'}).addTo(map);
 let g=L.featureGroup().addTo(map);let selected='';
 const detail=(p)=>{const b=document.createElement('div');b.append(mk('strong',p.name),mk('p',p.destination_id+' · '+labels[p.coordinate_status]),mk('p',p.qa_note));if(p.latitude!==null&&p.latitude!==''&&p.longitude!==null&&p.longitude!=='')b.append(mk('p',Number(p.latitude).toFixed(6)+', '+Number(p.longitude).toFixed(6)));const r=halutResults.filter(r=>r.destination_id===p.destination_id);for(const row of r)b.append(mk('p',(row.facility_class==='hospital_general'?'Hospital: ':'Puskesmas: ')+(row.network_m?Number(row.network_m/1000).toFixed(3)+' km · '+(publicStudyPoints.find(f=>f.id===row.network_facility_id)?.name||row.network_facility_id):'Unresolved route ('+row.status.replaceAll('_',' ')+')')));return b};
 function render(){
 g.clearLayers();const kind=e('halut-kind').value;
 const routes=paths.features.filter(f=>f.properties.facility_class===kind&&(!selected||f.properties.destination_id===selected));
 const con=connectors.features.filter(f=>f.properties.facility_class===kind&&(!selected||f.properties.destination_id===selected));
 L.geoJSON(routes,{style:{color:'#a64765',weight:4},onEachFeature:(f,l)=>l.bindPopup(()=>detail(halutRegister.find(r=>r.destination_id===f.properties.destination_id)))}).addTo(g);
 L.geoJSON(con,{style:{color:'#6c7980',dashArray:'4 4',weight:2}}).addTo(g);
 publicStudyPoints.filter(f=>f.district==='Halmahera Utara'&&f.kind===(kind==='hospital_general'?'General hospital':'Puskesmas')).forEach(p=>L.circleMarker([p.latitude,p.longitude],{radius:5,color:'#fff',fillColor:'#24416a',fillOpacity:1}).bindPopup(mk('strong',p.name)).addTo(g));
 L.geoJSON(points.features.filter(f=>!selected||f.properties.destination_id===selected),{pointToLayer:(f,l)=>L.circleMarker(l,{radius:6,color:'#fff',weight:1.5,fillColor:f.properties.coordinate_status==='matched_route_screen_candidate'?'#0b766e':'#999b9c',fillOpacity:1}),onEachFeature:(f,l)=>l.bindPopup(()=>detail(f.properties))}).addTo(g);
 if(selected){const f=points.features.find(f=>f.properties.destination_id===selected);if(f)map.setView([f.geometry.coordinates[1],f.geometry.coordinates[0]],12);e('halut-detail').replaceChildren(detail(halutRegister.find(r=>r.destination_id===selected)));}
 else {map.setView([1.91,127.88],9);e('halut-detail').replaceChildren(mk('p','Select a record to inspect the coordinate status and any modeled route. Blue markers show verified facilities; gray markers show context only.'));}
 e('halut-count').textContent=routes.length+' modeled '+(kind==='hospital_general'?'hospital':'Puskesmas')+' paths';e('halut-supp-map').dataset.routeCount=String(routes.length);
 }
 function table(){const q=e('halut-search').value.trim().toLowerCase(),rows=e('halut-rows');rows.replaceChildren();for(const p of halutRegister.filter(p=>(p.name+' '+p.category+' '+p.destination_id+' '+labels[p.coordinate_status]).toLowerCase().includes(q))){const tr=document.createElement('tr'),td=document.createElement('td'),b=mk('button',p.destination_id+' · '+p.name);b.className='route-pick';b.type='button';b.addEventListener('click',()=>{selected=p.destination_id;render()});td.append(b);tr.append(td,mk('td',p.category),mk('td',labels[p.coordinate_status]),mk('td',p.latitude===''?'—':Number(p.latitude).toFixed(6)+', '+Number(p.longitude).toFixed(6)),mk('td',p.qa_note));rows.append(tr)}}
 e('halut-kind').addEventListener('change',render);e('halut-search').addEventListener('input',table);e('halut-reset').addEventListener('click',()=>{selected='';e('halut-search').value='';table();render()});table();render();
 window.halutSupplementQA={records:halutRegister.length,points:points.features.length,routes:paths.features.length};
 }catch(err){e('halut-count').textContent='Supplement could not load; use the downloads below.';console.error(err)}
})();
