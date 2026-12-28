import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { TicketDetails } from "@/components/tickets/ticket-details";
import type { TicketDetailsProps } from "@/components/tickets/ticket-details";

const ticket = {
  id: 14,
  number: 14,
  requester: { id: 1, name: "Ada Lovelace", username: "ada-lovelace" },
  assigned_to: null,
  title: "Cannot sign in",
  category: null,
  team: null,
  source: "web",
  status: "pending",
  priority: "normal",
  resolved_at: null,
  closed_at: null,
  created_at: "2026-01-02T03:04:05.000Z",
  updated_at: "2026-01-02T03:04:05.000Z",
} as const;

function props(
  overrides: Partial<TicketDetailsProps> = {},
): TicketDetailsProps {
  return {
    ticket,
    messages: [],
    messagesError: null,
    messagesLoading: false,
    onRetryMessages: vi.fn(),
    history: [],
    historyError: null,
    onRetryHistory: vi.fn(),
    canReply: false,
    canUpdate: false,
    message: "",
    sending: false,
    updating: false,
    onMessageChange: vi.fn(),
    onSend: vi.fn(),
    onUpdate: vi.fn(),
    ...overrides,
  };
}

describe("TicketDetails", () => {
  it("shows ticket details and the empty conversation state", () => {
    render(<TicketDetails {...props()} />);

    expect(screen.getByText("Pending")).toBeInTheDocument();
    expect(screen.getByText("No messages in this ticket yet.")).toBeVisible();
    expect(screen.getByText("No changes yet.")).toBeVisible();
    expect(screen.getByText("Unassigned")).toBeInTheDocument();
    expect(screen.getByText("—")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Save changes" }),
    ).not.toBeInTheDocument();
  });

  it("renders an authorized private note and updates status and priority", async () => {
    const onUpdate = vi.fn();
    render(
      <TicketDetails
        {...props({
          ticket: {
            ...ticket,
            status: "closed",
            category: "Account",
            assigned_to: {
              id: 3,
              name: "Support Agent",
              username: "agent",
            },
          },
          messages: [
            {
              id: 1,
              author: {
                id: 3,
                name: "Support Agent",
                username: "agent",
              },
              body: "Private follow-up.",
              is_internal: true,
              created_at: ticket.created_at,
            },
          ],
          history: [
            {
              id: 1,
              actor: {
                id: 3,
                name: "Support Agent",
                username: "agent",
              },
              from_status: null,
              to_status: "open",
              created_at: ticket.created_at,
            },
          ],
          canUpdate: true,
          onUpdate,
        })}
      />,
    );

    expect(screen.getByText("Internal note")).toBeInTheDocument();
    expect(screen.getByText("Private follow-up.")).toBeVisible();
    expect(screen.getAllByText("Support Agent")).toHaveLength(2);
    expect(screen.getByText("Account")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("combobox", { name: "Status" }));
    expect(screen.getByRole("option", { name: "Open" })).toBeInTheDocument();
    await userEvent.click(
      await screen.findByRole("option", { name: "Resolved" }),
    );
    await userEvent.click(screen.getByRole("combobox", { name: "Priority" }));
    await userEvent.click(await screen.findByRole("option", { name: "Urgent" }));
    await userEvent.click(
      screen.getByRole("button", { name: "Save changes" }),
    );

    expect(onUpdate).toHaveBeenCalledWith("resolved", "urgent");
  });

  it("shows a conversation load error with a retry action", async () => {
    const onRetryMessages = vi.fn();
    const onRetryHistory = vi.fn();
    render(
      <TicketDetails
        {...props({
          messagesError: new Error("Conversation unavailable"),
          historyError: new Error("History unavailable"),
          onRetryMessages,
          onRetryHistory,
        })}
      />,
    );

    expect(
      screen.getByText("Conversation unavailable"),
    ).toBeInTheDocument();
    expect(screen.getByText("History unavailable")).toBeInTheDocument();
    const retryButtons = screen.getAllByRole("button", { name: "Try again" });
    await userEvent.click(retryButtons[0]);
    await userEvent.click(retryButtons[1]);

    expect(onRetryMessages).toHaveBeenCalledOnce();
    expect(onRetryHistory).toHaveBeenCalledOnce();
  });

  it("shows loading and reply controls while the conversation is loading", () => {
    render(
      <TicketDetails
        {...props({
          messages: undefined,
          messagesLoading: true,
          canReply: true,
          message: "Draft response",
          sending: true,
        })}
      />,
    );

    expect(screen.getByText("Loading conversation…")).toBeVisible();
    expect(screen.getByRole("button", { name: "Sending…" })).toBeDisabled();
    expect(screen.getByLabelText("Add a reply")).toHaveValue("Draft response");
  });

  it("submits a customer-visible reply", async () => {
    const onSend = vi.fn();
    const onMessageChange = vi.fn();
    render(
      <TicketDetails
        {...props({
          ticket: { ...ticket, status: "open" },
          messages: [
            {
              id: 2,
              author: null,
              body: "Support replied.",
              is_internal: false,
              created_at: ticket.created_at,
            },
          ],
          history: [
            {
              id: 2,
              actor: null,
              from_status: "open",
              to_status: "pending",
              created_at: ticket.updated_at,
            },
          ],
          canReply: true,
          message: "My response",
          onMessageChange,
          onSend,
        })}
      />,
    );

    expect(screen.getByText("Support")).toBeInTheDocument();
    expect(screen.getByText("Support replied.")).toBeVisible();
    expect(screen.getByText("Open → Pending")).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText("Add a reply"), "!");
    await userEvent.click(screen.getByRole("button", { name: "Send reply" }));

    expect(onMessageChange).toHaveBeenCalled();
    expect(onSend).toHaveBeenCalledOnce();
  });
});
