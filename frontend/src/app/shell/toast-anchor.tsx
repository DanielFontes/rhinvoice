import { useLayoutEffect, useRef } from "react";

/** Place the global toast stack in the header gap, even when the sidebar changes width. */
export function ToastAnchor() {
  const anchor = useRef<HTMLSpanElement>(null);
  useLayoutEffect(() => {
    const slot = anchor.current;
    const header = slot?.parentElement;
    if (!slot || !header) return;
    const root = document.documentElement;
    const position = () => {
      const gap = slot.getBoundingClientRect();
      const bar = header.getBoundingClientRect();
      // Leave room around the toast for its close button.
      const inline = gap.width >= 256;
      root.style.setProperty("--shell-toast-top", `${inline ? bar.top + 8 : bar.bottom + 12}px`);
      root.style.setProperty(
        "--shell-toast-center",
        `${inline ? gap.left + gap.width / 2 : bar.left + bar.width / 2}px`,
      );
      root.style.setProperty(
        "--shell-toast-width",
        `${inline ? Math.min(356, gap.width - 24) : 356}px`,
      );
    };
    position();
    const observer = new ResizeObserver(position);
    observer.observe(slot);
    observer.observe(header);
    // The optional demo banner can push the sticky header down after loading.
    if (header.previousElementSibling) observer.observe(header.previousElementSibling);
    window.addEventListener("scroll", position, { passive: true });
    return () => {
      observer.disconnect();
      window.removeEventListener("scroll", position);
      root.style.removeProperty("--shell-toast-top");
      root.style.removeProperty("--shell-toast-center");
      root.style.removeProperty("--shell-toast-width");
    };
  }, []);
  return (
    <span ref={anchor} aria-hidden="true" className="hidden min-w-0 flex-1 self-stretch md:block" />
  );
}
