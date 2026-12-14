// The package scripts refuse to build a .vsix without the right server binary (milestone 6).
import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

const script = fileURLToPath(new URL("../scripts/require-server.mjs", import.meta.url));

function run(platform: string, dir: string): number {
  try {
    execFileSync(process.execPath, [script, platform, dir], { stdio: "pipe" });
    return 0;
  } catch (e) {
    return (e as { status: number }).status;
  }
}

function withServer(...names: string[]): string {
  const dir = mkdtempSync(join(tmpdir(), "gp-"));
  mkdirSync(join(dir, "server"));
  for (const name of names) writeFileSync(join(dir, "server", name), "x");
  return dir;
}

describe("require-server", () => {
  it("passes when the platform's binary is there", () => {
    expect(run("linux", withServer("gcode-proveout-server"))).toBe(0);
    expect(run("win32", withServer("gcode-proveout-server.exe"))).toBe(0);
  });

  it("fails when it is missing", () => {
    expect(run("linux", withServer())).toBe(1);
  });

  it("fails when the folder holds only the other platform's binary", () => {
    expect(run("win32", withServer("gcode-proveout-server"))).toBe(1);
    expect(run("linux", withServer("gcode-proveout-server.exe"))).toBe(1);
  });

  it("fails when the other platform's binary would ship too", () => {
    expect(run("linux", withServer("gcode-proveout-server", "gcode-proveout-server.exe"))).toBe(1);
  });
});
