import { StrictMode, type ComponentType } from "react";
import { createRoot } from "react-dom/client";
import App from "@/pages/_app";
import NotFoundPage from "@/pages/404";
import AccountPage from "@/pages/account";
import AdminPermissionsPage from "@/pages/admin/permissions";
import AdminRolePage from "@/pages/admin/roles/[roleId]";
import AdminRolesPage from "@/pages/admin/roles";
import AdminUsersPage from "@/pages/admin/users";
import AdminKnowledgePage from "@/pages/admin/knowledge";
import ChannelPage from "@/pages/channels/[slug]";
import DashboardPage from "@/pages/dashboard";
import ForgotPasswordPage from "@/pages/forgot-password";
import HomePage from "@/pages/index";
import LoginPage from "@/pages/login";
import RegisterPage from "@/pages/register";
import ResetPasswordPage from "@/pages/reset-password";
import SetPasswordPage from "@/pages/set-password";
import ThreadPage from "@/pages/threads/[slug]";
import TicketPage from "@/pages/tickets/[ticketId]";
import TicketsPage from "@/pages/tickets";
import UserProfilePage from "@/pages/users/[username]";
import WorkflowsPage from "@/pages/workflows";
import { RouterProvider, useRouter } from "@/lib/router";
import type { RouterQuery } from "@/lib/router-context";
import type { RouteDefinition } from "@/lib/routes";
import { resolveRoute, routeForPattern } from "@/lib/routes-react";

const ROUTES: RouteDefinition[] = [
  { segments: [], pattern: "/", page: HomePage },
  { segments: ["login"], pattern: "/login", page: LoginPage },
  {
    segments: ["forgot-password"],
    pattern: "/forgot-password",
    page: ForgotPasswordPage,
  },
  {
    segments: ["reset-password"],
    pattern: "/reset-password",
    page: ResetPasswordPage,
  },
  { segments: ["register"], pattern: "/register", page: RegisterPage },
  {
    segments: ["set-password"],
    pattern: "/set-password",
    page: SetPasswordPage,
  },
  { segments: ["account"], pattern: "/account", page: AccountPage },
  { segments: ["dashboard"], pattern: "/dashboard", page: DashboardPage },
  { segments: ["workflows"], pattern: "/workflows", page: WorkflowsPage },
  { segments: ["tickets"], pattern: "/tickets", page: TicketsPage },
  {
    segments: ["tickets", ":ticketId"],
    pattern: "/tickets/[ticketId]",
    page: TicketPage,
  },
  {
    segments: ["admin", "users"],
    pattern: "/admin/users",
    page: AdminUsersPage,
  },
  {
    segments: ["admin", "roles"],
    pattern: "/admin/roles",
    page: AdminRolesPage,
  },
  {
    segments: ["admin", "permissions"],
    pattern: "/admin/permissions",
    page: AdminPermissionsPage,
  },
  {
    segments: ["admin", "knowledge"],
    pattern: "/admin/knowledge",
    page: AdminKnowledgePage,
  },
  {
    segments: ["admin", "roles", ":roleId"],
    pattern: "/admin/roles/[roleId]",
    page: AdminRolePage,
  },
  {
    segments: ["channels", ":slug"],
    pattern: "/channels/[slug]",
    page: ChannelPage,
  },
  {
    segments: ["threads", ":slug"],
    pattern: "/threads/[slug]",
    page: ThreadPage,
  },
  {
    segments: ["users", ":username"],
    pattern: "/users/[username]",
    page: UserProfilePage,
  },
];

const NOT_FOUND: RouteDefinition = {
  segments: ["404"],
  pattern: "/404",
  page: NotFoundPage,
};

function resolvePath(pathname: string): {
  pathname: string;
  query: RouterQuery;
} {
  const resolved = resolveRoute(ROUTES, NOT_FOUND, pathname);
  return { pathname: resolved.pattern, query: resolved.query };
}

function AppFrame() {
  const router = useRouter();
  const Page: ComponentType<Record<string, never>> = routeForPattern(
    ROUTES,
    NOT_FOUND,
    router.pathname,
  );
  return <App Component={Page} pageProps={{}} />;
}

function Root() {
  return (
    <RouterProvider resolve={resolvePath}>
      <AppFrame />
    </RouterProvider>
  );
}

const root = document.getElementById("root");
if (root) {
  createRoot(root).render(
    <StrictMode>
      <Root />
    </StrictMode>,
  );
}
