import { DEFAULT_API_BASE_URL } from './apiAddress.ts';

/** Where the API runs. Not a secret: never put keys in VITE_ variables. */
export const API_BASE_URL: string = import.meta.env.VITE_API_BASE_URL ?? DEFAULT_API_BASE_URL;
