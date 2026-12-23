/**
 * Where one run of the browser tests lives. Runs at the same time need different slots, set
 * with E2E_SLOT: each has its own ports, database and folders. Slot 0 is the usual one.
 */
const slot = Number(process.env.E2E_SLOT ?? '0');
if (!Number.isInteger(slot) || slot < 0 || slot > 9) throw new Error('E2E_SLOT must be 0 to 9');

export const SUFFIX = slot === 0 ? '' : `-${String(slot)}`;
export const API_PORT = 8766 + slot * 10;
export const WEB_PORT = 5174 + slot * 10;
/** The stand-in for Google (apps/api/tests/google_server.py). */
export const GOOGLE_PORT = 8767 + slot * 10;

/** The test servers, or the rehearsal of a deployment (playwright.rehearsal.config.ts). */
export const API = process.env.E2E_API ?? `http://127.0.0.1:${String(API_PORT)}`;
export const WEB = process.env.E2E_WEB ?? `http://127.0.0.1:${String(WEB_PORT)}`;
