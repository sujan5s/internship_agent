"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";

import { clearToken } from "@/lib/api";
import { useUser } from "@/components/AuthGuard";

const NAV = [
  { href: "/", label: "Home", icon: "▶" },
  { href: "/internships", label: "Found Internships", icon: "🔍" },
  { href: "/applied", label: "Successfully Applied", icon: "✅" },
  { href: "/profile", label: "Profile & Resume", icon: "👤" },
  { href: "/credentials", label: "Credentials", icon: "🔑" },
  { href: "/settings", label: "Settings", icon: "⚙" },
];

export default function Sidebar() {
  const pathname = usePathname();
  const router = useRouter();
  const user = useUser();

  function logout() {
    clearToken();
    router.replace("/login");
  }

  return (
    <aside className="flex h-screen w-64 shrink-0 flex-col border-r border-neutral-200 bg-neutral-50 dark:border-neutral-800 dark:bg-neutral-950">
      <div className="px-5 py-6">
        <span className="text-lg font-bold tracking-tight">
          Intern<span className="text-indigo-600">Agent</span>
        </span>
        <p className="mt-1 text-xs text-neutral-500">one-click apply</p>
      </div>

      <nav className="flex-1 space-y-1 px-3">
        {NAV.map((item) => {
          const active =
            item.href === "/"
              ? pathname === "/"
              : pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors ${
                active
                  ? "bg-indigo-600 text-white"
                  : "text-neutral-700 hover:bg-neutral-200 dark:text-neutral-300 dark:hover:bg-neutral-800"
              }`}
            >
              <span className="w-4 text-center">{item.icon}</span>
              {item.label}
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-neutral-200 px-4 py-4 dark:border-neutral-800">
        <p className="truncate px-1 text-xs text-neutral-500" title={user?.email}>
          {user?.email ?? "…"}
        </p>
        <button
          onClick={logout}
          className="mt-2 w-full rounded-lg px-3 py-2 text-left text-sm text-neutral-700 transition-colors hover:bg-neutral-200 dark:text-neutral-300 dark:hover:bg-neutral-800"
        >
          ⎋ Log out
        </button>
      </div>
    </aside>
  );
}
