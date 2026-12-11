import type { ReactNode } from "react";
import { Brand } from "../brand/brand";
import styles from "./auth-card.module.scss";

type Props = {
  headingId: string;
  title: string;
  children: ReactNode;
  error: string;
};

export function AuthCard({ headingId, title, children, error }: Props) {
  return (
    <main className={styles.page}>
      <section className={styles.card} aria-labelledby={headingId}>
        <header className={styles.header}>
          <Brand />
          <h1 id={headingId}>{title}</h1>
        </header>
        <div className={styles.content}>
          {children}
          {error && <p className={styles.error} role="alert">{error}</p>}
        </div>
      </section>
    </main>
  );
}

export function SessionLoading() {
  return <main className={styles.page}><p role="status">Проверяем вход…</p></main>;
}
