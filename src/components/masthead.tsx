import Link from "next/link";
import styles from "./masthead.module.css";
import { ReadingModeButton } from "./reading-mode-button";

export function Masthead() {
  return (
    <header className={styles.masthead}>
      <Link href="/" className={styles.name}>
        The Case for Beauty
      </Link>
      <ReadingModeButton />
    </header>
  );
}
