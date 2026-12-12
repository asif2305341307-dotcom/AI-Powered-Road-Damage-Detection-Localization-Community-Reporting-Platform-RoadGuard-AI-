"""Google Maps (JavaScript API) pages rendered inside Streamlit via components.html.

Needs a Google Maps API key with these APIs enabled: Maps JavaScript API and Directions API.
Google requires a billing account for keys. Restrict the key to http://localhost:* so it
cannot be reused elsewhere.
"""
import json

COLORS = {"Pending Review": "#F59E0B", "Verified": "#DC2626", "In Progress": "#2563EB",
          "Resolved": "#16A34A", "Rejected": "#9CA3AF"}


def _data(reports, labels):
    rows = [{
        "id": r["id"], "lat": r["lat"], "lon": r["lon"], "status": r["status"],
        "label": labels.get(r.get("final_label") or r.get("ai_label"), "Unclassified"),
        "color": COLORS.get(r["status"], "#F59E0B"),
    } for r in reports]
    return json.dumps(rows).replace("</", "<\\/")


def _script_tag(key, extra=""):
    return (f'<script async src="https://maps.googleapis.com/maps/api/js?key={key}'
            f'{extra}&callback=initMap"></script>')


_COMMON = """
<style>
body{margin:0;font-family:Inter,Arial,sans-serif}
#map{height:__H__px;border-radius:12px}
.bar{display:flex;gap:8px;margin-bottom:10px;flex-wrap:wrap}
.bar input{flex:1;min-width:180px;padding:10px 12px;border:1px solid #cbd2e0;border-radius:8px;font-size:15px}
.bar button{padding:10px 18px;border:0;border-radius:8px;background:#F59E0B;color:#0B1220;font-weight:700;cursor:pointer}
.verdict{padding:12px 14px;border-radius:10px;margin:10px 0;font-size:15px;line-height:1.4}
.opt{display:block;width:100%;text-align:left;margin:6px 0;padding:10px 12px;border:2px solid #d5dbe8;
  border-radius:10px;background:#fff;cursor:pointer;font-size:14px}
.opt.sel{border-color:#0B1220;background:#F1F4FA}
</style>
"""

_MARKER_JS = """
function mk(d,big){return new google.maps.Marker({position:{lat:d.lat,lng:d.lon},map:map,title:d.id,
 icon:{path:google.maps.SymbolPath.CIRCLE,scale:big?13:9,fillColor:d.color,fillOpacity:.95,strokeColor:'#0B1220',strokeWeight:2}});}
function tip(m,d){m.addListener('click',function(){info.setContent('<b>'+d.id+'</b><br>'+d.label+'<br>'+d.status);info.open(map,m);});}
window.gm_authFailure=function(){document.getElementById('map').innerHTML=
 '<p style="padding:20px">Google Maps could not load. Check the API key, billing, and that the Maps JavaScript API is enabled.</p>';};
"""


def reports_html(reports, labels, key, height=560):
    body = f"""{_COMMON.replace('__H__', str(height))}
<div id="map"></div>
<script>
const DATA={_data(reports, labels)};
let map, info;
{_MARKER_JS}
function initMap(){{
  map=new google.maps.Map(document.getElementById('map'),{{center:{{lat:23.8103,lng:90.4125}},zoom:12}});
  info=new google.maps.InfoWindow(); const b=new google.maps.LatLngBounds();
  DATA.forEach(function(d){{const m=mk(d,false);tip(m,d);b.extend(m.getPosition());}});
  if(DATA.length){{map.fitBounds(b); if(DATA.length===1) map.setZoom(16);}}
}}
</script>
{_script_tag(key)}"""
    return body


def route_html(reports, labels, key, height=520):
    """Route planner using the NEW Routes library (Route.computeRoutes).
    Counts reported damage within about 45 m of each route. Needs the Routes API enabled."""
    return f"""{_COMMON.replace('__H__', str(height))}
<div class="bar">
  <input id="from" placeholder="From (place or address)">
  <input id="to" placeholder="To (place or address)">
  <button id="go">Check route</button>
</div>
<div id="out"></div>
<div id="map"></div>
<script>
const DATA={_data(reports, labels)};
let map, info, mks=[], lines=[], last=null;
{_MARKER_JS}
function drawMarkers(near){{
  mks.forEach(function(m){{m.setMap(null);}}); mks=[];
  DATA.forEach(function(d){{const m=mk(d,near.indexOf(d.id)>=0); tip(m,d); mks.push(m);}});
}}
function d2seg(p,a,b){{
  const k=Math.cos(p.lat*Math.PI/180), R=111320;
  const px=(p.lng-a.lng)*k*R, py=(p.lat-a.lat)*R, bx=(b.lng-a.lng)*k*R, by=(b.lat-a.lat)*R;
  const L=bx*bx+by*by; let t=L?((px*bx+py*by)/L):0; t=Math.max(0,Math.min(1,t));
  return Math.hypot(px-t*bx,py-t*by);
}}
function nearOn(path){{
  return DATA.filter(function(d){{
    if(d.status==='Resolved') return false;
    const p={{lat:d.lat,lng:d.lon}};
    for(let i=1;i<path.length;i++){{ if(d2seg(p,path[i-1],path[i])<=45) return true; }}
    return false;
  }});
}}
function nVer(n){{return n.filter(function(d){{return d.status==='Verified'||d.status==='In Progress';}}).length;}}
function verdict(n){{
  const v=nVer(n), u=n.length-v;
  if(v>0) return ['#FDE8E8','#7F1D1D','Verified road damage on this route: '+v+' (plus '+u+' unverified)'];
  if(u>0) return ['#FEF3C7','#78350F','No verified damage, but '+u+' unverified report(s) near this route'];
  return ['#DCFCE7','#14532D','No reported damage along this route'];
}}
function show(i){{
  const near=last.nears[i], path=last.paths[i];
  lines.forEach(function(l,k){{l.setOptions({{strokeColor:k===i?'#0B5FFF':'#9AA7BD',strokeWeight:k===i?7:4,zIndex:k===i?2:1}});}});
  const b=new google.maps.LatLngBounds(); path.forEach(function(p){{b.extend(p);}}); map.fitBounds(b);
  drawMarkers(near.map(function(d){{return d.id;}}));
  const vd=verdict(near), v=document.getElementById('v');
  v.style.cssText='background:'+vd[0]+';color:'+vd[1];
  v.textContent=vd[2]+'. Reports within about 45 m of the route are enlarged.';
  Array.prototype.forEach.call(document.getElementsByClassName('opt'),function(e,k){{e.className='opt'+(k===i?' sel':'');}});
}}
async function go(){{
  const o=document.getElementById('from').value.trim(), d=document.getElementById('to').value.trim();
  const out=document.getElementById('out'); if(!o||!d){{out.textContent='Enter both places.';return;}}
  out.textContent='Finding routes...';
  try{{
    const RouteCls=(google.maps.routes&&google.maps.routes.Route)||(await google.maps.importLibrary('routes')).Route;
    const res=await RouteCls.computeRoutes({{origin:o,destination:d,travelMode:'DRIVING',
      computeAlternativeRoutes:true,fields:['path','distanceMeters','durationMillis']}});
    const routes=res.routes||[];
    if(!routes.length){{out.textContent='No route found. Check the place names.';return;}}
    lines.forEach(function(l){{l.setMap(null);}});
    const paths=routes.map(function(r){{return r.path.map(function(p){{return {{lat:p.lat,lng:p.lng}};}});}});
    lines=paths.map(function(p){{return new google.maps.Polyline({{path:p,map:map,strokeColor:'#9AA7BD',strokeWeight:4}});}});
    const nears=paths.map(nearOn); last={{nears:nears,paths:paths}};
    let html='<div id="v" class="verdict"></div>', best=0;
    routes.forEach(function(r,i){{
      html+='<button class="opt" onclick="show('+i+')"><b>Route '+(i+1)+'</b> · '+(r.distanceMeters/1000).toFixed(1)+' km · '+
            Math.round(r.durationMillis/60000)+' min · '+nears[i].length+' damage report(s), '+nVer(nears[i])+' verified</button>';
      if(nVer(nears[i])<nVer(nears[best])) best=i;
    }});
    out.innerHTML=html; show(best);
  }}catch(e){{
    out.textContent='Could not get a route: '+(e&&e.message?e.message:e)+'. Check that the Routes API is enabled for your key.';
  }}
}}
function initMap(){{
  map=new google.maps.Map(document.getElementById('map'),{{center:{{lat:23.8103,lng:90.4125}},zoom:12}});
  info=new google.maps.InfoWindow(); drawMarkers([]); document.getElementById('go').onclick=go;
}}
</script>
{_script_tag(key, "&libraries=routes")}"""


def picker_html(key, height=380):
    """Click the map to read coordinates; copy them into the latitude/longitude fields."""
    return f"""{_COMMON.replace('__H__', str(height))}
<div class="bar"><input id="c" readonly placeholder="Click the map to get coordinates">
<button onclick="var e=document.getElementById('c');e.select();document.execCommand('copy');">Copy</button></div>
<div id="map"></div>
<script>
let map, pin;
window.gm_authFailure=function(){{document.getElementById('map').innerHTML='<p style="padding:20px">Google Maps could not load. Check the API key.</p>';}};
function initMap(){{
  map=new google.maps.Map(document.getElementById('map'),{{center:{{lat:23.8103,lng:90.4125}},zoom:13}});
  map.addListener('click',function(ev){{
    const la=ev.latLng.lat().toFixed(6), lo=ev.latLng.lng().toFixed(6);
    if(pin) pin.setMap(null); pin=new google.maps.Marker({{position:ev.latLng,map:map}});
    document.getElementById('c').value=la+', '+lo;
  }});
}}
</script>
{_script_tag(key)}"""


# ======================================================================
# FREE, NO-KEY, NO-CARD maps: OpenStreetMap tiles + Leaflet.
# Routing uses the public OSRM demo server, place search uses OSM Nominatim.
# Both are free community services meant for light use (demos); do not rely on them for heavy traffic.
# ======================================================================
_OSM_HEAD = """
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
"""

_OSM_INIT = """
const map=L.map('map').setView([23.8103,90.4125],12);
L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,
  attribution:'&copy; OpenStreetMap contributors'}).addTo(map);
"""

_OSM_MARKERS = """
let mks=[];
function drawMarkers(near){
  mks.forEach(function(m){m.remove();}); mks=[];
  DATA.forEach(function(d){
    const big=near.indexOf(d.id)>=0;
    const m=L.circleMarker([d.lat,d.lon],{radius:big?12:8,color:'#0B1220',weight:2,fillColor:d.color,fillOpacity:.95})
      .addTo(map).bindPopup('<b>'+d.id+'</b><br>'+d.label+'<br>'+d.status);
    mks.push(m);
  });
}
"""


def osm_reports_html(reports, labels, height=560):
    js = ("<script>\nconst DATA=__DATA__;\n" + _OSM_INIT + _OSM_MARKERS +
          "drawMarkers([]);\nif(DATA.length){map.fitBounds(DATA.map(function(d){return [d.lat,d.lon];}),{maxZoom:16,padding:[30,30]});}\n</script>")
    return (_COMMON.replace('__H__', str(height)) + _OSM_HEAD + '<div id="map"></div>' +
            js.replace("__DATA__", _data(reports, labels)))


def osm_picker_html(height=380):
    js = """<script>
""" + _OSM_INIT + """
let pin=null;
map.on('click',function(ev){
  const la=ev.latlng.lat.toFixed(6), lo=ev.latlng.lng.toFixed(6);
  if(pin) pin.remove(); pin=L.marker(ev.latlng).addTo(map);
  document.getElementById('c').value=la+', '+lo;
});
</script>"""
    return (_COMMON.replace('__H__', str(height)) + _OSM_HEAD +
            '<div class="bar"><input id="c" readonly placeholder="Click the map to get coordinates">'
            '<button onclick="var e=document.getElementById(\'c\');e.select();document.execCommand(\'copy\');">Copy</button></div>'
            '<div id="map"></div>' + js)


_OSM_ROUTE_JS = """
const DATA=__DATA__;
""" + _OSM_INIT + _OSM_MARKERS + """
let lines=[], last=null;
function d2seg(p,a,b){
  const k=Math.cos(p.lat*Math.PI/180), R=111320;
  const px=(p.lng-a.lng)*k*R, py=(p.lat-a.lat)*R, bx=(b.lng-a.lng)*k*R, by=(b.lat-a.lat)*R;
  const L2=bx*bx+by*by; let t=L2?((px*bx+py*by)/L2):0; t=Math.max(0,Math.min(1,t));
  return Math.hypot(px-t*bx,py-t*by);
}
function nearOn(path){
  return DATA.filter(function(d){
    if(d.status==='Resolved') return false;
    const p={lat:d.lat,lng:d.lon};
    for(let i=1;i<path.length;i++){ if(d2seg(p,path[i-1],path[i])<=45) return true; }
    return false;
  });
}
function nVer(n){return n.filter(function(d){return d.status==='Verified'||d.status==='In Progress';}).length;}
function verdict(n){
  const v=nVer(n), u=n.length-v;
  if(v>0) return ['#FDE8E8','#7F1D1D','Verified road damage on this route: '+v+' (plus '+u+' unverified)'];
  if(u>0) return ['#FEF3C7','#78350F','No verified damage, but '+u+' unverified report(s) near this route'];
  return ['#DCFCE7','#14532D','No reported damage along this route'];
}
function show(i){
  const near=last.nears[i], path=last.paths[i];
  lines.forEach(function(l,k){l.setStyle({color:k===i?'#0B5FFF':'#9AA7BD',weight:k===i?7:4}); if(k===i) l.bringToFront();});
  map.fitBounds(path.map(function(p){return [p.lat,p.lng];}));
  drawMarkers(near.map(function(d){return d.id;}));
  const vd=verdict(near), v=document.getElementById('v');
  v.style.cssText='background:'+vd[0]+';color:'+vd[1];
  v.textContent=vd[2]+'. Reports within about 45 m of the route are enlarged.';
  Array.prototype.forEach.call(document.getElementsByClassName('opt'),function(e,k){e.className='opt'+(k===i?' sel':'');});
}
async function geocode(q){
  const m=q.match(/^\\s*(-?\\d+(?:\\.\\d+)?)\\s*,\\s*(-?\\d+(?:\\.\\d+)?)\\s*$/);
  if(m) return {lat:parseFloat(m[1]),lng:parseFloat(m[2])};
  const r=await fetch('https://nominatim.openstreetmap.org/search?format=json&limit=1&countrycodes=bd&q='+encodeURIComponent(q));
  const j=await r.json(); if(!j.length) throw new Error('Place not found: '+q);
  return {lat:parseFloat(j[0].lat),lng:parseFloat(j[0].lon)};
}
async function go(){
  const o=document.getElementById('from').value.trim(), d=document.getElementById('to').value.trim();
  const out=document.getElementById('out'); if(!o||!d){out.textContent='Enter both places (a name, or latitude, longitude).';return;}
  out.textContent='Finding routes...';
  try{
    const a=await geocode(o), b=await geocode(d);
    const u='https://router.project-osrm.org/route/v1/driving/'+a.lng+','+a.lat+';'+b.lng+','+b.lat+
            '?overview=full&geometries=geojson&alternatives=true';
    const j=await (await fetch(u)).json();
    if(j.code!=='Ok'||!j.routes.length) throw new Error('No route found ('+j.code+')');
    lines.forEach(function(l){l.remove();});
    const paths=j.routes.map(function(r){return r.geometry.coordinates.map(function(c){return {lat:c[1],lng:c[0]};});});
    lines=paths.map(function(p){return L.polyline(p.map(function(x){return [x.lat,x.lng];}),{color:'#9AA7BD',weight:4}).addTo(map);});
    const nears=paths.map(nearOn); last={nears:nears,paths:paths};
    let html='<div id="v" class="verdict"></div>', best=0;
    j.routes.forEach(function(r,i){
      html+='<button class="opt" onclick="show('+i+')"><b>Route '+(i+1)+'</b> · '+(r.distance/1000).toFixed(1)+' km · '+
            Math.round(r.duration/60)+' min · '+nears[i].length+' damage report(s), '+nVer(nears[i])+' verified</button>';
      if(nVer(nears[i])<nVer(nears[best])) best=i;
    });
    const g='https://www.google.com/maps/dir/?api=1&travelmode=driving&origin='+encodeURIComponent(o)+'&destination='+encodeURIComponent(d);
    html+='<p><a href="'+g+'" target="_blank" rel="noopener">Open this trip in Google Maps</a></p>';
    out.innerHTML=html; show(best);
  }catch(e){
    out.textContent='Could not get a route: '+(e&&e.message?e.message:e)+'. Check your internet connection and the place names.';
  }
}
drawMarkers([]); document.getElementById('go').onclick=go;
"""


def osm_route_html(reports, labels, height=520):
    return (_COMMON.replace('__H__', str(height)) + _OSM_HEAD +
            '<div class="bar"><input id="from" placeholder="From (place name, or latitude, longitude)">'
            '<input id="to" placeholder="To (place name, or latitude, longitude)">'
            '<button id="go">Check route</button></div><div id="out"></div><div id="map"></div>'
            '<script>' + _OSM_ROUTE_JS.replace("__DATA__", _data(reports, labels)) + '</script>')
