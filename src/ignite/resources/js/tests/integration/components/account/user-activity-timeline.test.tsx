import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { UserActivityTimeline } from "@/components/common/user-activity-timeline";
import type { UserActivityPage } from "@/lib/api";
import { apiUrl } from "../../../support/api";
import { makeUser } from "../../../support/fixtures";
import { server } from "../../../support/server";
import { signIn, TOKEN } from "../../../support/session";
import { renderSignedIn } from "./await-session";

const user = makeUser();

describe("UserActivityTimeline", () => {
  it("groups the user's activity by date and labels events safely", async () => {
    const activities: UserActivityPage = {
      total: 2,
      data: [
        {
          id: 2,
          action: "security.password_changed",
          details: { method: "password_reset" },
          occurred_at: "2026-12-22T10:30:00Z",
          actor_name: user.name,
        },
        {
          id: 1,
          action: "account.registered",
          details: { name: user.name },
          occurred_at: "2026-12-21T10:30:00Z",
          actor_name: user.name,
        },
      ],
    };
    server.use(
      ...signIn({ user }),
      http.get(
        apiUrl(`/v1/users/${user.username}/activity`),
        () => HttpResponse.json(activities),
      ),
    );
    renderSignedIn(
      <UserActivityTimeline token={TOKEN} username={user.username} />,
    );

    expect(await screen.findByText("Password changed")).toBeInTheDocument();
    expect(screen.getByText("Account created")).toBeInTheDocument();
    expect(screen.getAllByText(new RegExp(`by ${user.name}`))).toHaveLength(2);
    expect(screen.getAllByRole("region")).toHaveLength(2);
  });

  it("shows a clear empty state when no activity has been recorded", async () => {
    server.use(
      ...signIn({ user }),
      http.get(
        apiUrl(`/v1/users/${user.username}/activity`),
        () => HttpResponse.json({ data: [], total: 0 }),
      ),
    );
    renderSignedIn(
      <UserActivityTimeline token={TOKEN} username={user.username} />,
    );

    expect(await screen.findByText("No activity yet")).toBeInTheDocument();
  });

  it("does not repeat the profile owner as the actor on their own timeline", async () => {
    server.use(
      ...signIn({ user }),
      http.get(
        apiUrl(`/v1/users/${user.username}/activity`),
        () =>
          HttpResponse.json({
            total: 1,
            data: [
              {
                id: 1,
                action: "auth.login",
                details: null,
                occurred_at: "2026-12-22T10:30:00Z",
                actor_name: user.name,
              },
            ],
          }),
      ),
    );
    renderSignedIn(
      <UserActivityTimeline
        token={TOKEN}
        username={user.username}
        isSelf
        profileName={user.name}
      />,
    );

    expect(await screen.findByText("Signed in")).toBeInTheDocument();
    expect(screen.queryByText(`by ${user.name}`)).not.toBeInTheDocument();
  });

  it("paginates through a long activity history", async () => {
    server.use(
      ...signIn({ user }),
      http.get(apiUrl(`/v1/users/${user.username}/activity`), ({ request }) => {
        const offset = new URL(request.url).searchParams.get("offset");
        const data =
                offset === "20"
                  ? [
                      {
                        id: 26,
                  action: "account.registered",
                  details: null,
                  occurred_at: "2026-12-22T10:30:00Z",
                  actor_name: null,
                },
              ]
                : Array.from({ length: 20 }, (_, index) => ({
                    id: index + 1,
                action: "auth.login",
                details: null,
                occurred_at: "2026-12-22T10:30:00Z",
                actor_name: user.name,
              }));
        return HttpResponse.json({ data, total: 26 });
      }),
    );
    renderSignedIn(
      <UserActivityTimeline token={TOKEN} username={user.username} />,
    );

    expect(await screen.findAllByText("Signed in")).toHaveLength(20);
    await userEvent.click(screen.getByRole("link", { name: "Go to next page" }));
    expect(await screen.findByText("Account created")).toBeInTheDocument();
    await userEvent.click(
      screen.getByRole("link", { name: "Go to previous page" }),
    );
    expect(await screen.findAllByText("Signed in")).toHaveLength(20);
  });
});
