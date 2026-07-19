import { api, setToken } from "./api";

export type User = {
  id: number;
  email: string;
  created_at: string;
};

type TokenOut = {
  access_token: string;
  token_type: string;
  user: User;
};

export async function login(email: string, password: string): Promise<User> {
  const res = await api<TokenOut>("/auth/login", {
    method: "POST",
    body: { email, password },
  });
  setToken(res.access_token);
  return res.user;
}

export async function register(email: string, password: string): Promise<User> {
  const res = await api<TokenOut>("/auth/register", {
    method: "POST",
    body: { email, password },
  });
  setToken(res.access_token);
  return res.user;
}

export function fetchMe(): Promise<User> {
  return api<User>("/auth/me");
}
