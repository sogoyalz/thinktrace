/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Base URL of the local API. Not a secret; never put keys in VITE_ variables. */
  readonly VITE_API_BASE_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
