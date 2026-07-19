"use client";

import { useRouter } from "next/navigation";
import { createContext, useContext, useEffect, useState } from "react";

import { ApiError, clearToken, getToken } from "@/lib/api";
import { fetchMe, type User } from "@/lib/auth";

const AuthContext = createContext<User | null>(null);

export function useUser(): User | null {
  return useContext(AuthContext);
}

export default function AuthGuard({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [status, setStatus] = useState<"checking" | "ready">("checking");

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    fetchMe()
      .then((u) => {
        setUser(u);
        setStatus("ready");
      })
      .catch((err) => {
        // Expired/invalid token → bounce to login.
        if (err instanceof ApiError && err.status === 401) {
          clearToken();
        }
        router.replace("/login");
      });
  }, [router]);

  if (status === "checking") {
    return (
      <div className="flex min-h-screen items-center justify-center text-sm text-neutral-400">
        Loading…
      </div>
    );
  }

  return <AuthContext.Provider value={user}>{children}</AuthContext.Provider>;
}
