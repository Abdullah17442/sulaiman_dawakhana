/**
 * The service layer the UI imports. It calls the FastAPI backend unless
 * NEXT_PUBLIC_USE_MOCK_API=true selects the Phase 0 fixtures (demo mode).
 * Components do not change either way.
 */
import { apiClient, type ApiClient } from "@/services/api-client";
import { createMockApiClient } from "@/services/mock-api-client";

export { ApiClientError, type ApiClient } from "@/services/api-client";

export const isMockApi = process.env.NEXT_PUBLIC_USE_MOCK_API === "true";

export const api: ApiClient = isMockApi ? createMockApiClient() : apiClient;
