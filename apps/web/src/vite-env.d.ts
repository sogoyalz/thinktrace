/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Base URL of the local API. Not a secret; never put keys in VITE_ variables. */
  readonly VITE_API_BASE_URL?: string;
  /** For the privacy notice of a deployed site (lib/siteFacts.ts). */
  readonly VITE_HOSTING?: string;
  readonly VITE_EMAIL_SERVICE?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
