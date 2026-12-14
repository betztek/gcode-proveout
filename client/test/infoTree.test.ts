import { describe, expect, it } from "vitest";
import { infoTree, type ProgramInfo } from "../src/infoTree.js";

const info: ProgramInfo = {
  tools: [{ line: 2, tool: 3, comment: "1/2 EM", h: [3], d: [] }, { line: 9, tool: null, comment: "", h: [], d: [] }],
  extents: [
    { frame: "G54", axis: "Y", low: -1.5, low_line: 4, high: 0, high_line: 3 },
    { frame: "G54", axis: "X", low: -2, low_line: 5, high: 3.25, high_line: 4 },
  ],
  gaps: [{ line: 3, message: "travel to the first position ... is not included" }],
  error: null,
  scope: "Commanded positions in program coordinates. Not machine travel.",
};

describe("infoTree", () => {
  it("starts with what the view covers, never a pass/fail verdict", () => {
    const [scope] = infoTree(info);
    expect(scope?.label).toBe("Scope");
    expect(scope?.tooltip).toContain("Not machine travel");
    const all = JSON.stringify(infoTree(info));
    expect(all).not.toMatch(/\b(OK|safe|pass(ed)?)\b/i);
  });

  it("lists tools with line, comment and offsets; an unknown tool says so", () => {
    const tools = infoTree(info).find((n) => n.label === "Tools");
    expect(tools?.children?.map((c) => c.label)).toEqual(["T3  1/2 EM", "T? (not resolved)"]);
    expect(tools?.children?.[0]?.description).toBe("line 2 · H3");
    expect(tools?.children?.[0]?.line).toBe(2);
  });

  it("groups extents by frame, axes in X Y Z A B C order, imperial with metric", () => {
    const extents = infoTree(info).find((n) => n.label.startsWith("Extents"));
    const g54 = extents?.children?.[0];
    expect(g54?.label).toBe("G54");
    expect(g54?.children?.map((c) => c.label)).toEqual(["X -2.0000 to 3.2500", "Y -1.5000 to 0.0000"]);
    expect(g54?.children?.[0]?.description).toBe("5.2500 in (133.35 mm) · lines 5, 4");
  });

  it("marks extents incomplete when there is any gap", () => {
    const extents = infoTree(info).find((n) => n.label.startsWith("Extents"));
    expect(extents?.label).toBe("Extents (incomplete: 1 gap)");
    const gaps = infoTree(info).find((n) => n.label.startsWith("Gaps"));
    expect(gaps?.children?.[0]).toMatchObject({ label: "line 3", line: 3 });
  });

  it("a file that does not parse shows only the error", () => {
    const tree = infoTree({ ...info, tools: [], extents: [], gaps: [], error: "line 2: bad" });
    expect(tree.map((n) => n.label)).toEqual(["Scope", "Not analyzed: line 2: bad"]);
  });
});
