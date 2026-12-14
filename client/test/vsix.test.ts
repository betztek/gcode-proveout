// What goes into the .vsix (milestone 6). Asks vsce itself, so the ignore file is tested as
// vsce reads it. The server binary is not built here; the files it needs are.
import { execFileSync } from "node:child_process";
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

const vsce = fileURLToPath(new URL("../node_modules/@vscode/vsce/vsce", import.meta.url));

function vsceLs(cwd: string): string[] {
  return execFileSync(process.execPath, [vsce, "ls", "--no-dependencies"], { cwd, encoding: "utf8" })
    .split(/\r?\n/)
    .map((line) => line.trim().replaceAll("\\", "/"))
    .filter((line) => line.length > 0);
}

const listed = vsceLs(fileURLToPath(new URL("..", import.meta.url)));

describe(".vsix contents", () => {
  it.each(["package.json", "out/extension.cjs", "language-configuration.json", "syntaxes/haas-ngc.tmLanguage.json", "LICENSE", "README.md"])(
    "ships %s",
    (file) => {
      expect(listed).toContain(file);
    },
  );

  it("ships the server binary when one is built (the ignore file does not drop server/)", () => {
    const dir = mkdtempSync(join(tmpdir(), "gp-vsix-"));
    for (const file of ["package.json", ".vscodeignore"]) {
      copyFileSync(new URL(`../${file}`, import.meta.url), join(dir, file));
    }
    mkdirSync(join(dir, "server"));
    writeFileSync(join(dir, "server", "gcode-proveout-server"), "x");
    expect(vsceLs(dir)).toContain("server/gcode-proveout-server");
  });

  it("ships no sources, tests, build config or node_modules", () => {
    const leaked = listed.filter((f) => /^(src|test|node_modules)\/|\.ts$|^tsconfig|^eslint|^vitest|\.map$/.test(f));
    expect(leaked).toEqual([]);
  });
});

describe("README and LICENSE in the .vsix", () => {
  it.each(["README.md", "LICENSE"])("client/%s is the repository's copy", (file) => {
    const read = (path: string): string => readFileSync(new URL(path, import.meta.url), "utf8");
    expect(read(`../${file}`)).toEqual(read(`../../${file}`));
  });
});
