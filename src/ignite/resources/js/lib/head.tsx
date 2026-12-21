import {
  Children,
  createContext,
  isValidElement,
  useContext,
  useEffect,
  useMemo,
  type ReactElement,
  type ReactNode,
} from "react";

/**
 * Manager notified when a page's Head elements render. Tests use it to
 * capture the page title without touching document state.
 */
export interface HeadManager {
  mountedInstances?: Set<unknown>;
  updateHead: (elements: ReactElement[]) => void;
}

/**
 * Shares the active head manager with Head components.
 */
export const HeadManagerContext = createContext<HeadManager | null>(null);

function isTitle(
  element: ReactElement,
): element is ReactElement<{ children?: unknown }> {
  return element.type === "title";
}

interface HeadProps {
  children?: ReactNode;
}

/**
 * Declares document head content for a page. Titles are applied to
 * ``document.title`` in the browser and reported to the active manager.
 */
export function Head({ children }: HeadProps) {
  const manager = useContext(HeadManagerContext);
  const elements = useMemo(
    () =>
      Children.toArray(children).filter((child): child is ReactElement =>
        isValidElement(child),
      ),
    [children],
  );

  useEffect(() => {
    const title = elements.find(isTitle);
    if (typeof title?.props.children === "string") {
      document.title = title.props.children;
    }
    manager?.updateHead(elements);
  }, [elements, manager]);

  return null;
}

export default Head;
