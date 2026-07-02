"use client";
import { useMemo, useRef, useState } from "react";

export type MapNode = { id: string; label: string; community: number; clabel: string; type: string; country: string; deg: number; x: number; y: number; topics: string[]; oaid: string };
type Edge = { s: string; t: string };
const VW = 1200, VH = 780, PETROL = "#0e7490";
const col = (c: number) => `hsl(${(c * 47) % 360} 48% 62%)`;

export default function DemandMap({ nodes, edges, highlight, onSelect }: { nodes: MapNode[]; edges: Edge[]; highlight: string[]; onSelect: (n: MapNode) => void }) {
  const [view, setView] = useState({ k: 1, x: 0, y: 0 });
  const [hover, setHover] = useState<string | null>(null);
  const drag = useRef<{ x: number; y: number; vx: number; vy: number } | null>(null);
  const meta = useMemo(() => Object.fromEntries(nodes.map(n => [n.id, n])), [nodes]);
  const H = new Set(highlight); const hit = (n: MapNode) => H.has(n.id);
  const inv = 1 / view.k;
  const showEdges = view.k >= 1.2;
  const showLabels = view.k >= 2;

  const comms = useMemo(() => {
    const m: Record<number, { x: number; y: number; n: number; lab: string }> = {};
    for (const n of nodes) { (m[n.community] ??= { x: 0, y: 0, n: 0, lab: n.clabel }); m[n.community].x += n.x; m[n.community].y += n.y; m[n.community].n++; }
    return Object.values(m).filter(v => v.n >= 6).map(v => ({ x: v.x / v.n, y: v.y / v.n, n: v.n, lab: v.lab }));
  }, [nodes]);

  function onWheel(e: React.WheelEvent) {
    const r = (e.currentTarget as SVGElement).getBoundingClientRect();
    const mx = ((e.clientX - r.left) / r.width) * VW, my = ((e.clientY - r.top) / r.height) * VH;
    const k2 = Math.min(8, Math.max(0.8, view.k * (e.deltaY < 0 ? 1.12 : 0.89)));
    setView(v => ({ k: k2, x: mx - (mx - v.x) * (k2 / v.k), y: my - (my - v.y) * (k2 / v.k) }));
  }
  const hitCount = nodes.filter(hit).length;

  return (
    <div>
      <div className="mb-2 flex items-center gap-3 text-xs text-slate-500">
        <span className="font-medium text-slate-700">{nodes.length} organisations · {comms.length} markets</span>
        <span className="rounded bg-cyan-50 px-2 py-0.5 text-cyan-800">{hitCount} highlighted</span>
        <span className="ml-auto text-slate-400">scroll to zoom · drag to pan</span>
        <button onClick={() => setView({ k: 1, x: 0, y: 0 })} className="rounded border border-slate-200 px-2 py-0.5 hover:border-slate-400">reset</button>
      </div>
      <svg viewBox={`0 0 ${VW} ${VH}`} className="w-full cursor-grab rounded-lg border border-slate-200 bg-white active:cursor-grabbing" style={{ maxHeight: 620 }}
        onWheel={onWheel}
        onPointerDown={e => { drag.current = { x: e.clientX, y: e.clientY, vx: view.x, vy: view.y }; }}
        onPointerMove={e => { if (!drag.current) return; const r = (e.currentTarget as SVGElement).getBoundingClientRect(); setView(v => ({ ...v, x: drag.current!.vx + (e.clientX - drag.current!.x) * (VW / r.width), y: drag.current!.vy + (e.clientY - drag.current!.y) * (VH / r.height) })); }}
        onPointerUp={() => { drag.current = null; }}>
        <g transform={`translate(${view.x} ${view.y}) scale(${view.k})`}>
          {showEdges && edges.map((e, i) => { const a = meta[e.s], b = meta[e.t]; if (!a || !b) return null;
            return <line key={i} x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="#cbd5e1" strokeWidth={0.4 * inv} strokeOpacity={0.4} />; })}
          {nodes.map(n => { const h = hit(n); const r = (h ? 4 : 2.6) + Math.sqrt(Number.isFinite(n.deg) ? Math.max(0, n.deg) : 1) * 0.5;
            return <circle key={n.id} cx={n.x} cy={n.y} r={r} fill={h ? PETROL : col(n.community)} opacity={h ? 0.95 : 0.45}
              stroke={hover === n.id ? "#0f172a" : "none"} strokeWidth={1.2 * inv}
              onClick={() => onSelect(n)} onMouseEnter={() => setHover(n.id)} onMouseLeave={() => setHover(null)}
              style={{ cursor: "pointer", transition: "cx .7s cubic-bezier(.22,1,.36,1), cy .7s cubic-bezier(.22,1,.36,1), fill .5s ease" }} />; })}
          {comms.map((c, i) => <text key={i} x={c.x} y={c.y} textAnchor="middle" fontSize={Math.min(18, 9 + c.n * 0.25) * inv} fontWeight={600} fill="#334155" opacity={0.8} style={{ pointerEvents: "none" }}>{c.lab}</text>)}
          {showLabels && nodes.filter(n => n.deg >= 5 || hit(n)).map(n => <text key={"l" + n.id} x={n.x} y={n.y - 4 * inv} textAnchor="middle" fontSize={6.5 * inv} fill="#475569" style={{ pointerEvents: "none" }}>{n.label}</text>)}
          {hover && meta[hover] && view.k < 2 && <text x={meta[hover].x} y={meta[hover].y - 6 * inv} textAnchor="middle" fontSize={9 * inv} fontWeight={600} fill="#0f172a" style={{ pointerEvents: "none" }}>{meta[hover].label}</text>}
        </g>
      </svg>
    </div>
  );
}
