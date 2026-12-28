import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import {
  ApiError,
  authApi,
  usersApi,
  type AuthResponse,
  type LoginInput,
  type RegisterInput,
  type UpdateUserInput,
  type User,
} from "@/lib/api";
import { readStoredToken, writeStoredToken } from "@/lib/token-storage";

export type AuthStatus = "loading" | "authenticated" | "unauthenticated";

interface AuthContextValue {
  status: AuthStatus;
  user: User | null;
  token: string | null;
  login: (input: LoginInput) => Promise<User>;
  register: (input: RegisterInput) => Promise<User>;
  logout: () => Promise<void>;
  updateProfile: (input: UpdateUserInput) => Promise<User>;
  deleteAccount: () => Promise<void>;
  roles: string[];
  isAdmin: boolean;
  can: (permission: string) => boolean;
}

interface Access {
  roles: string[];
  permissions: string[];
}

interface LoadedAccess {
  subject: string;
  access: Access;
}

const NO_ACCESS: Access = { roles: [], permissions: [] };

const AuthContext = createContext<AuthContextValue | null>(null);

/**
 * Holds the signed-in user and token, restores the session from local storage
 * on load, and exposes login, registration, sign-out, and permission checks to
 * the rest of the app.
 */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>("loading");
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [loadedAccess, setLoadedAccess] = useState<LoadedAccess | null>(null);
  const accessSubject = token && user ? `${token}:${user.id}` : null;
  const access =
    accessSubject && loadedAccess?.subject === accessSubject
      ? loadedAccess.access
      : NO_ACCESS;

  useEffect(() => {
    let active = true;
    const isActive = () => active;

    async function loadAccess() {
      await Promise.resolve();
      if (!isActive() || !token || !user) {
        if (isActive()) {
          setLoadedAccess(null);
        }
        return;
      }

      try {
        const [roles, permissions] = await Promise.all([
          usersApi.roles(token, user.username),
          usersApi.permissions(token, user.username),
        ]);
        if (isActive()) {
          setLoadedAccess({
            subject: `${token}:${user.id}`,
            access: {
              roles: roles.data.map((role) => role.slug),
              permissions: permissions.data.map(
                (permission) => permission.name,
              ),
            },
          });
        }
      } catch {
        if (isActive()) {
          setLoadedAccess({
            subject: `${token}:${user.id}`,
            access: NO_ACCESS,
          });
        }
      }
    }

    void loadAccess();
    return () => {
      active = false;
    };
  }, [token, user]);

  useEffect(() => {
    let active = true;
    const isActive = () => active;

    async function restoreSession() {
      await Promise.resolve();
      if (!isActive()) {
        return;
      }

      const storedToken = readStoredToken();
      if (!storedToken) {
        setStatus("unauthenticated");
        return;
      }

      try {
        const currentUser = await authApi.me(storedToken);
        if (!isActive()) {
          return;
        }
        setToken(storedToken);
        setUser(currentUser);
        setStatus("authenticated");
      } catch {
        if (!isActive()) {
          return;
        }
        writeStoredToken(null);
        setToken(null);
        setUser(null);
        setStatus("unauthenticated");
      }
    }

    void restoreSession();
    return () => {
      active = false;
    };
  }, []);

  function applySession(response: AuthResponse): User {
    writeStoredToken(response.token);
    setToken(response.token);
    setUser(response.user);
    setStatus("authenticated");
    return response.user;
  }

  function clearSession(): void {
    writeStoredToken(null);
    setToken(null);
    setUser(null);
    setStatus("unauthenticated");
  }

  async function login(input: LoginInput): Promise<User> {
    const response = await authApi.login(input);
    return applySession(response);
  }

  async function register(input: RegisterInput): Promise<User> {
    const response = await authApi.register(input);
    return applySession(response);
  }

  async function logout(): Promise<void> {
    try {
      if (token) {
        await authApi.logout(token);
      }
    } catch {
      // The token may already be invalid; local sign-out still succeeds.
    } finally {
      clearSession();
    }
  }

  async function updateProfile(input: UpdateUserInput): Promise<User> {
    if (!token || !user) {
      throw new ApiError(401, "unauthenticated", "You must be signed in.");
    }

    const updated = await usersApi.update(token, user.username, input);

    if (input.password) {
      try {
        const response = await authApi.login({
          email: updated.email,
          password: input.password,
        });
        return applySession(response);
      } catch (error) {
        clearSession();
        throw error;
      }
    }

    setUser(updated);
    return updated;
  }

  async function deleteAccount(): Promise<void> {
    if (!token || !user) {
      throw new ApiError(401, "unauthenticated", "You must be signed in.");
    }

    await usersApi.remove(token, user.username);
    clearSession();
  }

  const isAdmin = access.roles.includes("admin");

  return (
    <AuthContext.Provider
      value={{
        status,
        user,
        token,
        login,
        register,
        logout,
        updateProfile,
        deleteAccount,
        roles: access.roles,
        isAdmin,
        can: (permission: string) =>
          isAdmin || access.permissions.includes(permission),
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

/**
 * Returns the auth state from the nearest AuthProvider. Throws if it is used
 * outside one.
 */
export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider.");
  }
  return context;
}
