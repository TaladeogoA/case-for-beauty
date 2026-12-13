import type { ReactNode } from "react";
import styles from "./note.module.css";

export function Note({ children }: { children: ReactNode }) {
  return (
    <span className={styles.note}>
      <span className={styles.marker} aria-hidden="true" />
      <span role="note" className={styles.body}>
        <span className={styles.bracket}> (</span>
        {children}
        <span className={styles.bracket}>)</span>
      </span>
    </span>
  );
}
