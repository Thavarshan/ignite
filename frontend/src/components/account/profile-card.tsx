import { useState, type SubmitEvent } from "react";
import { Loader2, Save, UserRound } from "lucide-react";
import { FormAlert } from "@/components/auth/form-alert";
import { FormField } from "@/components/auth/form-field";
import { Button } from "@/components/ui/button";
import { SettingsCard } from "@/components/account/settings-card";
import { useAuth } from "@/contexts/auth-context";
import { useFormSubmission } from "@/hooks/use-form-submission";
import type { User } from "@/lib/api";
import { collectErrors, validateEmail, validateName } from "@/lib/validation";

interface ProfileCardProps {
  user: User;
}

/**
 * Card with the form for changing the signed-in user's name and email address.
 */
export function ProfileCard({ user }: ProfileCardProps) {
  const { updateProfile } = useAuth();

  const [profileName, setProfileName] = useState(user.name);
  const [profileEmail, setProfileEmail] = useState(user.email);
  const [profileSuccess, setProfileSuccess] = useState<string | null>(null);
  const {
    fieldErrors: profileErrors,
    formError: profileError,
    submitting: savingProfile,
    submit,
  } = useFormSubmission();

  async function handleProfileSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();

    const trimmedName = profileName.trim();
    const trimmedEmail = profileEmail.trim();
    setProfileSuccess(null);
    await submit(
      collectErrors({
        name: validateName(trimmedName),
        email: validateEmail(trimmedEmail),
      }),
      async () => {
        const updated = await updateProfile({
          name: trimmedName,
          email: trimmedEmail,
        });
        setProfileName(updated.name);
        setProfileEmail(updated.email);
        setProfileSuccess("Profile updated.");
      },
      ["name", "email"],
    );
  }

  return (
    <SettingsCard
      icon={<UserRound className="size-4" />}
      title="Profile"
      description="Update the name and email address associated with your account."
    >
      <form
        onSubmit={(event) => void handleProfileSubmit(event)}
        noValidate
        className="space-y-4"
      >
        {profileError ? <FormAlert message={profileError} /> : null}
        {profileSuccess ? (
          <FormAlert kind="success" message={profileSuccess} />
        ) : null}
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            id="profile-name"
            name="name"
            label="Name"
            autoComplete="name"
            value={profileName}
            onChange={(event) => {
              setProfileName(event.target.value);
            }}
            error={profileErrors.name}
            disabled={savingProfile}
          />
          <FormField
            id="profile-email"
            name="email"
            label="Email"
            type="email"
            autoComplete="email"
            value={profileEmail}
            onChange={(event) => {
              setProfileEmail(event.target.value);
            }}
            error={profileErrors.email}
            disabled={savingProfile}
          />
        </div>
        <Button type="submit" disabled={savingProfile}>
          {savingProfile ? <Loader2 className="animate-spin" /> : <Save />}
          {savingProfile ? "Saving..." : "Save changes"}
        </Button>
      </form>
    </SettingsCard>
  );
}
