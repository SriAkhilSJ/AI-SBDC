/**
 * @sbdc/contracts — the single integration contract consumed in place by
 * `u1-shell` (client) and `u2-research-api` (server). Contract changes are
 * breaking by default: both consumers are updated together (atomic changes).
 */
export * from "./schemas/index";

/** Contract document version (contract-summary OpenAPI/AsyncAPI `1.0.0`). */
export const CONTRACT_VERSION = "1.0.0";
