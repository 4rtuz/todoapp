#!/usr/bin/env python3
"""Genera index.html a partir de tareas.json. Sin dependencias.

Uso:  python build.py            -> escribe index.html
      python build.py --serve    -> genera y abre servidor en http://localhost:8770
"""
import html
import json
import sys
from datetime import date
from pathlib import Path

AQUI = Path(__file__).parent
DATOS = AQUI / "tareas.json"
SALIDA = AQUI / "index.html"

COLORES = {"hecha": "#22c55e", "en-curso": "#f97316", "pendiente": "#a1a1aa", "bloqueada": "#64748b"}
AREA_COLORES = ["#f97316", "#ef4444", "#a855f7", "#a1a1aa", "#14b8a6", "#3b82f6", "#22c55e", "#eab308"]
COLUMNAS = [("pendiente", "Por hacer"), ("en-curso", "En curso"), ("bloqueada", "Bloqueadas"), ("hecha", "Hechas")]


def cargar():
    d = json.loads(DATOS.read_text(encoding="utf-8"))
    tareas = {t["id"]: t for t in d["tareas"]}
    for t in tareas.values():
        t.setdefault("bloqueada_por", [])
        t.setdefault("prioridad", 2)
        for dep in t["bloqueada_por"]:
            if dep not in tareas:
                raise SystemExit(f"Tarea '{t['id']}' depende de '{dep}' que no existe")
    return d.get("areas", []), tareas


def estado_efectivo(t, tareas):
    if t["estado"] == "hecha":
        return "hecha"
    if any(tareas[d]["estado"] != "hecha" for d in t["bloqueada_por"]):
        return "bloqueada"
    return t["estado"]


def profundidad(tid, tareas, memo, pila=()):
    if tid in memo:
        return memo[tid]
    if tid in pila:
        raise SystemExit(f"Ciclo de dependencias: {' -> '.join(pila + (tid,))}")
    deps = tareas[tid]["bloqueada_por"]
    memo[tid] = 0 if not deps else 1 + max(profundidad(d, tareas, memo, pila + (tid,)) for d in deps)
    return memo[tid]


def esc(s):
    return html.escape(str(s))


def color_area(a, areas):
    todas = list(areas)
    return AREA_COLORES[(todas.index(a) if a in todas else len(todas)) % len(AREA_COLORES)]


def fecha_corta(f):
    meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
    try:
        y, m, d = f.split("-")
        return f"{int(d)} {meses[int(m) - 1]}" + ("" if y == "2026" else f" {y}")
    except Exception:
        return f


def svg(cuerpo, cls="ico", vb="0 0 16 16"):
    return f'<svg class="{cls}" viewBox="{vb}" aria-hidden="true">{cuerpo}</svg>'


ICO_TAREA = svg('<rect x="2" y="2" width="12" height="12" rx="3" fill="none" stroke="currentColor" stroke-width="1.4"/>'
                '<path d="M5.2 8.2l1.9 1.9 3.8-4.1" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>')
ICO_FECHA = svg('<rect x="2.5" y="3.5" width="11" height="10" rx="2" fill="none" stroke="currentColor" stroke-width="1.4"/>'
                '<path d="M2.5 6.8h11M5.5 2v3M10.5 2v3" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>')
ICO_CANDADO = svg('<rect x="3.5" y="7" width="9" height="6.5" rx="1.6" fill="none" stroke="currentColor" stroke-width="1.4"/>'
                  '<path d="M5.5 7V5.2a2.5 2.5 0 0 1 5 0V7" fill="none" stroke="currentColor" stroke-width="1.4"/>')
ICO_AREA = svg('<path d="M8 1.8l5.4 3.1v6.2L8 14.2l-5.4-3.1V4.9z M2.8 5L8 8l5.2-3M8 8v6" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/>')
ICO_TABLERO = svg('<path d="M8 2l6 3-6 3-6-3z M2 8l6 3 6-3 M2 11l6 3 6-3" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/>')
ICO_GRAFO = svg('<circle cx="3.5" cy="8" r="2" fill="none" stroke="currentColor" stroke-width="1.4"/><circle cx="12.5" cy="3.5" r="2" fill="none" stroke="currentColor" stroke-width="1.4"/>'
                '<circle cx="12.5" cy="12.5" r="2" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M5.3 7.1l5.4-2.7M5.3 8.9l5.4 2.7" stroke="currentColor" stroke-width="1.4"/>')
ICO_BUSCAR = svg('<circle cx="7" cy="7" r="4.6" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M10.4 10.4L14 14" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>')
ICO_CHEVRON = svg('<path d="M4.5 6l3.5 3.5L11.5 6" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>', "ico chev")
ICO_SEP = svg('<path d="M6 3.5l4.5 4.5L6 12.5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>')
ICO_APP = svg('<path d="M5.2 8.3l2 2 3.8-4.4" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>')

ICO_ESTADO = {
    "pendiente": svg('<circle cx="8" cy="8" r="6" fill="none" stroke="#8b8b96" stroke-width="1.6"/>', "est"),
    "en-curso": svg('<circle cx="8" cy="8" r="6" fill="none" stroke="#f97316" stroke-width="1.6"/><path d="M8 4a4 4 0 0 0 0 8z" fill="#f97316"/>', "est"),
    "bloqueada": svg('<circle cx="8" cy="8" r="6" fill="none" stroke="#ef4444" stroke-width="1.6"/><path d="M4.1 11.9l7.8-7.8" stroke="#ef4444" stroke-width="1.6"/>', "est"),
    "hecha": svg('<circle cx="8" cy="8" r="7" fill="#22c55e"/><path d="M5 8.2l2 2 4-4.3" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>', "est"),
}
NOMBRE_PRIORIDAD = {1: "Prioridad alta", 2: "Prioridad media", 3: "Prioridad baja"}


def ico_prioridad(p):
    llenas = 4 - max(1, min(3, int(p)))
    barras = "".join(
        f'<rect x="{2 + i * 4}" y="{11 - (i + 1) * 3}" width="2.6" height="{(i + 1) * 3 + 1}" rx=".8" fill="{"#eab308" if i < llenas else "#d4d4d8"}"/>'
        for i in range(3))
    return svg(barras)


def tarjeta(tid, tareas, ef, areas, hoy):
    t = tareas[tid]
    e = ef[tid]
    ca = color_area(t["area"], areas)
    chips = [f'<span class="chip ico-only" title="{NOMBRE_PRIORIDAD.get(t["prioridad"], "Prioridad")}">{ico_prioridad(t["prioridad"])}</span>',
             f'<span class="chip"><i class="dot" style="--a:{ca}"></i>{esc(t["area"])}</span>']
    if e == "bloqueada":
        pend = [tareas[d]["titulo"] for d in t["bloqueada_por"] if tareas[d]["estado"] != "hecha"]
        extra = f" +{len(pend) - 1}" if len(pend) > 1 else ""
        chips.append(f'<span class="chip espera" title="Espera a: {esc(", ".join(pend))}">{ICO_CANDADO}<span>{esc(pend[0])}</span>{extra}</span>')
    if t.get("fecha"):
        vencida = e != "hecha" and t["fecha"] < hoy
        chips.append(f'<span class="chip fecha{" venc" if vencida else ""}">{ICO_FECHA}{esc(fecha_corta(t["fecha"]))}</span>')
    nota = f'<p class="nota">{esc(t["notas"])}</p>' if t.get("notas") else ""
    return (f'<article class="t {e}" data-area="{esc(t["area"])}" data-q="{esc((tid + " " + t["titulo"] + " " + t.get("notas", "")).lower())}">'
            f'<div class="tid">{ICO_TAREA}{esc(tid)}</div>'
            f'<h4>{esc(t["titulo"])}</h4>{nota}'
            f'<div class="chips">{"".join(chips)}</div></article>')


def kanban_html(areas, tareas, ef, hoy):
    cols = []
    for clave, nombre in COLUMNAS:
        ids = [i for i in tareas if ef[i] == clave]
        ids.sort(key=lambda x: (tareas[x]["prioridad"], tareas[x].get("fecha", "9999"), x))
        cuerpo = "".join(tarjeta(i, tareas, ef, areas, hoy) for i in ids)
        cols.append(f'<section class="col {clave}"><h3>{ICO_ESTADO[clave]}<span>{nombre}</span><b>{len(ids)}</b></h3>'
                    f'<div class="cards">{cuerpo}<p class="vacio">Nada por aquí</p></div></section>')
    return f'<div class="kanban">{"".join(cols)}</div>'


def grafo_svg(tareas, ef, areas):
    memo = {}
    for tid in tareas:
        profundidad(tid, tareas, memo)
    capas = {}
    for tid, p in memo.items():
        capas.setdefault(p, []).append(tid)
    conectadas = {tid for tid, t in tareas.items() if t["bloqueada_por"]} | {
        d for t in tareas.values() for d in t["bloqueada_por"]}
    capas = {p: [x for x in ids if x in conectadas] for p, ids in capas.items()}
    capas = {p: ids for p, ids in capas.items() if ids}
    if not capas:
        return "<p class='vacio on'>No hay dependencias todavía.</p>"
    W, H, GX, GY = 232, 62, 52, 16
    pos = {}
    for col, p in enumerate(sorted(capas)):
        for fila, tid in enumerate(sorted(capas[p], key=lambda x: (tareas[x]["area"], tareas[x]["prioridad"], x))):
            pos[tid] = (24 + col * (W + GX), 24 + fila * (H + GY))
    ancho = max(x for x, _ in pos.values()) + W + 24
    alto = max(y for _, y in pos.values()) + H + 24
    o = [f'<svg viewBox="0 0 {ancho} {alto}" width="{ancho}" height="{alto}" xmlns="http://www.w3.org/2000/svg">',
         '<defs><marker id="f" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto">'
         '<path d="M0,0 L9,4.5 L0,9 z" fill="#a1a1aa"/></marker>'
         '<filter id="s" x="-5%" y="-10%" width="110%" height="130%"><feDropShadow dx="0" dy="1" stdDeviation="1.2" flood-opacity=".08"/></filter></defs>']
    for tid, t in tareas.items():
        if tid not in pos:
            continue
        for d in t["bloqueada_por"]:
            x1, y1 = pos[d][0] + W, pos[d][1] + H / 2
            x2, y2 = pos[tid][0], pos[tid][1] + H / 2
            mx = (x1 + x2) / 2
            o.append(f'<path d="M{x1},{y1} C{mx},{y1} {mx},{y2} {x2},{y2}" fill="none" stroke="#c7c7cf" stroke-width="1.5" marker-end="url(#f)"/>')
    etiqueta = dict(COLUMNAS)
    for tid, (x, y) in pos.items():
        t = tareas[tid]
        c = COLORES[ef[tid]]
        ca = color_area(t["area"], areas)
        tit = t["titulo"]
        l1, l2 = tit, ""
        if len(tit) > 28:
            corte = tit.rfind(" ", 0, 28)
            corte = corte if corte > 12 else 28
            l1, l2 = tit[:corte], tit[corte:].strip()
            if len(l2) > 28:
                l2 = l2[:27] + "…"
        tinta = "#9a9aa5" if ef[tid] == "hecha" else "#18181b"
        o.append(f'<g><title>{esc(tit)} [{etiqueta[ef[tid]]}]</title>'
                 f'<rect x="{x}" y="{y}" width="{W}" height="{H}" rx="10" fill="#fff" stroke="#e4e4e7" filter="url(#s)"/>'
                 f'<rect x="{x}" y="{y + 10}" width="3" height="{H - 20}" rx="1.5" fill="{c}"/>'
                 f'<text x="{x + 14}" y="{y + 21}" fill="{tinta}" font-size="13" font-weight="600">{esc(l1)}</text>'
                 + (f'<text x="{x + 14}" y="{y + 37}" fill="{tinta}" font-size="13" font-weight="600">{esc(l2)}</text>' if l2 else "")
                 + f'<circle cx="{x + 18}" cy="{y + H - 12}" r="3.5" fill="{ca}"/>'
                 f'<text x="{x + 27}" y="{y + H - 8}" fill="#71717a" font-size="11">{esc(t["area"])} · {etiqueta[ef[tid]]}</text></g>')
    o.append("</svg>")
    return "".join(o)


CSS = """
:root{--ink:#18181b;--mut:#71717a;--dim:#a1a1aa;--line:#e4e4e7;--panel:#f4f4f6;--card:#fff;--acc:#2f80ed}
*{box-sizing:border-box}
html,body{height:100%}
body{margin:0;color:var(--ink);font:14px/1.45 -apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",Inter,system-ui,sans-serif;-webkit-font-smoothing:antialiased;
  background:#4f5591 linear-gradient(135deg,#3f4a8a 0%,#6b5b95 45%,#a77e9c 75%,#d7a7a5 100%) fixed}
.ico{width:16px;height:16px;flex:none;display:block}
.app{display:flex;height:100vh;padding:8px 8px 8px 0}
/* barra lateral */
.lat{width:300px;flex:none;color:#f4f4fb;padding:14px 14px 16px;display:flex;flex-direction:column;gap:4px;overflow-y:auto}
.buscar{display:flex;align-items:center;gap:9px;background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.12);border-radius:10px;padding:0 12px;margin:2px 0 14px;color:rgba(255,255,255,.7)}
.buscar input{flex:1;min-width:0;background:none;border:0;outline:none;color:#fff;font:inherit;font-size:15px;padding:9px 0}
.buscar input::placeholder{color:rgba(255,255,255,.65)}
.buscar:focus-within{background:rgba(255,255,255,.2);border-color:rgba(255,255,255,.3)}
.nav{display:flex;align-items:center;gap:12px;width:100%;background:none;border:0;color:inherit;font:inherit;font-size:15px;text-align:left;padding:7px 12px;border-radius:8px;cursor:pointer}
.nav .ico{opacity:.8}
.nav:hover{background:rgba(255,255,255,.08)}
.nav.on{background:rgba(255,255,255,.16)}
.nav:focus-visible,.f:focus-visible{outline:2px solid #fff;outline-offset:-2px}
.sec{display:flex;align-items:center;gap:4px;font-size:12.5px;font-weight:600;color:rgba(255,255,255,.72);padding:18px 12px 6px}
.sec .chev{width:12px;height:12px}
.f .dot{width:9px;height:9px;margin:0 3px}
.f b{margin-left:auto;font-weight:500;font-size:12.5px;color:rgba(255,255,255,.6)}
.progreso{margin-top:auto;padding:16px 12px 0;font-size:13px;color:rgba(255,255,255,.8)}
.progreso .l{display:flex;justify-content:space-between;margin-bottom:7px}.progreso .l b{color:#fff}
.bar{height:6px;background:rgba(255,255,255,.18);border-radius:99px;overflow:hidden}.bar i{display:block;height:100%;background:#4ade80;border-radius:99px}
/* panel principal */
.main{flex:1;min-width:0;background:var(--panel);border-radius:14px;display:flex;flex-direction:column;overflow:hidden;box-shadow:0 10px 40px rgba(20,20,50,.25)}
.top{display:flex;align-items:center;gap:12px;padding:14px 24px;border-bottom:1px solid var(--line);background:rgba(255,255,255,.55)}
.logo{width:30px;height:30px;border-radius:8px;background:linear-gradient(160deg,#3b9bff,#1f6fe5);display:grid;place-items:center;box-shadow:inset 0 0 0 1px rgba(255,255,255,.2)}
.logo .ico{width:20px;height:20px}
.top h1{margin:0;font-size:18px;font-weight:600;letter-spacing:-.01em}
.top .sep{color:var(--dim)}
.migas{display:flex;align-items:center;gap:8px;color:var(--mut);font-size:15px}
.gen{margin-left:auto;color:var(--dim);font-size:12.5px}
.bar2{display:flex;align-items:center;gap:10px;padding:14px 24px;border-bottom:1px solid var(--line)}
.bar2 h2{margin:0;font-size:16px;font-weight:600;display:flex;align-items:center;gap:10px}
.cnt{font-size:12px;font-weight:600;color:#5b6ee1;background:#e3e7fb;border-radius:6px;padding:1px 7px}
.vista{display:none;flex:1;min-height:0}.vista.on{display:flex}
/* tablero */
.kanban{display:flex;gap:14px;padding:16px 20px 20px;overflow-x:auto;flex:1;min-height:0;align-items:stretch}
.col{width:320px;flex:none;background:rgba(24,24,27,.045);border-radius:14px;display:flex;flex-direction:column;min-height:0}
.col h3{margin:0;padding:14px 16px 10px;display:flex;align-items:center;gap:10px;font-size:15.5px;font-weight:600}
.col h3 .est{width:18px;height:18px}
.col h3 b{font-size:12px;font-weight:600;color:var(--mut);background:rgba(24,24,27,.07);border-radius:6px;padding:1px 8px}
.cards{display:flex;flex-direction:column;gap:10px;padding:2px 10px 12px;overflow-y:auto;min-height:0}
.t{background:var(--card);border:1px solid #ebebee;border-radius:10px;padding:12px 14px;box-shadow:0 1px 2px rgba(0,0,0,.04);transition:box-shadow .12s,border-color .12s}
.t:hover{border-color:#dcdce1;box-shadow:0 4px 14px rgba(0,0,0,.07)}
.tid{display:flex;align-items:center;gap:8px;font-size:13px;color:var(--mut);margin-bottom:6px}
.tid .ico{color:var(--acc);width:15px;height:15px}
.t h4{margin:0;font-size:15px;font-weight:600;line-height:1.35}
.t.hecha{background:rgba(255,255,255,.72)}
.t.hecha h4{color:#8a8a94;font-weight:500}
.nota{margin:5px 0 0;font-size:12.5px;color:var(--mut);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.t:hover .nota{-webkit-line-clamp:unset}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:11px}
.chip{display:inline-flex;align-items:center;gap:6px;max-width:100%;border:1px solid var(--line);border-radius:6px;padding:2px 8px;font-size:13px;color:#52525b;background:#fff;white-space:nowrap}
.chip .ico{width:14px;height:14px;color:var(--mut)}
.chip.ico-only{padding:3px 6px}
.dot{width:8px;height:8px;border-radius:50%;background:var(--a);flex:none}
.chip.espera{color:#b45309;border-color:#fde3c0;background:#fffaf2}.chip.espera .ico{color:#d97706}
.chip.espera span{overflow:hidden;text-overflow:ellipsis;max-width:170px}
.chip.venc{color:#dc2626;border-color:#fecaca;background:#fff5f5}.chip.venc .ico{color:#dc2626}
.vacio{display:none;color:var(--dim);text-align:center;padding:18px 0;margin:0;font-size:13px}
.vacio.on,.cards:not(:has(.t:not(.hide)))>.vacio{display:block}
.hide{display:none!important}
/* dependencias */
#v-grafo{flex-direction:column;padding:16px 24px 20px;gap:12px}
.ayuda{color:var(--mut);font-size:13px;margin:0}
.leyenda{display:flex;gap:18px;flex-wrap:wrap;color:var(--mut);font-size:13px}
.leyenda span{display:inline-flex;align-items:center;gap:7px}.leyenda .est{width:15px;height:15px}
.grafo{flex:1;min-height:0;background:#fff;border:1px solid var(--line);border-radius:12px;overflow:auto;cursor:grab}
.grafo.arr{cursor:grabbing;user-select:none}
.grafo svg{display:block;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Inter,system-ui,sans-serif}
@media(max-width:860px){
  .app{flex-direction:column;height:auto;min-height:100vh;padding:0 8px 8px}
  .lat{width:auto;padding:12px 8px}
  .lat .navs{display:flex;gap:4px}
  .areas{display:flex;flex-wrap:wrap;gap:4px}.areas .f{width:auto;padding:5px 10px;font-size:14px}.areas .f b{margin-left:6px}
  .sec{padding:12px 4px 6px}.progreso{padding:12px 4px 4px}
  .main{min-height:80vh}
  .top,.bar2{padding:12px 16px}.gen{display:none}
  .kanban{padding:14px 12px}.col{width:min(86vw,320px)}
}
@media(prefers-reduced-motion:reduce){.t{transition:none}}
"""

JS = """
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
let area="",q="";
function aplicar(){
  $$('.t').forEach(t=>t.classList.toggle('hide',!((!area||t.dataset.area===area)&&(!q||t.dataset.q.includes(q)))));
  $$('.col').forEach(c=>c.querySelector('h3 b').textContent=c.querySelectorAll('.t:not(.hide)').length);
  $('#total').textContent=$$('.t:not(.hide)').length;
}
$$('.f').forEach(b=>b.onclick=()=>{area=b.dataset.f;$$('.f').forEach(x=>x.classList.toggle('on',x===b));aplicar()});
$('#q').oninput=e=>{q=e.target.value.trim().toLowerCase();aplicar()};
addEventListener('keydown',e=>{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){e.preventDefault();$('#q').focus()}});
const titulos={kanban:'Tablero',grafo:'Dependencias'};
$$('.nav').forEach(b=>b.onclick=()=>{const v=b.dataset.v;$$('.nav').forEach(x=>x.classList.toggle('on',x===b));
  $$('.vista').forEach(x=>x.classList.toggle('on',x.id==='v-'+v));$$('.vt').forEach(x=>x.textContent=titulos[v])});
const g=$('.grafo');let dx=null;
g.onmousedown=e=>{dx=[e.clientX,e.clientY,g.scrollLeft,g.scrollTop];g.classList.add('arr')};
addEventListener('mouseup',()=>{dx=null;g.classList.remove('arr')});
addEventListener('mousemove',e=>{if(dx){g.scrollLeft=dx[2]-(e.clientX-dx[0]);g.scrollTop=dx[3]-(e.clientY-dx[1])}});
"""


def construir():
    areas, tareas = cargar()
    ef = {tid: estado_efectivo(t, tareas) for tid, t in tareas.items()}
    hoy = date.today().isoformat()
    total = len(tareas)
    hechas = sum(v == "hecha" for v in ef.values())
    pct = 100 * hechas // max(total, 1)
    por_area = {}
    for tid, t in tareas.items():
        por_area.setdefault(t["area"], []).append(tid)
    orden = [a for a in areas if a in por_area] + [a for a in por_area if a not in areas]
    filtros = f'<button class="nav f on" data-f="">{ICO_AREA}Todas<b>{sum(v != "hecha" for v in ef.values())}</b></button>' + "".join(
        f'<button class="nav f" data-f="{esc(a)}"><i class="dot" style="--a:{color_area(a, areas)}"></i>{esc(a)}'
        f'<b title="pendientes">{sum(ef[i] != "hecha" for i in por_area[a])}</b></button>' for a in orden)
    leyenda = "".join(f'<span>{ICO_ESTADO[k]}{n}</span>' for k, n in COLUMNAS)
    pagina = f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Gestor de tareas</title>
<style>{CSS}</style></head><body><div class="app">
<aside class="lat">
<label class="buscar">{ICO_BUSCAR}<input id="q" type="search" placeholder="Buscar" aria-label="Buscar tarea"></label>
<div class="navs"><button class="nav on" data-v="kanban">{ICO_TABLERO}Tablero</button><button class="nav" data-v="grafo">{ICO_GRAFO}Dependencias</button></div>
<div class="sec">Áreas {ICO_CHEVRON}</div>
<div class="areas">{filtros}</div>
<div class="progreso"><div class="l"><span><b>{pct}%</b> completado</span><span>{hechas} de {total}</span></div>
<div class="bar"><i style="width:{pct}%"></i></div></div>
</aside>
<main class="main">
<div class="top"><span class="logo">{ICO_APP}</span><h1>Gestor de tareas</h1><span class="sep">{ICO_SEP}</span>
<span class="migas">{ICO_TABLERO}<span class="vt">Tablero</span></span>
<span class="gen">Generado desde <code>tareas.json</code> el {esc(fecha_corta(hoy))}</span></div>
<div class="bar2"><h2>{ICO_TABLERO}<span class="vt">Tablero</span><span class="cnt" id="total">{total}</span></h2></div>
<div class="vista on" id="v-kanban">{kanban_html(areas, tareas, ef, hoy)}</div>
<div class="vista" id="v-grafo"><p class="ayuda">Cada flecha va de lo que hay que hacer antes a lo que desbloquea. Arrastra para moverte; pasa el ratón por un nodo para ver el título completo.</p>
<div class="leyenda">{leyenda}</div><div class="grafo">{grafo_svg(tareas, ef, areas)}</div></div>
</main></div>
<script>{JS}</script></body></html>"""
    SALIDA.write_text(pagina, encoding="utf-8")
    print(f"OK: {SALIDA} ({total} tareas, {hechas} hechas)")


if __name__ == "__main__":
    construir()
    if "--serve" in sys.argv:
        import functools
        import http.server
        h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(AQUI))
        print("http://localhost:8770/index.html")
        http.server.ThreadingHTTPServer(("127.0.0.1", 8770), h).serve_forever()
