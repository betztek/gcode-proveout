// VS Code glue: starts the server, registers commands and the info view (design 2).
// Kept thin on purpose; the logic is in the server and in the pure client modules.
import { existsSync } from "node:fs";
import * as vscode from "vscode";
import { LanguageClient, type LanguageClientOptions, type ServerOptions } from "vscode-languageclient/node";
import { infoTree, type InfoNode, type ProgramInfo } from "./infoTree.js";
import { serverCommand } from "./serverCommand.js";
import { describeResult, type TransformResult } from "./transformResult.js";

const LANGUAGE = "haas-ngc";
let client: LanguageClient | undefined;

class InfoProvider implements vscode.TreeDataProvider<InfoNode> {
  private readonly changed = new vscode.EventEmitter<undefined>();
  readonly onDidChangeTreeData = this.changed.event;
  private roots: InfoNode[] = [];

  async refresh(): Promise<void> {
    const editor = vscode.window.activeTextEditor;
    if (!client || editor?.document.languageId !== LANGUAGE) {
      this.roots = [{ label: "Open a Haas NGC (.nc) file" }];
    } else {
      const info = await client.sendRequest<ProgramInfo>("gcodeProveout/programInfo", {
        uri: editor.document.uri.toString(),
      });
      this.roots = infoTree(info);
    }
    this.changed.fire(undefined);
  }

  getTreeItem(node: InfoNode): vscode.TreeItem {
    const item = new vscode.TreeItem(
      node.label,
      node.children?.length ? vscode.TreeItemCollapsibleState.Expanded : vscode.TreeItemCollapsibleState.None,
    );
    if (node.description !== undefined) item.description = node.description;
    if (node.tooltip !== undefined) item.tooltip = node.tooltip;
    if (node.line !== undefined) {
      item.command = { command: "gcodeProveout.revealLine", title: "Go to line", arguments: [node.line] };
    }
    return item;
  }

  getChildren(node?: InfoNode): InfoNode[] {
    return node ? (node.children ?? []) : this.roots;
  }
}

async function runTransform(title: string, command: string, options: Record<string, unknown>): Promise<void> {
  const editor = vscode.window.activeTextEditor;
  if (!client || editor?.document.languageId !== LANGUAGE) return;
  const document = editor.document;
  const result = await client.sendRequest<TransformResult>("workspace/executeCommand", {
    command,
    arguments: [document.uri.toString(), options],
  });
  const outcome = describeResult(title, result, document.getText());
  if (outcome.kind === "error") {
    void vscode.window.showErrorMessage(outcome.message);
    return;
  }
  if (outcome.kind === "info") {
    void vscode.window.showInformationMessage(outcome.message);
    return;
  }
  const apply = await vscode.window.showWarningMessage(outcome.message, { modal: true }, "Apply");
  if (apply !== "Apply") return;
  const whole = new vscode.Range(document.positionAt(0), document.positionAt(document.getText().length));
  const edit = new vscode.WorkspaceEdit();
  edit.replace(document.uri, whole, outcome.text);
  await vscode.workspace.applyEdit(edit);
}

export async function activate(context: vscode.ExtensionContext): Promise<void> {
  const config = vscode.workspace.getConfiguration("gcodeProveout");
  const server = serverCommand(
    config.get<string>("server.path", ""),
    context.extensionPath,
    process.platform,
    existsSync,
  );
  if ("error" in server) {
    void vscode.window.showErrorMessage(server.error);
    return;
  }
  const serverOptions: ServerOptions = { command: server.command, args: server.args };
  const clientOptions: LanguageClientOptions = { documentSelector: [{ language: LANGUAGE }] };
  client = new LanguageClient("gcodeProveout", "G-code Proveout", serverOptions, clientOptions);
  await client.start();

  const info = new InfoProvider();
  const numbering = (): { start: number; step: number } => ({
    start: config.get<number>("renumber.start", 10),
    step: config.get<number>("renumber.step", 10),
  });
  context.subscriptions.push(
    vscode.window.registerTreeDataProvider("gcodeProveout.info", info),
    vscode.window.onDidChangeActiveTextEditor(() => void info.refresh()),
    vscode.workspace.onDidSaveTextDocument(() => void info.refresh()),
    vscode.commands.registerCommand("gcodeProveout.refreshInfo", () => info.refresh()),
    vscode.commands.registerCommand("gcodeProveout.revealLine", (line: number) => {
      const editor = vscode.window.activeTextEditor;
      if (!editor) return;
      const position = new vscode.Position(line - 1, 0);
      editor.selection = new vscode.Selection(position, position);
      editor.revealRange(new vscode.Range(position, position), vscode.TextEditorRevealType.InCenter);
    }),
    vscode.commands.registerCommand("gcodeProveout.renumberExisting", () =>
      runTransform("Renumber N labels", "gcodeProveout.renumber", { mode: "existing", ...numbering() }),
    ),
    vscode.commands.registerCommand("gcodeProveout.numberAll", () =>
      runTransform("Number every block", "gcodeProveout.renumber", { mode: "all", ...numbering() }),
    ),
    vscode.commands.registerCommand("gcodeProveout.removeUnusedLabels", () =>
      runTransform("Remove unused N labels", "gcodeProveout.renumber", { mode: "remove" }),
    ),
    vscode.commands.registerCommand("gcodeProveout.removeWhitespace", () =>
      runTransform("Remove whitespace", "gcodeProveout.removeWhitespace", { blankLines: false }),
    ),
    vscode.commands.registerCommand("gcodeProveout.removeWhitespaceAndBlankLines", () =>
      runTransform("Remove whitespace and blank lines", "gcodeProveout.removeWhitespace", { blankLines: true }),
    ),
  );
  await info.refresh();
}

export async function deactivate(): Promise<void> {
  await client?.stop();
}
