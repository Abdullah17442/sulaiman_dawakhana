type Env = Record<string, string | undefined>;

/**
 * Checks the public settings a hosted (e.g. Vercel) build is about to bake into the
 * browser bundle. Returns what is wrong, or null when the deploy can go ahead.
 */
export function deploymentEnvProblem(env: Env): string | null {
  if (env.NEXT_PUBLIC_USE_MOCK_API === "true") return null;
  const timeout = env.NEXT_PUBLIC_API_TIMEOUT_MS;
  if (timeout !== undefined && (!/^[1-9]\d*$/.test(timeout) || !Number.isSafeInteger(Number(timeout)))) {
    return "NEXT_PUBLIC_API_TIMEOUT_MS must be a positive integer.";
  }
  const apiUrl = env.NEXT_PUBLIC_API_BASE_URL;
  if (apiUrl) {
    return apiUrl.startsWith("https://")
      ? null
      : "NEXT_PUBLIC_API_BASE_URL must start with https:// on a hosted deploy.";
  }
  return "Set NEXT_PUBLIC_API_BASE_URL to the FastAPI origin, or set NEXT_PUBLIC_USE_MOCK_API=true for a demo deploy.";
}
