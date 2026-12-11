"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { useCabinetSession } from "@/features/auth/hooks/use-cabinet-session";
import styles from "./manager.module.scss";

const sections = [
  { href: "/manager", label: "Заявки" },
  { href: "/manager/users", label: "Клиенты" },
];

export default function ManagerLayout({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const { session, busy, error, logout } = useCabinetSession(0);
  const current = sections.find(({ href }) => href === pathname);

  return (
    <div className={styles.shell}>
      {!session ? (
        <p className={styles.loading} role="status">Проверяем сессию…</p>
      ) : (
        <>
          <aside className={styles.sidebar}>
            <div className={styles.brand}>
              <span className={styles.brandMark} aria-hidden="true">M</span>
              <div>
                <strong>Miracle</strong>
                <span>Кабинет менеджера</span>
              </div>
            </div>
            <nav className={styles.navigation} aria-label="Разделы кабинета">
              {sections.map(({ href, label }) => (
                <Link key={href} href={href} aria-current={href === pathname ? "page" : undefined}>
                  {label}
                </Link>
              ))}
            </nav>
          </aside>
          <main className={styles.main} key={session.username}>
            <header className={styles.topbar}>
              <h1>{current?.label ?? "Кабинет менеджера"}</h1>
              <div className={styles.account}>
                <span>{session.username}</span>
                <button type="button" onClick={logout} disabled={busy}>
                  {busy ? "Выходим…" : "Выйти"}
                </button>
              </div>
            </header>
            {error && <p className={styles.error} role="alert">{error}</p>}
            {children}
          </main>
        </>
      )}
    </div>
  );
}
