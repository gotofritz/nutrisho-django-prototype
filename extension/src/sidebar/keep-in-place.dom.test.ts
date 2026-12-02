import { afterEach, describe, expect, it, vi } from "vitest";

import { holdAt } from "./keep-in-place.dom";

/** jsdom lays nothing out, so where the element sits is given. */
function at(top: number): HTMLElement {
  const element = document.createElement("section");
  element.getBoundingClientRect = () => new DOMRect(0, top, 100, 40);
  document.body.append(element);
  return element;
}

// Folding a group above what the user clicked moves it up the page; scrolling
// by as much puts it back under their finger.
describe("holdAt", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("scrolls up by as much as the element moved up", () => {
    const scrollBy = vi.spyOn(window, "scrollBy").mockImplementation(() => {});

    holdAt(at(380), 500);

    expect(scrollBy).toHaveBeenCalledWith(0, -120);
  });

  it("scrolls down by as much as the element moved down", () => {
    const scrollBy = vi.spyOn(window, "scrollBy").mockImplementation(() => {});

    holdAt(at(560), 500);

    expect(scrollBy).toHaveBeenCalledWith(0, 60);
  });

  it("leaves the page alone when nothing moved", () => {
    const scrollBy = vi.spyOn(window, "scrollBy").mockImplementation(() => {});

    holdAt(at(500), 500);

    expect(scrollBy).not.toHaveBeenCalled();
  });

  it("leaves the page alone when there is no element", () => {
    const scrollBy = vi.spyOn(window, "scrollBy").mockImplementation(() => {});

    holdAt(undefined, 500);

    expect(scrollBy).not.toHaveBeenCalled();
  });
});
