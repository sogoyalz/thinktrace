/**
 * Runs axe-core on rendered output. Colour contrast is checked by hand and in the browser
 * (jsdom does not compute colours), and "region" only makes sense for whole pages.
 */
import axe from 'axe-core';

export async function axeViolations(
  container: Element,
  options: { readonly page?: boolean } = {},
): Promise<string[]> {
  const results = await axe.run(container, {
    rules: {
      'color-contrast': { enabled: false },
      region: { enabled: options.page === true },
    },
  });
  return results.violations.map(
    (violation) =>
      `${violation.id}: ${violation.help} (${violation.nodes.map((node) => node.target.join(' ')).join(', ')})`,
  );
}
