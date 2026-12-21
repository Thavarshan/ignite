import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { PermissionGroupCard } from "@/components/admin/permission-group-card";
import { makePermission } from "../../../support/fixtures";

const readThreads = makePermission({
  id: 1,
  name: "threads:read",
  action: "read",
  description: "Read threads.",
});
const createThreads = makePermission({
  id: 2,
  name: "threads:create",
  action: "create",
  description: null,
});

describe("PermissionGroupCard", () => {
  it("shows the resource and how many permissions are granted", () => {
    const { rerender } = render(
      <PermissionGroupCard
        resource="threads"
        permissions={[readThreads, createThreads]}
        selected={new Set()}
        canUpdate
        onToggle={vi.fn()}
        onToggleAll={vi.fn()}
      />,
    );
    expect(screen.getByText("threads")).toBeInTheDocument();
    expect(screen.getByText("0 of 2 granted")).toBeInTheDocument();

    rerender(
      <PermissionGroupCard
        resource="threads"
        permissions={[readThreads]}
        selected={new Set()}
        canUpdate
        onToggle={vi.fn()}
        onToggleAll={vi.fn()}
      />,
    );
    expect(screen.getByText("0 of 1 granted")).toBeInTheDocument();

    rerender(
      <PermissionGroupCard
        resource="threads"
        permissions={[]}
        selected={new Set()}
        canUpdate
        onToggle={vi.fn()}
        onToggleAll={vi.fn()}
      />,
    );
    expect(screen.getByText("0 of 0 granted")).toBeInTheDocument();
  });

  it("checks the boxes for granted permissions and reports changes", async () => {
    const onToggle = vi.fn();
    render(
      <PermissionGroupCard
        resource="threads"
        permissions={[readThreads, createThreads]}
        selected={new Set([readThreads.id])}
        canUpdate
        onToggle={onToggle}
        onToggleAll={vi.fn()}
      />,
    );

    const read = screen.getByRole("checkbox", { name: "threads:read" });
    const create = screen.getByRole("checkbox", { name: "threads:create" });
    expect(read).toBeChecked();
    expect(create).not.toBeChecked();
    expect(read).toBeEnabled();

    await userEvent.click(create);
    expect(onToggle).toHaveBeenLastCalledWith(createThreads.id, true);

    await userEvent.click(read);
    expect(onToggle).toHaveBeenLastCalledWith(readThreads.id, false);
  });

  it("disables the boxes when the user cannot update roles", async () => {
    const onToggle = vi.fn();
    render(
      <PermissionGroupCard
        resource="threads"
        permissions={[readThreads]}
        selected={new Set()}
        canUpdate={false}
        onToggle={onToggle}
        onToggleAll={vi.fn()}
      />,
    );

    const read = screen.getByRole("checkbox", { name: "threads:read" });
    expect(read).toBeDisabled();
    await userEvent.click(read);
    expect(onToggle).not.toHaveBeenCalled();
  });

  it("shows descriptions only when a permission has one", () => {
    render(
      <PermissionGroupCard
        resource="threads"
        permissions={[readThreads, createThreads]}
        selected={new Set()}
        canUpdate
        onToggle={vi.fn()}
        onToggleAll={vi.fn()}
      />,
    );

    expect(screen.getByText("Read threads.")).toBeInTheDocument();
    const createRow = screen
      .getByRole("checkbox", { name: "threads:create" })
      .closest("div");
    expect(createRow).toHaveTextContent(/^threads:create$/);
  });

  it("selects every permission, then clears them all", async () => {
    const onToggleAll = vi.fn();
    const { rerender } = render(
      <PermissionGroupCard
        resource="threads"
        permissions={[readThreads, createThreads]}
        selected={new Set([1])}
        canUpdate
        onToggle={vi.fn()}
        onToggleAll={onToggleAll}
      />,
    );
    expect(screen.getByText("1 of 2 granted")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Select all" }));
    expect(onToggleAll).toHaveBeenLastCalledWith([1, 2], true);

    rerender(
      <PermissionGroupCard
        resource="threads"
        permissions={[readThreads, createThreads]}
        selected={new Set([1, 2])}
        canUpdate
        onToggle={vi.fn()}
        onToggleAll={onToggleAll}
      />,
    );
    await userEvent.click(screen.getByRole("button", { name: "Clear all" }));
    expect(onToggleAll).toHaveBeenLastCalledWith([1, 2], false);
  });

  it("hides the bulk button when the user cannot update", () => {
    render(
      <PermissionGroupCard
        resource="threads"
        permissions={[readThreads]}
        selected={new Set()}
        canUpdate={false}
        onToggle={vi.fn()}
        onToggleAll={vi.fn()}
      />,
    );

    expect(
      screen.queryByRole("button", { name: "Select all" }),
    ).not.toBeInTheDocument();
  });
});
