import type { ReactNode } from "react";
import styles from "./auth-card.module.scss";

type Props = {
  headingId: string;
  title: string;
  children: ReactNode;
  error: string;
  wide?: boolean;
  extra?: ReactNode;
};

export function AuthCard({ headingId, title, children, error, extra, wide }: Props) {
  return (
    <main className={wide ? `${styles.page} ${styles.wide}` : styles.page}>
      <section className={styles.card} aria-labelledby={headingId}>
        <header className={styles.header}>
          <p>Miracle</p>
          <h1 id={headingId}>{title}</h1>
        </header>
        <div className={styles.content}>
          {children}
          {error && <p className={styles.error} role="alert">{error}</p>}
        </div>
      </section>
      {extra}
    </main>
  );
}

export function SessionLoading() {
  return <main className={styles.page}><p role="status">Проверяем вход…</p></main>;
}
