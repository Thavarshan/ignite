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

  it("shows a retry action after the activity request fails", async () => {
    let requests = 0;
    server.use(
      ...signIn({ user }),
      http.get(apiUrl(`/v1/users/${user.username}/activity`), () => {
        requests += 1;
        if (requests === 1) {
          return HttpResponse.json(
            { message: "Activity is temporarily unavailable." },
            { status: 500 },
          );
        }
        return HttpResponse.json({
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
        });
      }),
    );
    renderSignedIn(
      <UserActivityTimeline token={TOKEN} username={user.username} />,
    );

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "We could not load this",
    );
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByText("Signed in")).toBeVisible();
    expect(requests).toBe(2);
  });

  it("shows support ticket openings and their safe title", async () => {
    server.use(
      ...signIn({ user }),
      http.get(
        apiUrl(`/v1/users/${user.username}/activity`),
        () =>
          HttpResponse.json({
            total: 1,
            data: [
              {
                id: 4,
                action: "support.ticket_created",
                details: { title: "Cannot access my account" },
                occurred_at: "2026-12-22T10:30:00Z",
                actor_name: user.name,
              },
            ],
          }),
      ),
    );
    renderSignedIn(
      <UserActivityTimeline token={TOKEN} username={user.username} />,
    );

    expect(await screen.findByText("Opened a support ticket")).toBeVisible();
    expect(screen.getByText("Cannot access my account")).toBeVisible();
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

  it("shows discussion titles and uses a safe fallback for unknown actions", async () => {
    server.use(
      ...signIn({ user }),
      http.get(
        apiUrl(`/v1/users/${user.username}/activity`),
        () =>
          HttpResponse.json({
            total: 2,
            data: [
              {
                id: 2,
                action: "content.thread_created",
                details: { title: "Account access" },
                occurred_at: "2026-12-22T10:30:00Z",
                actor_name: null,
              },
              {
                id: 1,
                action: "custom.unrecognized",
                details: { title: "Do not display this value" },
                occurred_at: "2026-12-21T10:30:00Z",
                actor_name: null,
              },
            ],
          }),
      ),
    );
    renderSignedIn(
      <UserActivityTimeline token={TOKEN} username={user.username} />,
    );

    expect(await screen.findByText("Started a discussion")).toBeVisible();
    expect(screen.getByText("Account access")).toBeVisible();
    expect(screen.getByText("Account activity")).toBeVisible();
    expect(screen.queryByText("Do not display this value")).toBeNull();
  });

  it("shows safe context for ticket lifecycle activity", async () => {
    server.use(
      ...signIn({ user }),
      http.get(
        apiUrl(`/v1/users/${user.username}/activity`),
        () =>
          HttpResponse.json({
            total: 7,
            data: [
              {
                id: 7,
                action: "support.ticket_updated",
                details: {
                  ticket_id: 71,
                  status: "resolved",
                  priority: "high",
                  category: "billing",
                  team: "support",
                },
                occurred_at: "2026-12-22T10:30:00Z",
                actor_name: null,
              },
              {
                id: 6,
                action: "support.ticket_updated",
                details: { ticket_id: 72 },
                occurred_at: "2026-12-22T10:30:00Z",
                actor_name: null,
              },
              {
                id: 5,
                action: "support.ticket_updated",
                details: null,
                occurred_at: "2026-12-22T10:30:00Z",
                actor_name: null,
              },
              {
                id: 4,
                action: "support.ticket_assigned",
                details: { ticket_id: 73, assigned_to_id: 4 },
                occurred_at: "2026-12-22T10:30:00Z",
                actor_name: null,
              },
              {
                id: 3,
                action: "support.ticket_assigned",
                details: { ticket_id: 74 },
                occurred_at: "2026-12-22T10:30:00Z",
                actor_name: null,
              },
              {
                id: 2,
                action: "support.ticket_unassigned",
                details: { ticket_id: 75 },
                occurred_at: "2026-12-22T10:30:00Z",
                actor_name: null,
              },
              {
                id: 1,
                action: "support.ticket_message_created",
                details: { ticket_id: 76 },
                occurred_at: "2026-12-22T10:30:00Z",
                actor_name: null,
              },
            ],
          }),
      ),
    );
    renderSignedIn(
      <UserActivityTimeline token={TOKEN} username={user.username} />,
    );

    expect(
      await screen.findByText("Ticket #71 changed status to resolved, priority to high, category to billing, team to support"),
    ).toBeVisible();
    expect(screen.getByText("Ticket #72")).toBeVisible();
    expect(screen.getByText("Ticket #73 assigned to agent #4")).toBeVisible();
    expect(screen.getByText("Ticket #74")).toBeVisible();
    expect(screen.getByText("Ticket #75 assignment cleared")).toBeVisible();
    expect(screen.getByText("Ticket #76")).toBeVisible();
    expect(screen.getAllByText("Updated a support ticket")).toHaveLength(3);
    expect(screen.getAllByText("Assigned a support ticket")).toHaveLength(2);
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
