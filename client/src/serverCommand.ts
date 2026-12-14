// How the client starts the language server (design 2, D7). Pure: no vscode, no file system;
// the caller passes the platform and an existence check.
import { dirname } from "node:path";

export interface ServerCommand { command: string; args: string[] }

export const SERVER_NAME = "gcode-proveout-server";

/** Where a platform-specific .vsix carries the frozen server (milestone 6). */
export function bundledServerPath(extensionPath: string, platform: string): string {
  // Forward slash on purpose: Windows accepts it, and the result stays testable anywhere.
  return `${extensionPath}/server/${SERVER_NAME}${platform === "win32" ? ".exe" : ""}`;
}

export function serverCommand(
  configuredPath: string,
  extensionPath: string,
  platform: string,
  exists: (path: string) => boolean,
): ServerCommand {
  if (configuredPath) {
    return { command: configuredPath, args: [] };
  }
  const bundled = bundledServerPath(extensionPath, platform);
  if (exists(bundled)) {
    return { command: bundled, args: [] };
  }
  // Development: the extension runs from client/ inside the repository checkout.
  return { command: "uv", args: ["run", "--project", dirname(extensionPath), SERVER_NAME] };
}
