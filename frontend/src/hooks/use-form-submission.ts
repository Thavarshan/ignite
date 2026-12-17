import { useState } from "react";
import { describeFormError } from "@/lib/form-errors";

interface FormSubmission {
  fieldErrors: Record<string, string>;
  formError: string | null;
  submitting: boolean;
  submit: (
    errors: Record<string, string>,
    request: () => Promise<unknown>,
    knownFields: readonly string[],
  ) => Promise<void>;
}

/**
 * Tracks a form submission. submit shows the validation errors it is given,
 * and when there are none it runs the request. API errors are mapped onto the
 * known fields, and the rest become the form-level error.
 */
export function useFormSubmission(): FormSubmission {
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function submit(
    errors: Record<string, string>,
    request: () => Promise<unknown>,
    knownFields: readonly string[],
  ) {
    setFieldErrors(errors);
    setFormError(null);
    if (Object.keys(errors).length > 0) {
      return;
    }

    setSubmitting(true);
    try {
      await request();
    } catch (error) {
      const described = describeFormError(error, knownFields);
      setFieldErrors(described.fields);
      setFormError(described.message);
    } finally {
      setSubmitting(false);
    }
  }

  return { fieldErrors, formError, submitting, submit };
}
