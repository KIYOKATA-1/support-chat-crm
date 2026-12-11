import styles from "./brand.module.scss";

export function Brand({ subtitle }: { subtitle?: string }) {
  return (
    <div className={styles.brand}>
      <span className={styles.mark} aria-hidden="true">M</span>
      <div>
        <strong>Miracle</strong>
        {subtitle && <span className={styles.subtitle}>{subtitle}</span>}
      </div>
    </div>
  );
}
