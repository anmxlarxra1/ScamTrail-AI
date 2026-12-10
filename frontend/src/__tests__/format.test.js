import { describe, expect, it } from "vitest";
import { levelForScore, parseUtc, pct, resultToText, categoryLabel } from "../utils/format";

describe("risk classification boundaries", () => {
  it.each([[0, "LOW"], [29, "LOW"], [30, "MEDIUM"], [59, "MEDIUM"], [60, "HIGH"], [100, "HIGH"]])("score %i -> %s", (s, l) => {
    expect(levelForScore(s)).toBe(l);
  });
  it("returns null for invalid input", () => expect(levelForScore("abc")).toBeNull());
});

describe("formatting helpers", () => {
  it("parses naive timestamps as UTC", () => {
    expect(parseUtc("2026-01-01T00:00:00").toISOString()).toBe("2026-01-01T00:00:00.000Z");
  });
  it("formats percentages", () => {
    expect(pct(0.1234, 1)).toBe("12.3%");
    expect(pct(null)).toBe("-");
  });
  it("labels categories", () => expect(categoryLabel("payment")).toBe("Payment demands"));
  it("builds a copyable text report", () => {
    const t = resultToText({ id: 5, job_title: "Intern", risk_score: 80, risk_level: "HIGH", ml_probability: 0.7, prediction: "FRAUDULENT",
      detected_indicators: [{ severity: "CRITICAL", rule_name: "Fee", matched_text: "Pay 999" }], recommendations: ["Do not pay"], disclaimer: "x" });
    expect(t).toContain("Risk score: 80/100 (HIGH)");
    expect(t).toContain("Pay 999");
  });
});
