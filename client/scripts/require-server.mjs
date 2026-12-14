// Refuse to package a .vsix without the server binary for its platform, or with the other
// platform's binary beside it (milestone 6, D16). Usage: node scripts/require-server.mjs
// <linux|win32> [extension folder]
import { existsSync } from "node:fs";
import { join } from "node:path";

const [platform, dir = "."] = process.argv.slice(2);
const names = { linux: "gcode-proveout-server", win32: "gcode-proveout-server.exe" };
const wanted = names[platform];
if (!wanted) {
  console.error(`require-server: unknown platform ${platform}`);
  process.exit(2);
}
const other = Object.values(names).find((n) => n !== wanted);
const server = join(dir, "server");
if (!existsSync(join(server, wanted))) {
  console.error(`require-server: ${join(server, wanted)} is missing; build it first:`);
  console.error("  uv run python packaging/build_server.py --dist client/server");
  process.exit(1);
}
if (existsSync(join(server, other))) {
  console.error(`require-server: ${join(server, other)} belongs to another platform; remove it`);
  process.exit(1);
}
