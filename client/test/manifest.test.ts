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
