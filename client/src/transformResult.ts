// What the client does with a transform command's result. Pure: no vscode.

export type TransformResult =
  | { status: "edit"; text: string; warnings: string[] }
  | { status: "refused"; message: string };

export type Outcome =
  | { kind: "confirm"; text: string; message: string }
  | { kind: "info"; message: string }
  | { kind: "error"; message: string };

export function describeResult(title: string, result: TransformResult, current: string): Outcome {
  if (result.status === "refused") {
    return { kind: "error", message: `${title} refused: ${result.message}` };
  }
  if (result.text === current) {
    return { kind: "info", message: `${title}: nothing to change.` };
  }
  const warnings = result.warnings.map((w) => `${w}.`).join(" ");
  return { kind: "confirm", text: result.text, message: warnings ? `${title}: ${warnings}` : `${title}?` };
}
