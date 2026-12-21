import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

/**
 * Theme values exposed to components. A missing theme means the caller
 * should fall back to the system setting.
 */
export interface ThemeContextValue {
  theme: string | undefined;
  setTheme: (theme: string) => void;
}

/**
 * Props accepted by the local theme provider. Common theme provider options
 * are accepted so existing component call sites keep working.
 */
export interface ThemeProviderProps {
  children: ReactNode;
  attribute?: string;
  defaultTheme?: string;
  enableSystem?: boolean;
  forcedTheme?: string;
}

const ThemeContext = createContext<ThemeContextValue>({
  theme: undefined,
  setTheme: () => undefined,
});

/**
 * Provides the active theme name to components such as the toast container.
 * With no provider, consumers receive an undefined theme and fall back to
 * the system value.
 */
export function ThemeProvider({
  children,
  defaultTheme = "system",
  enableSystem = true,
  forcedTheme,
  attribute = "class",
}: ThemeProviderProps) {
  const initial =
    defaultTheme === "system" && enableSystem ? "system" : defaultTheme;
  const [theme, setThemeState] = useState(initial);

  const setTheme = useCallback((next: string) => {
    setThemeState(next);
  }, []);

  const effective = forcedTheme ?? theme;

  useEffect(() => {
    if (!attribute || attribute === "class") {
      document.documentElement.classList.toggle("dark", effective === "dark");
    } else {
      document.documentElement.setAttribute(attribute, effective);
    }
  }, [attribute, effective]);

  const value = useMemo<ThemeContextValue>(
    () => ({ theme: effective, setTheme }),
    [effective, setTheme],
  );

  return (
    <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>
  );
}

/**
 * Return the current theme name and setter from the nearest provider.
 */
export function useTheme(): ThemeContextValue {
  return useContext(ThemeContext);
}
