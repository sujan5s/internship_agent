"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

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

      <div className="border-t border-neutral-200 px-5 py-4 text-xs text-neutral-500 dark:border-neutral-800">
        v0.1.0 · local
      </div>
    </aside>
  );
}
