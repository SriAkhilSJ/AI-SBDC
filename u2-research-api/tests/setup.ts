/**
 * Test setup: a fake key so key-custody paths can be exercised without any
 * real credential ever existing in tests (unit-test-instructions.md). The
 * scrub suites assert this value never appears in envelopes, events, or logs.
 */
process.env.VELONA_API_KEY = "sk-test-fake-key-for-unit-tests";
process.env.MODEL_BASE_URL = "https://provider.test/v1";
process.env.MODEL_NAME = "test-model";
