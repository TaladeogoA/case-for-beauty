import Link from "next/link";
import styles from "./masthead.module.css";

export function Masthead() {
  return (
    <header className={styles.masthead}>
      <Link href="/" className={styles.name}>
        The Case for Beauty
      </Link>
      <button type="button" aria-pressed="false" className={styles.toggle}>
        Reading mode
      </button>
    </header>
  );
}
