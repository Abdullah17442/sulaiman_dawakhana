import { describe, expect, it } from "vitest";
import { deploymentEnvProblem } from "./deployment-env";

describe("deploymentEnvProblem", () => {
  it("rejects a deploy that uses the real API without an API URL", () => {
    expect(deploymentEnvProblem({ NEXT_PUBLIC_USE_MOCK_API: "false" }))
      .toBe("Set NEXT_PUBLIC_API_BASE_URL to the FastAPI origin, or set NEXT_PUBLIC_USE_MOCK_API=true for a demo deploy.");
  });

  it("accepts a demo deploy that runs on mock data", () => {
    expect(deploymentEnvProblem({ NEXT_PUBLIC_USE_MOCK_API: "true" })).toBeNull();
  });

  it("accepts a real-API deploy with an HTTPS API URL", () => {
    expect(deploymentEnvProblem({ NEXT_PUBLIC_API_BASE_URL: "https://api.example.org" })).toBeNull();
  });

  it("rejects an HTTP API URL, which browsers block from an HTTPS page", () => {
    expect(deploymentEnvProblem({ NEXT_PUBLIC_API_BASE_URL: "http://127.0.0.1:8000" }))
      .toBe("NEXT_PUBLIC_API_BASE_URL must start with https:// on a hosted deploy.");
  });

  it("rejects invalid API timeout configuration", () => {
    expect(deploymentEnvProblem({
      NEXT_PUBLIC_API_BASE_URL: "https://api.example.org",
      NEXT_PUBLIC_API_TIMEOUT_MS: "0",
    })).toBe("NEXT_PUBLIC_API_TIMEOUT_MS must be a positive integer.");
  });
});
