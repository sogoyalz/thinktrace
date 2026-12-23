/** What each route tells the layout: the page's title and the frame around it. */
export interface RouteHandle {
  readonly title: string;
  /**
   * Without one, a page sits in a panel beside the menu. "wide" uses the whole window (the practice
   * room's panes); "front" is for the front page and the account forms, under a floating menu.
   */
  readonly layout?: 'wide' | 'front';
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
