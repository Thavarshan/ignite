import { fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { TicketDetails } from "@/components/tickets/ticket-details";
import type { TicketDetailsProps } from "@/components/tickets/ticket-details";
import { makeRun } from "../../../support/fixtures";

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
    canViewNotes: false,
    canAddNote: false,
    canUpdate: false,
    canClaim: false,
    claiming: false,
    onClaim: vi.fn(),
    message: "",
    sending: false,
    updating: false,
    onMessageChange: vi.fn(),
    onSend: vi.fn(),
    onUpdate: vi.fn(),
    canViewWorkflows: false,
    workflowRuns: [],
    workflowRunsError: null,
    workflowRunsLoading: false,
    onRetryWorkflowRuns: vi.fn(),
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
              id: 2,
              author: {
                id: 1,
                name: "Ada Lovelace",
                username: "ada-lovelace",
              },
              body: "I still cannot sign in.",
              is_internal: false,
              created_at: ticket.created_at,
            },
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
          canViewNotes: true,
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

    expect(
      screen.getByRole("region", { name: "Internal notes" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Private follow-up.")).toBeVisible();
    const conversation = screen.getByRole("region", { name: "Conversation" });
    const notes = screen.getByRole("region", { name: "Internal notes" });
    expect(within(conversation).getByText("I still cannot sign in.")).toBeVisible();
    expect(
      within(conversation).queryByText("Private follow-up."),
    ).not.toBeInTheDocument();
    expect(within(notes).getByText("Private follow-up.")).toBeVisible();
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

  it("lets authorized staff add a private note", async () => {
    const onSend = vi.fn();
    render(
      <TicketDetails
        {...props({
          canReply: true,
          canViewNotes: true,
          canAddNote: true,
          message: "Agent-only detail",
          onSend,
        })}
      />,
    );

    await userEvent.click(
      screen.getByRole("button", { name: "Add internal note" }),
    );

    expect(onSend).toHaveBeenCalledWith(expect.anything(), true);
  });

  it("offers a claim action only when the parent authorizes it", async () => {
    const onClaim = vi.fn();
    render(<TicketDetails {...props({ canClaim: true, onClaim })} />);

    await userEvent.click(screen.getByRole("button", { name: "Claim ticket" }));

    expect(onClaim).toHaveBeenCalledOnce();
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
    expect(screen.getByLabelText("Write a reply")).toHaveValue("Draft response");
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
    await userEvent.type(screen.getByLabelText("Write a reply"), "!");
    await userEvent.click(screen.getByRole("button", { name: "Send reply" }));

    expect(onMessageChange).toHaveBeenCalled();
    expect(onSend).toHaveBeenCalledOnce();
  });

  it("renders linked workflow runs with optional metadata", () => {
    render(
      <TicketDetails
        {...props({
          canViewWorkflows: true,
          workflowRuns: [
            makeRun({
              run_id: "queued-run",
              status: null,
              model: null,
              purpose: null,
              prompt: null,
              response: null,
              error: null,
            }),
            makeRun({
              run_id: "failed-run",
              status: "failed",
              model: "gpt-test",
              purpose: "agent_task",
              prompt: "Resolve the issue",
              response: null,
              error: "Provider unavailable.",
              input_tokens: 24,
              output_tokens: null,
            }),
            makeRun({
              run_id: "complete-run",
              status: "completed",
              model: null,
              purpose: null,
              prompt: null,
              response: "Account access restored.",
              error: null,
              input_tokens: null,
              output_tokens: 12,
            }),
          ],
        })}
      />,
    );

    expect(screen.getByText("Queued")).toBeVisible();
    expect(screen.getByText("Failed")).toBeVisible();
    expect(screen.getByText("gpt-test")).toBeVisible();
    expect(screen.getByText("agent task")).toBeVisible();
    expect(screen.getByText("Resolve the issue")).toBeVisible();
    expect(screen.getByText("Provider unavailable.")).toBeVisible();
    expect(screen.getByText("24 input · — output tokens")).toBeVisible();
    expect(screen.getByText("Account access restored.")).toBeVisible();
    expect(screen.getByText("— input · 12 output tokens")).toBeVisible();
  });

  it("shows empty, loading, and error states for workflow history", async () => {
    const onRetryWorkflowRuns = vi.fn();
    const { rerender } = render(
      <TicketDetails
        {...props({
          canViewWorkflows: true,
          workflowRuns: [],
          onRetryWorkflowRuns,
        })}
      />,
    );
    expect(
      screen.getByText("No AI workflow runs are linked to this ticket."),
    ).toBeVisible();

    rerender(
      <TicketDetails
        {...props({
          canViewWorkflows: true,
          workflowRuns: undefined,
          workflowRunsLoading: true,
          onRetryWorkflowRuns,
        })}
      />,
    );
    expect(screen.getByText("Loading AI runs…")).toBeVisible();

    rerender(
      <TicketDetails
        {...props({
          canViewWorkflows: true,
          workflowRuns: undefined,
          workflowRunsError: new Error("Workflow history unavailable."),
          onRetryWorkflowRuns,
        })}
      />,
    );
    expect(screen.getByText("Workflow history unavailable.")).toBeVisible();
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(onRetryWorkflowRuns).toHaveBeenCalledOnce();
  });

  it("submits a reply with Ctrl+Enter only when it is ready", () => {
    const requestSubmit = vi
      .spyOn(HTMLFormElement.prototype, "requestSubmit")
      .mockImplementation(() => undefined);
    const textarea = () => screen.getByLabelText("Write a reply");

    const { rerender } = render(
        <TicketDetails
        {...props({
          canReply: true,
          message: "",
        })}
      />,
    );
    fireEvent.keyDown(textarea(), { key: "a", ctrlKey: true });
    fireEvent.keyDown(textarea(), { key: "Enter" });
    fireEvent.keyDown(textarea(), { key: "Enter", ctrlKey: true });
    expect(requestSubmit).not.toHaveBeenCalled();

    rerender(
      <TicketDetails
        {...props({
          canReply: true,
          message: "A quick answer",
          sending: true,
        })}
      />,
    );
    fireEvent.keyDown(textarea(), { key: "Enter", ctrlKey: true });
    expect(requestSubmit).not.toHaveBeenCalled();

    rerender(
      <TicketDetails
        {...props({
          canReply: true,
          message: "A quick answer",
          sending: false,
        })}
      />,
    );
    fireEvent.keyDown(textarea(), { key: "Enter", ctrlKey: true });
    expect(requestSubmit).toHaveBeenCalledOnce();
    requestSubmit.mockRestore();
  });
});
