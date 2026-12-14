import { describe, expect, it } from "vitest";
import { serverCommand } from "../src/serverCommand.js";

describe("serverCommand", () => {
  it("uses the configured path", () => {
    expect(serverCommand("/opt/gp/server", "/ext")).toEqual({ command: "/opt/gp/server", args: [] });
  });

  it("falls back to uv in the extension's development checkout", () => {
    expect(serverCommand("", "/repo/client")).toEqual({
      command: "uv",
      args: ["run", "--project", "/repo", "gcode-proveout-server"],
    });
  });
});
