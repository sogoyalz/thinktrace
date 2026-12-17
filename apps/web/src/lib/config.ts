/** Where the API runs. Not a secret: never put keys in VITE_ variables. */
export const DEFAULT_API_BASE_URL = 'http://127.0.0.1:8765';

export const API_BASE_URL: string = import.meta.env.VITE_API_BASE_URL ?? DEFAULT_API_BASE_URL;
