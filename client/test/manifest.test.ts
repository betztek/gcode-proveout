import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

interface Manifest {
  engines: { vscode: string };
  devDependencies: Record<string, string>;
}

const manifest = JSON.parse(
  readFileSync(new URL("../package.json", import.meta.url), "utf8"),
) as Manifest;

describe("package.json", () => {
  it("does not type against a newer VS Code API than it declares (vsce refuses that)", () => {
    const engine = manifest.engines.vscode.replace(/^[\^~]/, "");
    const types = (manifest.devDependencies["@types/vscode"] ?? "").replace(/^[\^~]/, "");
    expect(types.split(".").slice(0, 2)).toEqual(engine.split(".").slice(0, 2));
  });
});

describe("contributions", () => {
  const source = readFileSync(new URL("../src/extension.ts", import.meta.url), "utf8");
  const registered = [...source.matchAll(/registerCommand\("([^"]+)"/g)].map((m) => m[1]);
  const full = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf8")) as {
    contributes: { commands: { command: string }[]; languages: { extensions: string[] }[] };
  };

  it("every registered command is contributed, and only those", () => {
    expect(new Set(full.contributes.commands.map((c) => c.command))).toEqual(new Set(registered));
  });

  it("claims .nc files only (D3)", () => {
    expect(full.contributes.languages.flatMap((l) => l.extensions)).toEqual([".nc"]);
  });
});
