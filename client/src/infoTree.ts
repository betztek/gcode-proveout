// Program info (server request gcodeProveout/programInfo) as a tree model. Pure: no vscode.

export interface ToolChange { line: number; tool: number | null; comment: string; h: number[]; d: number[] }
export interface Extent { frame: string; axis: string; low: number; low_line: number; high: number; high_line: number }
export interface Gap { line: number; message: string }
export interface ProgramInfo {
  tools: ToolChange[];
  extents: Extent[];
  gaps: Gap[];
  error: string | null;
  scope: string;
}

export interface InfoNode {
  label: string;
  description?: string;
  tooltip?: string;
  line?: number;
  children?: InfoNode[];
}

const AXIS_ORDER = "XYZABC";
const ROTARY = "ABC";

function toolNode(t: ToolChange): InfoNode {
  const label = t.tool === null ? "T? (not resolved)" : `T${String(t.tool)}${t.comment ? `  ${t.comment}` : ""}`;
  const offsets = [...t.h.map((h) => `H${String(h)}`), ...t.d.map((d) => `D${String(d)}`)];
  return { label, description: [`line ${String(t.line)}`, ...offsets].join(" · "), line: t.line };
}

function extentNode(e: Extent): InfoNode {
  const span = e.high - e.low;
  const size = ROTARY.includes(e.axis)
    ? `${span.toFixed(4)} deg`
    : `${span.toFixed(4)} in (${(span * 25.4).toFixed(2)} mm)`;
  return {
    label: `${e.axis} ${e.low.toFixed(4)} to ${e.high.toFixed(4)}`,
    description: `${size} · lines ${String(e.low_line)}, ${String(e.high_line)}`,
    line: e.low_line,
  };
}

export function infoTree(info: ProgramInfo): InfoNode[] {
  const scope: InfoNode = { label: "Scope", description: info.scope, tooltip: info.scope };
  if (info.error !== null) {
    return [scope, { label: `Not analyzed: ${info.error}` }];
  }
  const frames = [...new Set(info.extents.map((e) => e.frame))];
  const gaps = info.gaps.length;
  const plural = gaps === 1 ? "gap" : "gaps";
  return [
    scope,
    { label: "Tools", description: `${String(info.tools.length)} changes`, children: info.tools.map(toolNode) },
    {
      label: gaps ? `Extents (incomplete: ${String(gaps)} ${plural})` : "Extents",
      children: frames.map((frame) => ({
        label: frame,
        children: info.extents
          .filter((e) => e.frame === frame)
          .sort((a, b) => AXIS_ORDER.indexOf(a.axis) - AXIS_ORDER.indexOf(b.axis))
          .map(extentNode),
      })),
    },
    {
      label: `Gaps (${String(gaps)})`,
      children: info.gaps.map((g) => ({ label: `line ${String(g.line)}`, description: g.message, tooltip: g.message, line: g.line })),
    },
  ];
}
