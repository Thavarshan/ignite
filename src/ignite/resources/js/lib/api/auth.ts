import { apiRequest } from "./client";
import type {
  AuthResponse,
  CompletePasswordResetInput,
  LoginInput,
  RequestPasswordResetInput,
  RegisterInput,
  SetPasswordInput,
  User,
} from "./types";

export const authApi = {
  register(input: RegisterInput): Promise<AuthResponse> {
    return apiRequest<AuthResponse>("/v1/register", {
      method: "POST",
      body: input,
    });
  },

  login(input: LoginInput): Promise<AuthResponse> {
    return apiRequest<AuthResponse>("/v1/login", {
      method: "POST",
      body: input,
    });
  },

  setPassword(input: SetPasswordInput): Promise<void> {
    return apiRequest<undefined>("/v1/password/setup", {
      method: "POST",
      body: input,
    });
  },

  requestPasswordReset(
    input: RequestPasswordResetInput,
  ): Promise<{ message: string }> {
    return apiRequest<{ message: string }>("/v1/password/forgot", {
      method: "POST",
      body: input,
    });
  },

  resetPassword(input: CompletePasswordResetInput): Promise<void> {
    return apiRequest<undefined>("/v1/password/reset", {
      method: "POST",
      body: input,
    });
  },

  me(token: string): Promise<User> {
    return apiRequest<User>("/v1/me", { token });
  },

  logout(token: string): Promise<void> {
    return apiRequest<undefined>("/v1/logout", { method: "POST", token });
  },
};
