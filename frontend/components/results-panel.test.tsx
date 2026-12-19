// @vitest-environment jsdom
import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ResultsPanel } from "@/components/results-panel";
import { phase0Fixtures } from "@/fixtures/phase0";

describe("ResultsPanel", () => {
  it("says there are no results before any model has run", () => {
    render(<ResultsPanel predictions={[]} />);

    const panel = screen.getByRole("region", { name: "Model results" });
    expect(within(panel).getByText("No model results yet")).toBeTruthy();
  });

  it("shows the plain-language assessment instead of the raw model label", () => {
    render(<ResultsPanel predictions={[{
      ...phase0Fixtures.imagePrediction,
      prediction: "Covid",
      confidence: 0.6449,
      assessment: { level: "questions", title: "We're not sure yet", message: "Please answer a few questions." },
    }]} />);

    const card = screen.getByRole("article");
    expect(within(card).getByText("We're not sure yet")).toBeTruthy();
    expect(within(card).getByText("Model score: 64%")).toBeTruthy();
    expect(card.textContent).not.toContain("Covid");
  });

  it("explains that the model score is not a real probability", () => {
    render(<ResultsPanel predictions={[{
      ...phase0Fixtures.imagePrediction,
      confidence: 0.94,
      assessment: { level: "covid", title: "Title", message: "Message" },
    }]} />);

    const card = screen.getByRole("article");
    expect(card.textContent).not.toContain("How sure");
    expect(card.textContent).toContain("not the chance that you have COVID-19");
  });

  it("lists results with the newest first", () => {
    const { imagePrediction, textPrediction } = phase0Fixtures; // image 08:30, text 08:35
    render(<ResultsPanel predictions={[imagePrediction, textPrediction]} />);

    const titles = screen.getAllByRole("article").map((card) => within(card).getByRole("heading").textContent);
    expect(titles).toEqual(["Text model result", "Image model result"]);
  });
});
