"use client";

import { useEffect, useState, type FormEvent } from "react";
import { announceSessionChange, cabinetPath, readSession, signIn } from "@/lib/auth";
import styles from "../auth.module.scss";

export default function LoginPage() {
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();

    async function restoreSession() {
      try {
        const session = await readSession(controller.signal);
        if (controller.signal.aborted) return;
        if (session) {
          window.location.replace(cabinetPath(session.roleId));
          return;
        }
      } catch {
        if (controller.signal.aborted) return;
        setError("Не удалось проверить вход. Попробуйте войти.");
      }
      setLoading(false);
    }

    void restoreSession();
    return () => controller.abort();
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;

    const fields = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      const response = await signIn(fields);
      if (response.status === 401) {
        setError("Неверный логин или пароль.");
      } else if (response.status === 503) {
        setError("Вход пока не настроен.");
      } else if (response.ok) {
        const session = await readSession();
        if (!session) throw new Error("The server did not confirm the session");
        announceSessionChange();
        window.location.replace(cabinetPath(session.roleId));
        return;
      } else {
        throw new Error("Sign-in failed");
      }
    } catch {
      setError("Не удалось войти. Попробуйте ещё раз.");
    }
    setBusy(false);
  }

  return (
    <main className={styles.page}>
      <section className={styles.card} aria-labelledby="login-heading">
        <header className={styles.header}>
          <p>Miracle</p>
          <h1 id="login-heading">Вход в Miracle</h1>
        </header>
        <div className={styles.content}>
          {loading ? (
            <p role="status">Проверяем вход…</p>
          ) : (
            <form className={styles.form} method="post" onSubmit={submit}>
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
