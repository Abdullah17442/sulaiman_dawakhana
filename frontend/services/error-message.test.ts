import { describe, expect, it } from "vitest";
import { ApiClientError } from "@/services/api-client";
import { describeError } from "@/services/error-message";

const FALLBACK = "Your message could not be sent.";

describe("describeError", () => {
  it("uses the fallback for errors that did not come from the service", () => {
    expect(describeError(new TypeError("x is undefined"), FALLBACK)).toBe(FALLBACK);
  });

  it("shows the service's own message for a request it rejected", () => {
    const error = new ApiClientError("This file type is not supported. Choose an image.", 415, "UNSUPPORTED_MEDIA_TYPE");
    expect(describeError(error, FALLBACK)).toBe("This file type is not supported. Choose an image.");
  });

  it("hides server-side failure details behind a try-again message", () => {
    const error = new ApiClientError("Traceback: model.pt failed to load", 503, "AI_SERVICE_UNAVAILABLE");
    expect(describeError(error, FALLBACK))
      .toBe("The agent is temporarily unavailable. Please try again in a moment.");
  });

  it("shows a clear message when the request times out", () => {
    const error = new ApiClientError("The service timed out.", 0, "UPSTREAM_TIMEOUT");
    expect(describeError(error, FALLBACK)).toBe("The service timed out.");
  });

  it("maps rate limiting to a retry message", () => {
    const error = new ApiClientError("Rate limited.", 429, "RATE_LIMITED");
    expect(describeError(error, FALLBACK)).toBe("Too many requests. Please wait a moment and try again.");
  });

  it("shows which backend credential is missing for Groq", () => {
    const error = new ApiClientError("GROQ_API_KEY is not configured.", 503, "AI_CONFIGURATION_ERROR");
    expect(describeError(error, FALLBACK))
      .toBe("The AI agent is not configured. Set GROQ_API_KEY in backend/.env.");
  });

  it("shows which backend credential is missing for MongoDB", () => {
    const error = new ApiClientError("MongoDB is not configured.", 503, "MONGODB_NOT_CONFIGURED");
    expect(describeError(error, FALLBACK))
      .toBe("Chat storage is unavailable. Set MONGODB_URI in backend/.env.");
  });

  it("shows a clear AI provider error", () => {
    const error = new ApiClientError("The AI provider could not complete the request.", 502, "AI_PROVIDER_ERROR");
    expect(describeError(error, FALLBACK))
      .toBe("The AI provider could not complete the request. Please try again.");
  });
});
