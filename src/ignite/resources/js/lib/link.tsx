import { forwardRef, type AnchorHTMLAttributes, type MouseEvent } from "react";
import {
  formatUrl,
  useOptionalRouter,
  type RouterUrl,
} from "@/lib/router-context";

type AnchorProps = Omit<AnchorHTMLAttributes<HTMLAnchorElement>, "href">;

/**
 * Link properties accept a string path or a router URL object.
 */
export interface LinkProps extends AnchorProps {
  href: RouterUrl;
}

function isModified(event: MouseEvent<HTMLAnchorElement>): boolean {
  return (
    event.button !== 0 ||
    event.metaKey ||
    event.ctrlKey ||
    event.shiftKey ||
    event.altKey
  );
}

/**
 * Client-side link. Renders a normal anchor and, when a RouterProvider is
 * mounted, intercepts plain left-clicks to navigate without a full reload.
 */
export const Link = forwardRef<HTMLAnchorElement, LinkProps>(function Link(
  { href, onClick, target, ...props },
  ref,
) {
  const router = useOptionalRouter();
  const resolved = formatUrl(href);

  function handleClick(event: MouseEvent<HTMLAnchorElement>) {
    onClick?.(event);
    if (
      event.defaultPrevented ||
      !router ||
      isModified(event) ||
      (target && target !== "_self")
    ) {
      return;
    }
    event.preventDefault();
    void router.push(resolved);
  }

  return (
    <a
      {...props}
      ref={ref}
      href={resolved}
      target={target}
      onClick={handleClick}
    />
  );
});

export default Link;
