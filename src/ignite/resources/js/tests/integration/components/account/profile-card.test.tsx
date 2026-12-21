import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { ProfileCard } from "@/components/account/profile-card";
import { apiUrl, errorBody, jsonHandler } from "../../../support/api";
import { makeUser } from "../../../support/fixtures";
import { server } from "../../../support/server";
import { signIn } from "../../../support/session";
import { renderSignedIn } from "./await-session";

const user = makeUser();
const userPath = apiUrl(`/v1/users/${user.username}`);

async function submitProfile() {
  await userEvent.click(screen.getByRole("button", { name: "Save changes" }));
}

describe("ProfileCard", () => {
  it("starts with the signed-in user's name and email", async () => {
    server.use(...signIn({ user }));
    renderSignedIn(<ProfileCard user={user} />);

    expect(await screen.findByLabelText("Name")).toHaveValue(user.name);
    expect(screen.getByLabelText("Email")).toHaveValue(user.email);
  });

  it("saves trimmed values and shows the saved profile", async () => {
    let body: unknown;
    server.use(
      ...signIn({ user }),
      http.put(userPath, async ({ request }) => {
        body = await request.json();
        return HttpResponse.json({
          ...user,
          name: "Grace Hopper",
          email: "grace@example.com",
        });
      }),
    );
    renderSignedIn(<ProfileCard user={user} />);

    const name = await screen.findByLabelText("Name");
    await userEvent.clear(name);
    await userEvent.type(name, "  Grace Hopper  ");
    const email = screen.getByLabelText("Email");
    await userEvent.clear(email);
    await userEvent.type(email, " grace@example.com ");
    await submitProfile();

    expect(await screen.findByText("Profile updated.")).toBeInTheDocument();
    expect(body).toEqual({
      name: "Grace Hopper",
      email: "grace@example.com",
    });
    expect(screen.getByLabelText("Name")).toHaveValue("Grace Hopper");
    expect(screen.getByLabelText("Email")).toHaveValue("grace@example.com");
  });

  it("validates the fields before sending anything", async () => {
    let updates = 0;
    server.use(
      ...signIn({ user }),
      http.put(userPath, () => {
        updates += 1;
        return HttpResponse.json(user);
      }),
    );
    renderSignedIn(<ProfileCard user={user} />);

    const name = await screen.findByLabelText("Name");
    await userEvent.clear(name);
    await userEvent.clear(screen.getByLabelText("Email"));
    await userEvent.type(screen.getByLabelText("Email"), "nope");
    await submitProfile();

    expect(await screen.findByText("Name is required.")).toBeInTheDocument();
    expect(
      screen.getByText("Enter a valid email address."),
    ).toBeInTheDocument();
    expect(name).toHaveAttribute("aria-invalid", "true");

    await userEvent.clear(screen.getByLabelText("Email"));
    await userEvent.type(screen.getByLabelText("Email"), "ab");
    await userEvent.type(name, "Ada");
    await submitProfile();

    expect(
      await screen.findByText("Email must be between 3 and 255 characters."),
    ).toBeInTheDocument();
    expect(updates).toBe(0);
  });

  it("shows field errors from the API under the matching field", async () => {
    server.use(
      ...signIn({ user }),
      jsonHandler(
        "put",
        `/v1/users/${user.username}`,
        errorBody("validation_error", "Invalid.", {
          email: ["Email is already in use."],
        }),
        422,
      ),
    );
    renderSignedIn(<ProfileCard user={user} />);
    await screen.findByLabelText("Name");

    await submitProfile();

    expect(
      await screen.findByText("Email is already in use."),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Email")).toHaveAttribute(
      "aria-invalid",
      "true",
    );
  });

  it("shows the form-level message for other API errors", async () => {
    server.use(
      ...signIn({ user }),
      jsonHandler(
        "put",
        `/v1/users/${user.username}`,
        errorBody("server_error", "Could not save your profile."),
        500,
      ),
    );
    renderSignedIn(<ProfileCard user={user} />);
    await screen.findByLabelText("Name");

    await submitProfile();

    expect(
      await screen.findByText("Could not save your profile."),
    ).toBeInTheDocument();
    expect(screen.queryByText("Profile updated.")).not.toBeInTheDocument();
  });

  it("disables the form while the profile is saving", async () => {
    let release!: () => void;
    const finished = new Promise<void>((resolve) => {
      release = resolve;
    });
    server.use(
      ...signIn({ user }),
      http.put(userPath, async () => {
        await finished;
        return HttpResponse.json(user);
      }),
    );
    renderSignedIn(<ProfileCard user={user} />);
    await screen.findByLabelText("Name");

    await submitProfile();

    expect(
      await screen.findByRole("button", { name: "Saving..." }),
    ).toBeDisabled();
    expect(screen.getByLabelText("Name")).toBeDisabled();
    expect(screen.getByLabelText("Email")).toBeDisabled();

    release();
    expect(await screen.findByText("Profile updated.")).toBeInTheDocument();
  });
});
