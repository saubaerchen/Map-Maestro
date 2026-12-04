"""PROTOTYPE — throwaway (2026-11-24). Builds one page with 7 analysis tabs + a round viewer.

Usage: python prototypes/team_pattern_prototypes/build.py [prefix]   -> out/index.html
"""
import json
import os
import shutil
import sys

from analyses import CLOSE_OPP_ROUNDS, run
from timeline import ROOT, map_callouts

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
MAP_DIR = os.path.join(ROOT, "veto-history-site-publish", "maps")
sys.path.insert(0, os.path.join(ROOT, "scripts", "live"))
from site_config import PALETTE  # noqa: E402

PAGE = r"""<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Pattern Lab</title><style>
:root{--bg:#0f1419;--card:#161d24;--line:#26313b;--txt:#e6edf3;--mut:#8b98a5;--acc:#4ade80;--warn:#f59e0b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--txt);font:14px/1.45 Inter,Segoe UI,sans-serif}
.proto{background:#7c2d12;color:#fff;padding:6px 16px;font:600 12px monospace}
header{padding:16px 20px 4px}h1{margin:0;font:700 24px 'Space Grotesk',Inter,sans-serif}.q{color:var(--mut);margin:4px 0 0}
.bar{display:flex;gap:6px;flex-wrap:wrap;align-items:center;padding:8px 20px}.bar .lab{color:var(--mut);font-size:12px;margin:0 4px 0 10px}
button{background:var(--card);color:var(--txt);border:1px solid var(--line);border-radius:6px;padding:5px 10px;font:inherit;cursor:pointer}
button.on{background:var(--acc);color:#04130a;border-color:var(--acc);font-weight:600}
main{padding:4px 20px 40px}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin:10px 0}
.card h3{margin:0 0 6px;font:700 16px 'Space Grotesk',Inter,sans-serif}.how{color:var(--mut);font-size:13px}
table{border-collapse:collapse;width:100%}th,td{padding:5px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{color:var(--mut);font-weight:600;font-size:11px;text-transform:uppercase;letter-spacing:.04em}
tr.click{cursor:pointer}tr.click:hover{background:#1f2a33}.mut{color:var(--mut)}.won{color:var(--acc)}.lost{color:#f87171}
.hl{background:#10241a}.pill{display:inline-block;padding:1px 7px;border-radius:99px;background:#1f2a33;margin:1px 3px 1px 0;font-size:12px}
a.ev{color:#93c5fd;cursor:pointer;text-decoration:underline dotted;margin-right:6px;font-size:12px;white-space:nowrap}
.find{border-left:4px solid var(--acc);background:#121a21;padding:8px 10px;border-radius:6px;margin:6px 0}
.find.weak{border-left-color:#64748b}
.ov{position:fixed;inset:0;background:rgba(0,0,0,.8);z-index:50;overflow:auto;display:none}
.ovbox{max-width:1300px;margin:16px auto;background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:14px 18px}
.vgrid{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1fr);gap:16px}@media(max-width:900px){.vgrid{grid-template-columns:1fr}}
.mapbox{position:relative;width:100%;aspect-ratio:1;background:#0b1014;border-radius:8px;overflow:hidden}
.mapframe{position:absolute;inset:0}.mapframe.rot{transform:rotate(90deg)}
.mapframe img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;opacity:.55}
.dot{position:absolute;width:12px;height:12px;margin:-6px 0 0 -6px;border-radius:50%;border:1.5px solid #000;z-index:3}
.dot.opp{width:9px;height:9px;margin:-4.5px 0 0 -4.5px;background:#e2e8f0;opacity:.75;z-index:2}
.dot.ghost{opacity:.25;z-index:1}
.x{position:absolute;transform:translate(-50%,-50%);font:900 16px Inter;z-index:4;text-shadow:0 0 3px #000}
.plant{position:absolute;width:14px;height:14px;margin:-7px 0 0 -7px;transform:rotate(45deg);background:#ef4444;border:2px solid #000;z-index:4}
.lbl{position:absolute;transform:translate(-50%,-50%);font:600 9px Inter;color:#cbd5e1;text-shadow:0 0 3px #000,0 0 3px #000;white-space:nowrap;pointer-events:none}
.mapframe.rot .lbl,.mapframe.rot .x{transform:translate(-50%,-50%) rotate(-90deg)}
.snaps button{font-size:12px;padding:3px 7px;margin:2px}.sw{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:4px}
.state{font:11px monospace;color:var(--mut);padding:8px 20px;border-top:1px solid var(--line)}
</style></head><body>
<div class=proto>PROTOTYPE · throwaway · __TEAM__ · official games since 2026-09-01, core rule applied · built __BUILT__</div>
<header><h1>Pattern Lab: __TEAM__</h1><p class=q>Seven behaviour analyses built on every kill, plant and defuse snapshot. Click any round link to replay it on the map.</p></header>
<div class=bar id=tabs></div><div class=bar id=filters></div><main id=main></main>
<div class=ov id=ov onclick="if(event.target===this)closeV()"><div class=ovbox id=ovbox></div></div>
<div class=state id=state></div>
<script>const DATA=__DATA__;const PALETTE=__PALETTE__;</script>
<script>
const TABS=[['fakes','Fakes'],['tempo','Tempo & lanes'],['afterfk','After the first kill'],['habits','Individual habits'],['timeouts','Timeouts'],['postplant','Post-plant & retakes'],['pistols','Pistol plans']];
const S={sample:'all',tab:'fakes',map:'All'};
const R={};DATA.rounds.forEach(r=>R[r.key]=r);
const COL={};DATA.roster.forEach((p,i)=>COL[p]=PALETTE[i%PALETTE.length]);
const ROT=new Set(['Haven','Split']);
const A=()=>DATA.samples[S.sample].analyses;
const mapOk=m=>S.map==='All'||m===S.map;
const pct=(a,n)=>n?Math.round(100*a/n)+'%':'—';
const fr=(a,n)=>`${a}/${n}`+(n?` <span class=mut>(${pct(a,n)})</span>`:'');
const fstr=s=>{if(!s)return '—';const [a,n]=s.split('/').map(Number);return fr(a,n);};
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let EVS=[];
function evl(keys,max=12){keys=(keys||[]).filter(k=>R[k]);if(!keys.length)return '<span class=mut>—</span>';const id=EVS.push(keys)-1;
  return keys.slice(0,max).map((k,i)=>`<a class=ev onclick="openV(${id},${i})">${R[k].opp} R${R[k].round}</a>`).join('')+(keys.length>max?`<a class=ev onclick="openV(${id},${max})">+${keys.length-max} more</a>`:'');}
function rowClick(keys){keys=keys.filter(k=>R[k]);const id=EVS.push(keys)-1;return `class=click onclick="openV(${id},0)"`;}
function rlab(k){const r=R[k];return `${r.map} · ${r.opp} R${r.round}`;}
function res(w){return w?'<span class=won>won</span>':'<span class=lost>lost</span>';}
function card(title,how,body){return `<div class=card><h3>${title}</h3>${how?`<div class=how>${how}</div>`:''}${body}</div>`;}
function table(head,rows){return `<table><tr>${head.map(h=>`<th>${h}</th>`).join('')}</tr>${rows.join('')}</table>`;}
function maps(){return DATA.maps;}

// ------------------------------------------------------------------ tabs
const VIEWS={};
VIEWS.fakes=()=>{
  const F=A().fakes;
  const sum=F.summary.filter(s=>mapOk(s.map)).map(s=>`<tr><td>${s.map}</td><td>${s.planted}</td><td>${s.detectable}</td><td><b>${fr(s.fakes,s.detectable)}</b></td><td>${s.pairs.map(([p,n])=>`<span class=pill>${p} ×${n}</span>`).join('')}</td><td>${Object.entries(s.byTier).filter(([t,v])=>v!=='0/0').map(([t,v])=>`<span class=pill>${t} ${v}</span>`).join('')}</td><td>${s.twoSite}</td></tr>`);
  const rows=F.rows.filter(x=>mapOk(x.map)&&x.type!=='direct');
  const keys=rows.map(x=>x.key);
  const tr=rows.map((x,i)=>`<tr ${rowClickAt(keys,i)}><td>${rlab(x.key)}</td><td>${x.tier}</td><td><b>${x.fakeZone}</b>: ${x.fakeN} players @${x.fakeT}s <div class=mut>${esc(x.fakeCalls)}</div></td><td>${x.usKillsThere} kills / ${x.usDeathsThere} deaths</td><td><b>${x.site}</b> @${x.plantT}s</td><td>${x.type}</td><td>${res(x.won)}</td></tr>`);
  return card('Fakes and switches','A planted attack round counts as a fake or switch when an earlier snapshot (at least 8s before the plant) shows 2+ players at another site after 0:12 (connector "Link" callouts excluded), and at most one of them is still there at the plant. "Switch after losing fights" means they lost more fights there than they won. "Two-site" means 2+ players stayed at the other site (a split). Detection needs a kill before the plant, so the "with a pre-plant snapshot" column is the real sample.',
    table(['Map','Planted','With a pre-plant snapshot','Fakes / switches','Direction','By buy (fakes / detectable)','Two-site'],sum))
   +card('Rounds','Click a round to replay it. The faint dots show earlier positions, which is where the fake shows.',table(['Round','Buy','Presence at the other site','Fights there (${DATA.tag})','Plant','Type','Result'],tr));
};
function rowClickAt(keys,i){const id=EVS.push(keys)-1;return `class=click onclick="openV(${id},${i})"`;}
VIEWS.tempo=()=>{
  const T=A().tempo;
  const pm=T.perMap.filter(s=>mapOk(s.map)).map(s=>{const t=s.tempo,n=s.rounds;const b=k=>t[k]||0;
    return `<tr><td>${s.map}</td><td>${n}</td><td>${['fast (<=30s)','standard (30-60s)','late (>60s)','no plant'].map(k=>`${b(k)} <span class=mut>(${pct(b(k),n)})</span>`).join('</td><td>')}</td><td>${Object.entries(s.shape).map(([k,v])=>`<span class=pill>${k.split(' (')[0]} ${v}</span>`).join('')}</td></tr>`;});
  const plays=T.plays.filter(p=>mapOk(p.map)).map(p=>`<tr ${rowClick(p.keys)}><td>${p.map}</td><td><b>${p.site}</b></td><td>${p.tempo}</td><td>${p.shape}</td><td><b>${p.n}</b></td><td>${fr(p.won,p.n)}</td><td>${p.lanes.map(l=>`<span class=pill>${esc(l)}</span>`).join('')}</td><td>${Object.entries(p.tiers).map(([k,v])=>`${k} ${v}`).join(', ')}</td></tr>`);
  return card('Tempo by map','Tempo = plant time: fast (≤30s), standard (30–60s), late (>60s), or no plant.',table(['Map','Attack rounds','Fast','Standard','Late','No plant','Execution shape (planted rounds)'],pm))
   +card('Plays: site × tempo × shape','Shape is measured at the last snapshot 3–25s before the plant (or at the plant if there is none). It uses only players who are not yet on site (more than ~15 m from the plant spot) and not in spawn. "One lane" = they all approach from within a 75° angle of the plant spot; "split" = they come from wider apart. Lanes = callouts of those approaching players (how many rounds each appears in). Click a row to replay its rounds.',
    table(['Map','Site','Tempo','Shape','Rounds','Won','Lanes used','Buys'],plays));
};
VIEWS.afterfk=()=>{
  const G=A().afterfk.groups.filter(g=>g.map===(S.map==='All'?'All':S.map));
  const pace=(g,k)=>fr(g.pace[k]||0,g.n);
  const T=G.filter(g=>g.side==='T').map(g=>`<tr><td><b>${g.fk}</b></td><td>${g.n}</td><td>${pace(g,'fight continues (<5s)')}</td><td>${pace(g,'active (5-15s)')}</td><td>${pace(g,'quiet (15s+)')}</td><td>${g.medGap}s</td><td>${g.plantRate}%</td><td>${g.plantAfterMed??'—'}s</td><td>${fstr(g.sameSite)}</td><td>${g.roundWin}%</td></tr><tr><td colspan=10 class=mut>quiet rounds: ${evl(g.quietKeys)}<br>plant at a different site than the first kill: ${evl(g.switchKeys)}</td></tr>`);
  const C=G.filter(g=>g.side==='CT').map(g=>`<tr><td><b>${g.fk}</b></td><td>${g.n}</td><td>${pace(g,'fight continues (<5s)')}</td><td>${pace(g,'active (5-15s)')}</td><td>${pace(g,'quiet (15s+)')}</td><td>${g.medGap}s</td><td>${g.push}%</td><td>${g.collapse}</td><td>${g.rotate}</td><td>${g.roundWin}%</td></tr><tr><td colspan=10 class=mut>quiet rounds: ${evl(g.quietKeys)}<br>pushed forward after the first kill: ${evl(g.pushKeys)}</td></tr>`);
  return card('Attack: what happens after the first kill','Pace = time to the next event (kill or plant). "Same site" = the plant is at the site where the first kill happened (only when it happened at a site).',
      table(['First kill','Rounds','Next event <5s','5–15s','Quiet 15s+','Median gap','Planted','Plant after first kill (median)','Plant at the first-kill site','Round won'],T))
    +card('Defence: what happens after the first kill','Movement compares positions at the first kill with the first snapshot at least 5s later. "Pushed forward" = more players in attacker space (Lobby, Main, T Spawn) than before. "Closing in" = players at least ~8 m closer to the first-kill spot. "Zone changes" = players now in another zone (rotations).',
      table(['First kill','Rounds','Next event <5s','5–15s','Quiet 15s+','Median gap','Pushed forward','Closing in (avg players)','Zone changes (avg)','Round won'],C));
};
VIEWS.habits=()=>{
  const P=A().habits.pairs.filter(x=>mapOk(x.map));
  const rows=[];
  DATA.roster.forEach(p=>['CT','T'].forEach(side=>{
    const xs=P.filter(x=>x.player===p&&x.side===side);if(!xs.length)return;
    const base=xs.filter(x=>x.sameSpot).length;
    const cell=c=>{const ys=xs.filter(x=>x.cond===c);const s=ys.filter(x=>x.sameSpot);const id=EVS.push(ys)-1;
      return {html:`${fr(s.length,ys.length)} ${ys.length?`<a class=ev onclick="showPairs(${id})">pairs ▸</a>`:''}`,rate:ys.length?s.length/ys.length:null,n:ys.length};};
    const d=cell('died first'),g=cell('got first kill');const br=base/xs.length;
    const flag=d.n>=5&&d.rate!=null&&d.rate>=br+0.2;
    rows.push(`<tr class="${flag?'hl':''}"><td><i class=sw style="background:${COL[p]}"></i>${p}</td><td>${side}</td><td>${fr(base,xs.length)}</td><td>${d.html}</td><td>${g.html}</td></tr>`);}));
  return card('Same spot in the next round on the same side','Position = where the player stands at the next round\'s first kill (only if that kill comes within 35s, so the setup is still visible). Same spot = within ~12 m. Normal rate = how often the player is in the same spot as the round before, in general. "After dying first" compares with where he died. Rows are highlighted when the rate after dying first is 20+ points above normal with at least 5 cases. Click "pairs" to see the round pairs.',
    table(['Player','Side','Normal rate (any round)','After dying first','After getting the first kill'],rows))+'<div id=pairs></div>';
};
function showPairs(id){const ys=EVS[id];const keys=[];ys.forEach(y=>keys.push(y.from,y.to));
  document.getElementById('pairs').innerHTML=card(`${ys[0].player} · ${ys[0].side} · ${ys[0].cond}`,'',table(['Round','Spot','Next round','Spot there','Same spot'],ys.map((y,i)=>`<tr><td><a class=ev onclick="openV(${EVS.push(keys)-1},${2*i})">${rlab(y.from)}</a></td><td>${esc(y.fromCall)}</td><td><a class=ev onclick="openV(${EVS.push(keys)-1},${2*i+1})">R${y.toRound}</a></td><td>${esc(y.toCall)}</td><td>${y.sameSpot?'<b class=won>yes</b>':'no'}</td></tr>`)));
  document.getElementById('pairs').scrollIntoView({behavior:'smooth'});}
VIEWS.timeouts=()=>{
  const T=A().timeouts;const ev=T.events.filter(e=>mapOk(e.map));
  const cmp=Object.entries(T.compare).map(([k,v])=>`<tr><td>${k}</td><td>${v.n}</td><td>${v.won??'—'}%</td><td>${v.changed??'—'}% <span class=mut>(of ${v.comparable})</span></td></tr>`);
  const keys=ev.map(e=>e.key);
  const rows=ev.map((e,i)=>`<tr ${rowClickAt(keys,i)}><td>${rlab(e.key)}</td><td>${e.score}</td><td>${e.type} <span class=mut>(+${e.extra}s)</span></td><td><b>${e.likely}</b> <div class=mut>${e.lostBefore?`${DATA.tag} lost ${e.lostBefore} in a row`:`opponent lost ${e.wonBefore} in a row`}</div></td><td>${e.side}</td><td>${esc(e.change.what)||'—'}${e.change.comparable?(e.change.changed?' <b>changed</b>':' same'):''}</td><td>${res(e.won)}</td></tr>`);
  return card('Timeout detection','The data has no timeout field. A timeout shows up as a longer break between rounds: the game\'s normal break (median dead time) plus at least 40s. Most are exactly +60s = tactical timeout. Who called it is a guess: the team on a losing streak of 2+ rounds. Halftime and overtime switches are excluded. "Changed" = attack: plant site differs from the previous attack round; defence: the zone with the most players at the first kill differs from the previous defence round.',
      table(['Rounds after …','n','Won','Plan changed'],cmp))
    +card('Timeouts found','Click to replay the round after the timeout.',table(['Next round','Score','Type','Likely called by','Side','Change vs previous round on that side','Result'],rows));
};
VIEWS.postplant=()=>{
  const P=A().postplant;
  const t=P.Tsum.filter(g=>mapOk(g.map)).map(g=>`<tr ${rowClick(g.keys)}><td>${g.map}</td><td><b>${g.site}</b></td><td>${g.n}</td><td>${g.won}%</td><td>${Object.entries(g.byAdv).filter(([a,v])=>v!=='0/0').map(([a,v])=>`<span class=pill>${a} ${v}</span>`).join('')}</td><td>${g.onSiteAvg}</td><td>${g.spots.map(([c,n])=>`<span class=pill>${esc(c)} ${n}</span>`).join('')}</td></tr>`);
  const c=P.CTsum.filter(g=>mapOk(g.map)).map(g=>`<tr ${rowClick(g.keys)}><td>${g.map}</td><td><b>${g.site}</b></td><td>${g.n}</td><td>${Object.entries(g.outcomes).map(([k,v])=>`<span class=pill>${k} ${v}</span>`).join('')}</td><td>${Object.entries(g.byAdv).filter(([a,v])=>v!=='0/0').map(([a,v])=>`<span class=pill>${a} ${v}</span>`).join('')}</td><td>${fstr(g.saveWhenBehind)}</td><td>${Object.entries(g.atPlant).map(([k,v])=>`<span class=pill>${k} ${v}</span>`).join('')}</td><td>${g.retakeFrom.map(([c,n])=>`<span class=pill>${esc(c)} ${n}</span>`).join('')}</td></tr>`);
  return card('Attack: post-plant','Players alive = count at the plant moment (ahead / even / behind = ${DATA.tag} vs opponent). Spots = ${DATA.tag} players\' callouts at the first kill 3s+ after the plant (or at the plant if no kill follows). Click a row to replay.',
      table(['Map','Site','Plants','Won','Won by men at plant','Players on site (avg)','Post-plant spots (player count)'],t))
    +card('Defence: retakes and saves','Saved = round lost to the spike with survivors. "Save when behind" = saves out of rounds lost while behind in numbers at the plant. "Where at the plant" = ${DATA.tag} players\' zones when the spike went down. "Retake from" = ${DATA.tag} callouts at the first kill after the plant.',
      table(['Map','Site','Plants','Outcome','Won by men at plant','Save when behind','Where at the plant','Retake from'],c));
};
VIEWS.pistols=()=>{
  const P=A().pistols;
  const g=P.groups.filter(x=>mapOk(x.map)).map(x=>`<tr><td>${x.map}</td><td>${x.side}</td><td>${x.n}</td><td>${fr(x.won,x.n)}</td><td><b>${esc(x.plan)}</b> ${fr(x.repeat,x.n)}</td><td>${Object.entries(x.variety).map(([k,v])=>`<span class=pill>${esc(k)} ${v}</span>`).join('')}</td><td>${fstr(x.convert)}</td></tr>`);
  const rows=P.rows.filter(x=>mapOk(x.map));const keys=rows.map(x=>x.key);
  const r=rows.map((x,i)=>`<tr ${rowClickAt(keys,i)}><td>${x.map}</td><td>${x.opp} <span class=mut>${x.date}</span></td><td>${x.half}</td><td>${x.side}</td><td>${Object.entries(x.buy).map(([k,v])=>`${k}${v>1?' ×'+v:''}`).join(', ')}<div class=mut>shields: ${Object.entries(x.armor).map(([k,v])=>`${k} ${v}`).join(', ')}</div></td><td>${esc(x.zones)}<div class=mut>${esc(x.calls)}${x.fkT?` @${x.fkT}s`:''}</div></td><td>${x.plant||'—'}</td><td>${res(x.won)}</td><td>${x.next?`${res(x.next.won)} <span class=mut>(${x.next.tier})</span>`:'—'}</td></tr>`);
  return card('Pistol plans per map and side','Plan = attack: plant site; defence: zones at the first kill (setup). "Most common" shows how often that plan repeats. Bonus = round after a won pistol, won.',
      table(['Map','Side','Pistols','Won','Most common plan','All plans','Bonus round won'],g))
    +card('Every pistol round','Formation = ${DATA.tag} players (plus the first victim if ${DATA.tag}) at the first kill.',table(['Map','Opponent','Half','Side','Buy','Formation at first kill','Plant','Result','Next round'],r));
};

// ------------------------------------------------------------------ round viewer
const V={keys:[],i:0,s:0,ghost:true,labels:false};
function openV(id,i){V.keys=EVS[id];V.i=i;V.s=defaultSnap();document.getElementById('ov').style.display='block';drawV();}
function closeV(){document.getElementById('ov').style.display='none';}
function defaultSnap(){const r=R[V.keys[V.i]];const p=r.snaps.findIndex(s=>s.kind==='plant');return p>0?p-1:0;}
function stepV(d){V.i=Math.max(0,Math.min(V.keys.length-1,V.i+d));V.s=defaultSnap();drawV();}
function snapV(s){V.s=s;drawV();}
function drawV(){
  const r=R[V.keys[V.i]];const s=r.snaps[V.s]||{pos:[]};
  const dot=(p,cls,op)=>`<div class="dot ${cls}" title="${esc(p.p)} · ${esc(p.call)}" style="left:${p.nx}%;top:${p.ny}%;${p.us?`background:${COL[p.p]||'#9E9E9E'}`:''};${op!=null?`opacity:${op}`:''}"></div>`;
  let ghosts='';
  if(V.ghost)r.snaps.slice(0,V.s).forEach(g=>g.pos.filter(p=>p.us).forEach(p=>ghosts+=dot(p,'ghost')));
  const dots=s.pos.map(p=>dot(p,p.us?'':'opp')).join('');
  const vic=s.victimPos?`<div class=x style="left:${s.victimPos.nx}%;top:${s.victimPos.ny}%;color:${s.victimPos.us?(COL[s.victimPos.p]||'#fff'):'#e2e8f0'}">✕</div>`:'';
  const pl=r.plant&&s.t>=r.plant.t?`<div class=plant style="left:${r.plant.nx}%;top:${r.plant.ny}%"></div>`:'';
  const lbl=V.labels?(DATA.callouts[r.map]||[]).map(c=>`<div class=lbl style="left:${c.nx}%;top:${c.ny}%">${esc(c.label)}</div>`).join(''):'';
  const btns=r.snaps.map((x,j)=>`<button class="${j===V.s?'on':''}" onclick="snapV(${j})">${x.t}s ${x.kind==='kill'?`${x.usKill?'▲':'▼'} ${esc(x.killer)}→${esc(x.victim)}`:x.kind==='plant'?'◆ plant '+x.site:'defuse'}</button>`).join('');
  const us=s.pos.filter(p=>p.us);
  const list=us.map(p=>`<tr><td><i class=sw style="background:${COL[p.p]}"></i>${esc(p.p)}</td><td>${esc(p.call)}</td><td class=mut>${esc(r.weapons[p.p]||'')}</td></tr>`).join('');
  document.getElementById('ovbox').innerHTML=`<div style="display:flex;justify-content:space-between;gap:10px;align-items:flex-start">
   <div><div style="font:700 20px 'Space Grotesk',Inter">${r.map} · vs ${r.opp} · Round ${r.round} · ${r.side==='T'?'Attack':'Defence'}</div>
   <div class=mut>${r.date} · score before ${r.scoreBefore.join('-')} · ${DATA.tag} ${r.tier} buy vs ${r.oppTier} · ${r.won?'<span class=won>won</span>':'<span class=lost>lost</span>'} (${esc(r.result)}${r.ceremony&&r.ceremony!=='Default'?', '+r.ceremony:''})${r.plant?` · plant <b>${r.plant.site}</b> @${r.plant.t}s by ${esc(r.plant.planter)}`:' · no plant'}</div></div>
   <div><button onclick="stepV(-1)">◀</button> <span class=mut>${V.i+1}/${V.keys.length}</span> <button onclick="stepV(1)">▶</button> <button onclick="closeV()">✕</button></div></div>
   <div class=snaps style="margin:8px 0">${btns}</div>
   <div class=vgrid><div class=mapbox><div class="mapframe ${ROT.has(r.map)?'rot':''}"><img src="maps/${r.map}.png">${lbl}${ghosts}${dots}${vic}${pl}</div></div>
   <div><div style="margin-bottom:8px"><button class="${V.ghost?'on':''}" onclick="V.ghost=!V.ghost;drawV()">Earlier positions</button> <button class="${V.labels?'on':''}" onclick="V.labels=!V.labels;drawV()">Callout names</button></div>
   <div class=mut>Snapshot ${s.t}s · alive ${DATA.tag} ${s.alive?.[0]} v ${s.alive?.[1]} opponent · coloured = ${DATA.tag}, white = opponent, ✕ = the victim of this kill, ◆ = spike</div>
   <table style="margin-top:6px"><tr><th>${DATA.tag} player</th><th>Callout</th><th>Weapon</th></tr>${list}</table></div></div>`;
  state();
}
// ------------------------------------------------------------------ shell
function render(){
  EVS=[];
  document.getElementById('tabs').innerHTML=TABS.map(([k,l])=>`<button class="${S.tab===k?'on':''}" onclick="S.tab='${k}';render()">${l}</button>`).join('');
  document.getElementById('filters').innerHTML='<span class=lab>Sample</span>'+Object.entries(DATA.samples).map(([k,v])=>`<button class="${S.sample===k?'on':''}" onclick="S.sample='${k}';render()">${v.label}</button>`).join('')
    +'<span class=lab>Map</span>'+['All',...maps()].map(m=>`<button class="${S.map===m?'on':''}" onclick="S.map='${m}';render()">${m}</button>`).join('');
  document.getElementById('main').innerHTML=VIEWS[S.tab]().split('$'+'{DATA.tag}').join(DATA.tag);
  state();
}
function state(){document.getElementById('state').textContent='state: '+JSON.stringify({...S,viewer:document.getElementById('ov').style.display==='block'?{round:V.keys[V.i],snapshot:V.s}:null});}
render();
</script></body></html>"""


def strip(rounds):
    for r in rounds:
        for s in r["snaps"]:
            for p in s["pos"] + ([s["victimPos"]] if s.get("victimPos") else []):
                for k in ("wx", "wy", "view"):
                    p.pop(k, None)
        if r["plant"]:
            r["plant"].pop("wx", None)
            r["plant"].pop("wy", None)
        r.pop("startMs", None)
        r.pop("endMs", None)


def main(prefix="bar"):
    import datetime
    D = run(prefix)
    strip(D["rounds"])
    D["callouts"] = map_callouts(D["maps"])
    D.pop("analyses", None)
    payload = json.dumps(D, separators=(",", ":"), ensure_ascii=False)
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "maps"))
    for m in D["maps"]:
        shutil.copy(os.path.join(MAP_DIR, f"{m}.png"), os.path.join(OUT, "maps", f"{m}.png"))
    html = (PAGE.replace("__DATA__", payload).replace("__PALETTE__", json.dumps(PALETTE))
            .replace("__TEAM__", D["team"]).replace("__BUILT__", datetime.date.today().isoformat()))
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(html)
    print(f"built {OUT}\\index.html ({len(html) // 1024} KB, close maps = opponent {CLOSE_OPP_ROUNDS}+ rounds)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "bar")
