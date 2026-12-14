// What goes into the .vsix (milestone 6). Asks vsce itself, so the ignore file is tested as
// vsce reads it. The server binary is not built here; the files it needs are.
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

const listed = execFileSync("npx", ["vsce", "ls", "--no-dependencies"], {
  cwd: new URL("..", import.meta.url),
  encoding: "utf8",
})
  .split(/\r?\n/)
  .map((line) => line.trim().replaceAll("\\", "/"))
  .filter((line) => line.length > 0);

describe(".vsix contents", () => {
  it.each(["package.json", "out/extension.cjs", "language-configuration.json", "syntaxes/haas-ngc.tmLanguage.json", "LICENSE", "README.md"])(
    "ships %s",
    (file) => {
      expect(listed).toContain(file);
    },
  );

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
