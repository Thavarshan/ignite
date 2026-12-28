import { describe, expect, it } from "vitest";
import { isTerminal, STATUS_LABEL } from "@/lib/workflow-status";

describe("STATUS_LABEL", () => {
  it("labels every workflow status", () => {
    expect(STATUS_LABEL).toEqual({
      queued: "Queued",
      running: "Running",
      completed: "Completed",
      failed: "Failed",
      cancelled: "Cancelled",
    });
  });
});

describe("isTerminal", () => {
  it("is true once a run has completed or failed", () => {
    expect(isTerminal("completed")).toBe(true);
    expect(isTerminal("failed")).toBe(true);
    expect(isTerminal("cancelled")).toBe(true);
  });

  it("is false while a run is still in progress or unknown", () => {
    expect(isTerminal("queued")).toBe(false);
    expect(isTerminal("running")).toBe(false);
    expect(isTerminal(null)).toBe(false);
  });
});
