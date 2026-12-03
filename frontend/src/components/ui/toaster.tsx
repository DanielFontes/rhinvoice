import { Toaster as Sonner, type ToasterProps } from "sonner";

/**
 * Up to three toasts, anchored to the header when available. Undo toasts use a 10 s
 * duration (WCAG 2.2.1), error toasts stay until dismissed.
 */
export function Toaster({ theme, ...props }: ToasterProps) {
  return (
    <Sonner
      {...(theme === undefined ? {} : { theme })}
      position="top-center"
      className="min-[601px]:left-[var(--shell-toast-center,50%)]!"
      style={{ "--width": "var(--shell-toast-width, 356px)" } as React.CSSProperties}
      offset={{ top: "var(--shell-toast-top, 1rem)" }}
      mobileOffset={{ top: "var(--shell-toast-top, 1rem)" }}
      visibleToasts={3}
      // Show toasts side by side instead of a scaled stack: every toast and its
      // buttons stay fully visible and at least 24 px large (WCAG 2.5.8).
      expand
      closeButton
      toastOptions={{
        classNames: {
          toast:
            "bg-popover! text-popover-foreground! border-border! shadow-md! rounded-lg! px-4! py-2! min-h-10! font-sans!",
          description: "text-muted-foreground!",
          actionButton: "bg-primary! text-primary-foreground! min-h-8! px-3!",
          // At least 24 × 24 px (WCAG 2.5.8); Sonner's default is 20 px.
          closeButton: "size-6! bg-popover! text-popover-foreground! border-border!",
        },
      }}
      {...props}
    />
  );
}
