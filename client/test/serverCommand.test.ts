import { describe, expect, it } from "vitest";
import { serverCommand } from "../src/serverCommand.js";

const none = (): boolean => false;

describe("serverCommand", () => {
  it("uses the configured path", () => {
    expect(serverCommand("/opt/gp/server", "/ext", "linux", none)).toEqual({ command: "/opt/gp/server", args: [] });
  });

  it("prefers the configured path over a bundled server", () => {
    expect(serverCommand("/opt/gp/server", "/ext", "linux", () => true)).toEqual({
      command: "/opt/gp/server",
      args: [],
    });
  });

  it("uses the server bundled in the extension when it is there (D7)", () => {
    const bundled = "/ext/server/gcode-proveout-server";
    expect(serverCommand("", "/ext", "linux", (p) => p === bundled)).toEqual({ command: bundled, args: [] });
  });

  it("looks for the .exe on Windows", () => {
    const bundled = "/ext/server/gcode-proveout-server.exe";
    expect(serverCommand("", "/ext", "win32", (p) => p === bundled)).toEqual({ command: bundled, args: [] });
  });

  it("falls back to uv in the extension's development checkout", () => {
    expect(serverCommand("", "/repo/client", "linux", (p) => p === "/repo/pyproject.toml")).toEqual({
      command: "uv",
      args: ["run", "--project", "/repo", "gcode-proveout-server"],
    });
  });

  it("says the server is missing when installed without one and not in a checkout", () => {
    expect(serverCommand("", "/home/me/.vscode/extensions/betztek.gcode-proveout", "linux", none)).toEqual({
      error: expect.stringContaining("server not found") as unknown,
    });
  });
});
