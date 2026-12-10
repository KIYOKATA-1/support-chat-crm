"use client";

import { useEffect, useState, type ReactNode } from "react";
import {
  announceSessionChange, cabinetPath, openSessionChannel, readSession, signOut,
  type RoleId, type Session,
} from "@/lib/auth";
import styles from "../app/auth.module.scss";

type Props = {
  title: string;
  roleId: RoleId;
  children?: (session: Session) => ReactNode;
};

export default function Cabinet({ title, roleId, children }: Props) {
  const [session, setSession] = useState<Session | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    const channel = openSessionChannel();

    function reload() {
      window.location.reload();
    }

    function restorePage(event: PageTransitionEvent) {
      if (event.persisted) reload();
    }

    async function verifySession() {
      try {
        const current = await readSession(controller.signal);
        if (controller.signal.aborted) return;

        if (!current) {
          window.location.replace("/login");
        } else if (current.roleId !== roleId) {
          window.location.replace(cabinetPath(current.roleId));
        } else {
          setSession(current);
        }
      } catch {
        if (!controller.signal.aborted) window.location.replace("/login");
      }
    }

    channel?.addEventListener("message", reload);
    window.addEventListener("pageshow", restorePage);
    void verifySession();
    return () => {
      controller.abort();
      channel?.close();
      window.removeEventListener("pageshow", restorePage);
    };
  }, [roleId]);

  async function logout() {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const response = await signOut();
      if (!response.ok && response.status !== 401) throw new Error("Sign-out failed");
      setSession(null);
      announceSessionChange();
      window.location.replace("/login");
    } catch {
      setError("Не удалось выйти. Попробуйте ещё раз.");
      setBusy(false);
    }
  }

  if (!session) {
    return <main className={styles.page}><p role="status">Проверяем вход…</p></main>;
  }

  return (
    <main className={styles.page}>
      <section className={styles.card} aria-labelledby="cabinet-heading">
        <header className={styles.header}>
          <p>Miracle</p>
          <h1 id="cabinet-heading">{title}</h1>
        </header>
        <div className={styles.content}>
          <p>Вы вошли как <strong>{session.username}</strong>.</p>
          <button type="button" onClick={logout} disabled={busy}>
            {busy ? "Выходим…" : "Выйти"}
          </button>
          {error && <p className={styles.error} role="alert">{error}</p>}
        </div>
      </section>
      {children?.(session)}
    </main>
  );
}
