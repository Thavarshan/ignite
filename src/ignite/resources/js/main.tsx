import { lazy, StrictMode, Suspense } from "react";
import { createRoot } from "react-dom/client";
import App from "@/pages/_app";
import {
  PageLoadingBar,
  RouteProgressBar,
} from "@/components/common/page-loading-bar";
import { RouterProvider, useRouter } from "@/lib/router";
import type { RouterQuery } from "@/lib/router-context";
import type { RouteDefinition, RoutePage } from "@/lib/routes";
import { resolveRoute, routeForPattern } from "@/lib/routes-react";

const NotFoundPage = lazy(() => import("@/pages/404"));
const AccountPage = lazy(() => import("@/pages/account"));
const AdminPermissionsPage = lazy(() => import("@/pages/admin/permissions"));
const AdminRolePage = lazy(() => import("@/pages/admin/roles/[roleId]"));
const AdminRolesPage = lazy(() => import("@/pages/admin/roles"));
const AdminUsersPage = lazy(() => import("@/pages/admin/users"));
const AdminKnowledgePage = lazy(() => import("@/pages/admin/knowledge"));
const ChannelPage = lazy(() => import("@/pages/channels/[slug]"));
const DashboardPage = lazy(() => import("@/pages/dashboard"));
const ForgotPasswordPage = lazy(() => import("@/pages/forgot-password"));
const HomePage = lazy(() => import("@/pages/index"));
const LoginPage = lazy(() => import("@/pages/login"));
const RegisterPage = lazy(() => import("@/pages/register"));
const ResetPasswordPage = lazy(() => import("@/pages/reset-password"));
const SetPasswordPage = lazy(() => import("@/pages/set-password"));
const ThreadPage = lazy(() => import("@/pages/threads/[slug]"));
const TicketPage = lazy(() => import("@/pages/tickets/[ticketId]"));
const TicketsPage = lazy(() => import("@/pages/tickets"));
const UserProfilePage = lazy(() => import("@/pages/users/[username]"));
const WorkflowsPage = lazy(() => import("@/pages/workflows"));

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
  const Page: RoutePage = routeForPattern(ROUTES, NOT_FOUND, router.pathname);
  return (
    <>
      <RouteProgressBar pending={router.isNavigating} />
      <Suspense fallback={<PageLoadingBar />}>
        <App Component={Page} pageProps={{}} />
      </Suspense>
    </>
  );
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
