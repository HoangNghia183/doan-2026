/// <reference types="vite/client" />

import 'axios';

declare module 'axios' {
  interface AxiosRequestConfig {
    /** If true, 401 does not clear session or navigate to login */
    skipAuthRedirect?: boolean
  }
}

interface ImportMetaEnv {
  readonly VITE_FEATURE_STAFF_MODULE: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
