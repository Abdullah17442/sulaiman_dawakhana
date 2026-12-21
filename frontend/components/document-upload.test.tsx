// @vitest-environment jsdom
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { DocumentUpload } from "@/components/document-upload";

describe("DocumentUpload", () => {
  it("rejects unsupported document types", () => {
    const onUpload = vi.fn().mockResolvedValue(undefined);
    render(<DocumentUpload onUpload={onUpload} />);

    const input = screen.getByLabelText("Choose a test report");
    fireEvent.change(input, {
      target: { files: [new File(["text"], "report.txt", { type: "text/plain" })] },
    });

    expect(onUpload).not.toHaveBeenCalled();
    expect(screen.getByRole("alert").textContent).toContain("PDF");
  });
});
