import type { Essay } from "@/lib/essays";
import styles from "./essay-page.module.css";

export function EssayPage({ essay }: { essay: Essay }) {
  const { default: Content, meta } = essay;

  return (
    <main className={styles.page}>
      <article>
        <h1 className={styles.title}>{meta.title}</h1>
        <Content />
      </article>
    </main>
  );
}
