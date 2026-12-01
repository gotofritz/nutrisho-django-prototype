/**
 * Scroll the page so `element` sits `top` pixels from the top of the view
 * again. Folding the open group moves whatever is below it up the page; this
 * puts what the user clicked back under their finger.
 */
export function holdAt(element: Element | null | undefined, top: number): void {
  if (!element) return;
  const moved = element.getBoundingClientRect().top - top;
  if (moved === 0) return;
  element.ownerDocument.defaultView?.scrollBy(0, moved);
}
