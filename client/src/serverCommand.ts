// How the client starts the language server (design 2, D7). Pure: no vscode.
import { dirname } from "node:path";

export interface ServerCommand { command: string; args: string[] }

export function serverCommand(configuredPath: string, extensionPath: string): ServerCommand {
  if (configuredPath) {
    return { command: configuredPath, args: [] };
  }
  // Development: the extension runs from client/ inside the repository checkout.
  return { command: "uv", args: ["run", "--project", dirname(extensionPath), "gcode-proveout-server"] };
}
