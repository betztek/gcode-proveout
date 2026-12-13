import { describe, expect, it } from "vitest";
import { describeResult } from "../src/transformResult.js";

describe("describeResult", () => {
  it("an edit asks for confirmation and lists every warning", () => {
    const r = describeResult("Renumber", { status: "edit", text: "X", warnings: ["w1", "w2"] }, "Y");
    expect(r).toEqual({ kind: "confirm", text: "X", message: "Renumber: w1. w2." });
  });

  it("an edit that changes nothing is reported, not applied", () => {
    const r = describeResult("Renumber", { status: "edit", text: "Y", warnings: [] }, "Y");
    expect(r).toEqual({ kind: "info", message: "Renumber: nothing to change." });
  });

  it("a refusal is an error with the server's reason", () => {
    const r = describeResult("Renumber", { status: "refused", message: "line 3: computed GOTO" }, "Y");
    expect(r).toEqual({ kind: "error", message: "Renumber refused: line 3: computed GOTO" });
  });
});
