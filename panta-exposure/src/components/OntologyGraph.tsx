"use client";
import { useMemo, useState } from "react";

type Subfield = { field: string; n_orgs: number; concepts: { concept: string; orgs: number }[] };
const VW = 1200, VH = 760, PETROL = "#0e7490";
const col = (i: number) => `hsl(${(i * 36 + 8) % 360} 58% 52%)`;
const colSoft = (i: number) => `hsl(${(i * 36 + 8) % 360} 55% 70%)`;

// The bioproteomics ontology drawn as RELATIONSHIPS: each subfield is a hub linked to its concepts;
// concept size = how many organisations work on it. Click a concept to pull up those organisations.
export default function OntologyGraph({ tree, active, onConcept }: { tree: Subfield[]; active: string | null; onConcept: (c: string) => void }) {
  const [hover, setHover] = useState<string | null>(null);
  const subs = tree.slice(0, 10);

  const layout = useMemo(() => {
    const cx = VW / 2, cy = VH / 2, R1 = 215, R2 = 340;
    const maxOrg = Math.max(...subs.flatMap(s => s.concepts.map(c => c.orgs)), 1);
    return subs.map((s, i) => {
      const a = (2 * Math.PI * i) / subs.length - Math.PI / 2;
      const sx = cx + Math.cos(a) * R1, sy = cy + Math.sin(a) * R1;
      const cs = s.concepts.slice(0, 8);
      const concepts = cs.map((c, j) => {
        const spread = 0.42, ca = a + (cs.length > 1 ? (j - (cs.length - 1) / 2) * (spread / (cs.length - 1)) * 2 : 0);
        return { ...c, x: cx + Math.cos(ca) * R2, y: cy + Math.sin(ca) * R2, r: 3 + Math.sqrt(c.orgs / maxOrg) * 9 };
      });
      return { ...s, i, a, x: sx, y: sy, concepts };
    });
  }, [subs]);

  return (
    <div>
      <div className="mb-2 text-xs text-slate-500">Bioproteomics ontology as a relationship map — each subfield links to its concepts; node size = organisations working on it. <b className="text-cyan-700">Click a concept</b> to pull up those organisations.</div>
      <svg viewBox={`0 0 ${VW} ${VH}`} className="w-full rounded-lg border border-slate-200 bg-white" style={{ maxHeight: 640 }}>
        <text x={VW / 2} y={VH / 2} textAnchor="middle" dominantBaseline="middle" fontSize={13} fontWeight={700} fill="#94a3b8">Bioproteomics</text>
        {/* center → subfield spokes */}
        {layout.map(s => <line key={"c" + s.i} x1={VW / 2} y1={VH / 2} x2={s.x} y2={s.y} stroke="#e2e8f0" strokeWidth={1} />)}
        {/* subfield → concept links */}
        {layout.map(s => s.concepts.map((c, j) => <line key={"l" + s.i + j} x1={s.x} y1={s.y} x2={c.x} y2={c.y}
          stroke={active === c.concept ? PETROL : colSoft(s.i)} strokeWidth={active === c.concept ? 2 : 1} strokeOpacity={active === c.concept ? 0.9 : 0.45} />))}
        {/* concept nodes */}
        {layout.map(s => s.concepts.map((c, j) => { const on = active === c.concept || hover === c.concept;
          return <g key={"n" + s.i + j} style={{ cursor: "pointer" }} onClick={() => onConcept(c.concept)} onMouseEnter={() => setHover(c.concept)} onMouseLeave={() => setHover(null)}>
            <circle cx={c.x} cy={c.y} r={c.r} fill={active === c.concept ? PETROL : col(s.i)} opacity={on ? 1 : 0.8} stroke={on ? "#0f172a" : "white"} strokeWidth={on ? 1.2 : 0.6} />
            {on && <text x={c.x} y={c.y - c.r - 3} textAnchor="middle" fontSize={11} fontWeight={600} fill="#0f172a">{c.concept} · {c.orgs}</text>}
          </g>; }))}
        {/* subfield hubs */}
        {layout.map(s => <g key={"s" + s.i}>
          <circle cx={s.x} cy={s.y} r={9 + Math.sqrt(s.n_orgs) / 9} fill={col(s.i)} stroke="white" strokeWidth={2} />
          <text x={s.x + (Math.cos(s.a) >= 0 ? 14 : -14)} y={s.y} textAnchor={Math.cos(s.a) >= 0 ? "start" : "end"} dominantBaseline="middle" fontSize={12} fontWeight={700} fill="#1e293b">{s.field}</text>
          <text x={s.x + (Math.cos(s.a) >= 0 ? 14 : -14)} y={s.y + 13} textAnchor={Math.cos(s.a) >= 0 ? "start" : "end"} fontSize={10} fill="#94a3b8">{s.n_orgs} orgs</text>
        </g>)}
      </svg>
    </div>
  );
}
