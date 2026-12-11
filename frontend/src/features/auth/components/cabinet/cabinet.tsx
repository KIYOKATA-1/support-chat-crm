"use client";

import type { ReactNode } from "react";
import type { RoleId, Session } from "../../auth-api";
import { useCabinetSession } from "../../hooks/use-cabinet-session";
import { SessionLoading } from "../auth-card/auth-card";
import { Brand } from "../brand/brand";
import styles from "./cabinet.module.scss";

type Props = {
  title: string;
  roleId: RoleId;
  children?: (session: Session) => ReactNode;
};

export function Cabinet({ title, roleId, children }: Props) {
  const { session, busy, error, logout } = useCabinetSession(roleId);

  if (!session) return <SessionLoading />;

  return (
    <div className={styles.page}>
      <div className={styles.content}>
        <header className={styles.header}>
          <Brand subtitle={title} />
          <div className={styles.account}>
            <span>{session.username}</span>
            <button type="button" onClick={logout} disabled={busy}>
              {busy ? "Выходим…" : "Выйти"}
            </button>
          </div>
        </header>
        <main>
          {error && <p className={styles.error} role="alert">{error}</p>}
          {children?.(session)}
        </main>
      </div>
    </div>
  );
}
