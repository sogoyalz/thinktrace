/** Go to an address outside the app. In a file of its own, so that tests can stand in for it. */
export function leaveTo(address: string): void {
  window.location.assign(address);
}
