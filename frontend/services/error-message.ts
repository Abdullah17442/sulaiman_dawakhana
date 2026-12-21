import { ApiClientError } from "@/services/api-client";

/** Turns a failed call into a message that is safe and useful to show the user. */
export function describeError(cause: unknown, fallback: string): string {
  if (cause instanceof ApiClientError) {
    if (cause.code === "UPSTREAM_TIMEOUT") return cause.message;
    if (cause.code === "AI_CONFIGURATION_ERROR") {
      return "The AI agent is not configured. Set GROQ_API_KEY in backend/.env.";
    }
    if (cause.code === "MONGODB_NOT_CONFIGURED") {
      return "Chat storage is unavailable. Set MONGODB_URI in backend/.env.";
    }
    if (cause.code === "AI_PROVIDER_ERROR") {
      return "The AI provider could not complete the request. Please try again.";
    }
    if (cause.status === 0) {
      return cause.message;
    }
    if (cause.status === 429) return "Too many requests. Please wait a moment and try again.";
    if (cause.status >= 500) return "The agent is temporarily unavailable. Please try again in a moment.";
    return cause.message;
  }
  return fallback;
}
