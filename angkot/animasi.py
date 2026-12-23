"""
animasi.py
==========
Membangun komponen HTML (SVG + JavaScript, tanpa library luar) yang menganimasikan:
  1. proses pencarian  : simpul yang diekspansi algoritma menyala satu per satu,
  2. rute ditemukan    : lintasan digambar per trayek dengan warna angkotnya,
  3. angkot berjalan   : ikon angkot bergerak dari titik awal ke tujuan,
                         berhenti sejenak dan berganti warna di setiap titik transit.
"""
from __future__ import annotations

import json
import math

from .data import GrafAngkot

# warna cat angkot per trayek (perkiraan dari nama warna pada data)
WARNA = {
    "Pink": "#ec6fa8", "Biru": "#2f7fe0", "Kuning": "#f2c200", "Merah / Varian": "#d9363e",
    "Hijau Muda": "#7bcf3f", "Biru Pelat Oranye": "#1f5fbf", "Merah": "#e03c3c", "Putih": "#f4f4f4",
    "Hijau Tua": "#1f7a3a", "Oranye": "#f47230", "Hitam": "#2b2b2b", "Ungu": "#7a4fd6",
}


def html_animasi(graf: GrafAngkot, rencana, algoritma: str, tinggi: int = 450) -> str:
    hc = rencana.hasil_cari
    simpul = list(graf.simpul.values())
    lat0 = sum(s.lintang for s in simpul) / len(simpul)
    kx = math.cos(math.radians(lat0))
    # kamera difokuskan ke rute dan simpul yang diekspansi (ruas lain tetap tergambar sebagai latar)
    fokus = {hc.node.state.simpul} | {n.aksi.sisi.asal for n in hc.node.lintasan()[1:]} | set(hc.urutan_ekspansi)
    xs = [graf.simpul[n].bujur * kx for n in fokus]
    ys = [-graf.simpul[n].lintang for n in fokus]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    W, H, pad = 478, tinggi - 50, 40
    sk = min((W - 2 * pad) / max(maxx - minx, 1e-4), (H - 2 * pad) / max(maxy - miny, 1e-4))
    ox = (W - sk * (maxx - minx)) / 2
    oy = (H - sk * (maxy - miny)) / 2

    def xy(nama):
        s = graf.simpul[nama]
        return [round(ox + (s.bujur * kx - minx) * sk, 1), round(oy + (-s.lintang - miny) * sk, 1)]

    nodes = {s.nama: dict(k=s.kode, p=xy(s.nama), hub=s.status != "Node Lintasan") for s in simpul}
    edges = [[nodes[e.asal]["p"], nodes[e.tujuan]["p"]] for e in graf.sisi.values()]
    urut = []
    for n in hc.urutan_ekspansi:
        if n not in urut:
            urut.append(n)
    langkah = []
    for node in hc.node.lintasan()[1:]:
        a = node.aksi
        t = graf.trayek[a.trayek]
        langkah.append(dict(a=nodes[a.sisi.asal]["p"], b=nodes[a.sisi.tujuan]["p"], km=a.sisi.jarak_km,
                            t=a.trayek, w=t.warna, c=WARNA.get(t.warna, "#257de0"), dari=a.sisi.asal))
    data = dict(W=W, H=H, edges=edges, nodes=list(nodes.values()), exp=[nodes[n]["p"] for n in urut],
                steps=langkah, alg=algoritma, nexp=hc.diekspansi, awal=rencana.fakta["titik_awal"], tujuan=rencana.fakta["titik_tujuan"],
                pa=nodes[rencana.fakta["titik_awal"]]["p"], pb=nodes[rencana.fakta["titik_tujuan"]]["p"],
                ka=graf.simpul[rencana.fakta["titik_awal"]].kode, kb=graf.simpul[rencana.fakta["titik_tujuan"]].kode)
    return TEMPLATE.replace("__DATA__", json.dumps(data)).replace("__H__", str(tinggi))


TEMPLATE = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{margin:0;font-family:"Source Sans Pro","Fira Sans",Arial,sans-serif;background:#fff;color:#262730}
#box{position:relative;border:1px solid #e6e6ea;border-radius:10px;overflow:hidden;background:#fbfcfe}
#status{display:flex;align-items:center;gap:10px;padding:8px 12px;border-bottom:1px solid #eceef2;font-size:15px;height:24px}
#dot{width:10px;height:10px;border-radius:50%;background:#257de0;flex:none}
#txt{flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
button{border:1px solid #d5d8de;background:#fff;border-radius:7px;padding:3px 10px;font-size:13px;cursor:pointer}
svg{display:block;width:100%;height:auto}
</style></head><body><div id="box"><div id="status"><span id="dot"></span><span id="txt"></span>
<button id="ulang" onclick="mulai()">&#9654; Putar ulang</button></div><svg id="s"></svg></div>
<script>
const D=__DATA__, NS="http://www.w3.org/2000/svg", S=document.getElementById('s');
S.setAttribute('viewBox',`0 0 ${D.W} ${D.H}`);
function el(t,a,p){const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);(p||S).appendChild(e);return e}
// latar: semua ruas dan simpul
const gE=el('g',{});D.edges.forEach(([a,b])=>el('line',{x1:a[0],y1:a[1],x2:b[0],y2:b[1],stroke:'#d3d7de','stroke-width':1.2},gE));
const gN=el('g',{});D.nodes.forEach(n=>el('circle',{cx:n.p[0],cy:n.p[1],r:n.hub?3.4:2.4,fill:'#9aa1ad'},gN));
// simpul yang diekspansi (pencarian)
const gX=el('g',{});const X=D.exp.map(p=>el('circle',{cx:p[0],cy:p[1],r:7,fill:'#257de0',opacity:0},gX));
// rute per segmen
const gR=el('g',{});const R=D.steps.map(s=>{const L=Math.hypot(s.b[0]-s.a[0],s.b[1]-s.a[1]);
  const ln=el('line',{x1:s.a[0],y1:s.a[1],x2:s.b[0],y2:s.b[1],stroke:s.c,'stroke-width':6,'stroke-linecap':'round',
  'stroke-dasharray':L,'stroke-dashoffset':L},gR);
  const ol=el('line',{x1:s.a[0],y1:s.a[1],x2:s.b[0],y2:s.b[1],stroke:'#5b6270','stroke-width':8.5,'stroke-linecap':'round',
  'stroke-dasharray':L,'stroke-dashoffset':L,opacity:.55});gR.insertBefore(ol,ln);return {ln,ol,L}});
// penanda awal & tujuan
function pin(p,lbl,col){const g=el('g',{});el('circle',{cx:p[0],cy:p[1],r:9,fill:col,stroke:'#fff','stroke-width':3},g);
  const kanan=p[0]>D.W-120;
  const t=el('text',{x:kanan?p[0]-12:p[0]+12,y:p[1]-10,'text-anchor':kanan?'end':'start','font-size':15,'font-weight':700,fill:'#262730',stroke:'#fff','stroke-width':4,'paint-order':'stroke'},g);t.textContent=lbl;return g}
pin(D.pa,D.ka+' (awal)','#262730');pin(D.pb,D.kb+' (tujuan)','#d9363e');
// ikon angkot
const V=el('g',{opacity:0});const VB=el('g',{},V);
el('rect',{x:-19,y:-12,width:38,height:17,rx:4,fill:'#fff',stroke:'#262730','stroke-width':1.6},VB);
const body=VB.lastChild;
el('rect',{x:-15,y:-9,width:9,height:6,rx:1.5,fill:'#cfe6ff'},VB);el('rect',{x:-4,y:-9,width:9,height:6,rx:1.5,fill:'#cfe6ff'},VB);
el('rect',{x:7,y:-9,width:9,height:6,rx:1.5,fill:'#cfe6ff'},VB);
el('circle',{cx:-10,cy:6,r:3.6,fill:'#262730'},VB);el('circle',{cx:10,cy:6,r:3.6,fill:'#262730'},VB);
const badge=el('g',{},V);const bR=el('rect',{x:-17,y:-33,width:34,height:17,rx:8.5,fill:'#262730'},badge);
const bt=el('text',{x:0,y:-20.5,'font-size':12,'font-weight':700,fill:'#fff','text-anchor':'middle'},badge);
// garis waktu animasi
const TS=Math.max(1500,Math.min(3200,D.exp.length*45)), TD=900, KM=1000, TT=800;
let seg=[],t0=TS+TD;D.steps.forEach((s,i)=>{const tr=i>0&&s.t!==D.steps[i-1].t;if(tr)t0+=TT;const d=s.km*KM;seg.push({s,a:t0,b:t0+d,tr});t0+=d});
const TOTAL=t0+600;
const TXT=document.getElementById('txt'),DOT=document.getElementById('dot');
function set(t){
  // fase 1: pencarian
  const k=Math.min(X.length,Math.floor(t/TS*X.length));
  X.forEach((c,i)=>c.setAttribute('opacity',i<k?(t<TS+TD?.38:.13):0));
  // fase 2: rute digambar
  const f=Math.min(1,Math.max(0,(t-TS)/TD));const tot=R.reduce((a,r)=>a+r.L,0);let acc=0;
  R.forEach(r=>{const q=Math.min(1,Math.max(0,(f*tot-acc)/r.L));r.ln.setAttribute('stroke-dashoffset',r.L*(1-q));r.ol.setAttribute('stroke-dashoffset',r.L*(1-q));acc+=r.L});
  // fase 3: angkot berjalan
  let cur=null,pos=null,trans=null;
  if(t>=TS+TD){for(const g of seg){if(t<g.a){if(g.tr){trans=g;}break}cur=g;}
    if(cur){const q=Math.min(1,(t-cur.a)/(cur.b-cur.a));pos=[cur.s.a[0]+(cur.s.b[0]-cur.s.a[0])*q,cur.s.a[1]+(cur.s.b[1]-cur.s.a[1])*q];}
    else{cur=seg[0];pos=cur.s.a}}
  if(pos){V.setAttribute('opacity',1);const flip=cur.s.b[0]<cur.s.a[0]?-1:1;
    V.setAttribute('transform',`translate(${pos[0]},${pos[1]})`);VB.setAttribute('transform',`scale(${flip},1)`);
    const g=trans||cur;body.setAttribute('fill',g.s.c);bt.textContent=g.s.t;const bw=8+7.4*g.s.t.length;bR.setAttribute('x',-bw/2);bR.setAttribute('width',bw);}else V.setAttribute('opacity',0);
  // teks status
  if(t<TS){TXT.textContent=`Mencari rute dengan ${D.alg}… simpul diekspansi: ${Math.round(k/Math.max(X.length,1)*D.nexp)}`;DOT.style.background='#257de0'}
  else if(t<TS+TD){TXT.textContent=`Rute ditemukan setelah ${D.nexp} simpul diekspansi`;DOT.style.background='#00a888'}
  else if(t<TOTAL-600){const g=trans||cur;
    TXT.textContent=trans?`Transit di ${g.s.dari} → naik trayek ${g.s.t} (${g.s.w})`:`Angkot ${g.s.t} (${g.s.w}) berjalan menuju ${D.tujuan}`;
    DOT.style.background=g.s.c}
  else{TXT.textContent=`Sampai di ${D.tujuan}`;DOT.style.background='#d9363e'}
}
let start=null,raf=null;
function loop(ts){if(window.__manual)return;if(start===null)start=ts;const t=ts-start;set(Math.min(t,TOTAL));if(t<TOTAL)raf=requestAnimationFrame(loop)}
function mulai(){cancelAnimationFrame(raf);start=null;raf=requestAnimationFrame(loop)}
window.renderAt=function(t){window.__manual=true;cancelAnimationFrame(raf);set(t)};window.TOTAL=TOTAL;
mulai();
</script></body></html>"""
