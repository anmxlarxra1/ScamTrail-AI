import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { validate } from "../pages/Analyzer";
import RiskGauge from "../components/RiskGauge";

const base = { job_title: "", company_name: "", company_website: "", recruiter_email: "", recruiter_phone: "", job_text: "", application_url: "" };

describe("analyzer validation", () => {
  it("requires text for quick scan", () => expect(validate("quick", base).job_text).toBeTruthy());
  it("accepts valid quick scan", () => expect(validate("quick", { ...base, job_text: "x".repeat(40) })).toEqual({}));
  it("requires title for detailed scan and checks email", () => {
    const e = validate("detailed", { ...base, job_text: "y".repeat(30), recruiter_email: "bad" });
    expect(e.job_title).toBeTruthy();
    expect(e.recruiter_email).toBeTruthy();
  });
});

describe("RiskGauge", () => {
  it("shows the risk level label", () => {
    render(<RiskGauge score={75} />);
    expect(screen.getByText("HIGH RISK")).toBeInTheDocument();
  });
});
