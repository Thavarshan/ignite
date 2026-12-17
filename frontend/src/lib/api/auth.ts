import { apiRequest } from "./client";
import type { AuthResponse, LoginInput, RegisterInput, User } from "./types";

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

  me(token: string): Promise<User> {
    return apiRequest<User>("/v1/me", { token });
  },

  logout(token: string): Promise<void> {
    return apiRequest<undefined>("/v1/logout", { method: "POST", token });
  },
};
