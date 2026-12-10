"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import styles from "./page.module.scss";

const authUrl = "/api/manager/auth";
const managerHeaders = { "X-Manager-Request": "1" };

type Session = { username: string };

export default function ManagerPage() {
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();

    async function restoreSession() {
      try {
        const response = await fetch(`${authUrl}/session`, {
          cache: "no-store",
          signal: controller.signal,
        });
        if (response.status === 401) return;
        if (!response.ok) throw new Error("Could not restore the manager session");

        const currentSession: Session = await response.json();
        if (!controller.signal.aborted) setSession(currentSession);
      } catch {
        if (!controller.signal.aborted) setError("Не удалось проверить вход. Попробуйте войти.");
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }

    void restoreSession();
    return () => controller.abort();
  }, []);

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;

    const form = event.currentTarget;
    const fields = new FormData(form);
    setBusy(true);
    setError("");
    try {
      const response = await fetch(`${authUrl}/login`, {
        method: "POST",
        headers: { ...managerHeaders, "Content-Type": "application/json" },
        body: JSON.stringify({
          username: fields.get("username"),
          password: fields.get("password"),
        }),
      });
      if (response.status === 401) {
        setError("Неверный логин или пароль.");
        return;
      }
      if (response.status === 503) {
        setError("Учётная запись менеджера ещё не настроена.");
        return;
      }
      if (!response.ok) throw new Error("Sign-in failed");

      const currentSession: Session = await response.json();
      form.reset();
      setSession(currentSession);
    } catch {
      setError("Не удалось войти. Попробуйте ещё раз.");
    } finally {
      setBusy(false);
    }
  }

  async function signOut() {
    if (busy) return;

    setBusy(true);
    setError("");
    try {
      const response = await fetch(`${authUrl}/logout`, {
        method: "POST",
        headers: managerHeaders,
      });
      if (!response.ok) throw new Error("Sign-out failed");
      setSession(null);
    } catch {
      setError("Не удалось выйти. Попробуйте ещё раз.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className={styles.page}>
      <section className={styles.card} aria-labelledby="manager-heading">
        <header className={styles.header}>
          <Link href="/">Miracle · Чат поддержки</Link>
          <h1 id="manager-heading">Кабинет менеджера</h1>
        </header>

        <div className={styles.content}>
          {loading ? (
            <p role="status">Проверяем вход…</p>
          ) : session ? (
            <>
              <p>Вы вошли как <strong>{session.username}</strong>.</p>
              <button type="button" disabled={busy} onClick={signOut}>
                {busy ? "Выходим…" : "Выйти"}
              </button>
            </>
          ) : (
            <form className={styles.form} method="post" onSubmit={signIn}>
              <label>
                Логин
                <input name="username" autoComplete="username" maxLength={128} required />
              </label>
              <label>
                Пароль
                <input
                  name="password"
                  type="password"
                  autoComplete="current-password"
                  maxLength={1024}
                  required
                />
              </label>
              <button type="submit" disabled={busy}>
                {busy ? "Входим…" : "Войти"}
              </button>
            </form>
          )}
          {error && <p className={styles.error} role="alert">{error}</p>}
        </div>
      </section>
    </main>
  );
}
