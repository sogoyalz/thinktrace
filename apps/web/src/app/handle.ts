/** What each route tells the layout: the page title, and for pages not built yet, their plan. */
export interface RouteHandle {
  readonly title: string;
  /** "wide": the page uses the whole window width (the practice room's panes). */
  readonly layout?: 'wide';
  readonly placeholder?: {
    readonly summary: string;
    /** The build step (docs/WEBSITE_BUILD_PLAN.md section 10) that makes this page. */
    readonly step: number;
  };
}

export function isRouteHandle(value: unknown): value is RouteHandle {
  return (
    typeof value === 'object' &&
    value !== null &&
    typeof (value as { title?: unknown }).title === 'string'
  );
}

export const SITE_NAME = 'ThinkTrace';

export function documentTitle(title: string | undefined): string {
  return title && title !== SITE_NAME ? `${title} | ${SITE_NAME}` : SITE_NAME;
}
