import { DEFAULT_API_BASE_URL, SAME_ORIGIN } from './apiAddress.ts';

/** Where the API runs. Not a secret: never put keys in VITE_ variables. */
const configured = import.meta.env.VITE_API_BASE_URL ?? DEFAULT_API_BASE_URL;
export const API_BASE_URL: string =
  configured === SAME_ORIGIN ? window.location.origin : configured;
