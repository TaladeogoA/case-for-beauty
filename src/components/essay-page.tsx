import type { Essay } from "@/lib/essays";
import { Colophon } from "./colophon";
import styles from "./essay-page.module.css";
import { Masthead } from "./masthead";
import { PublishedDate } from "./published-date";
import { RoomLayer } from "./room/room-layer";

export function EssayPage({ essay }: { essay: Essay }) {
  const { default: Content, meta } = essay;

  return (
    <>
      <RoomLayer />
      <a href="#essay" className={styles.skip}>
        Skip to the essay
      </a>
      <Masthead />
      <main id="essay" tabIndex={-1} className={styles.page}>
        <article className={`flow ${styles.article}`}>
          <header className={styles.header}>
            <h1>{meta.title}</h1>
            <p className={styles.byline}>
              <span>{meta.byline}</span>
              <PublishedDate date={meta.date} />
            </p>
          </header>
          <Content />
          <Colophon meta={meta} />
        </article>
      </main>
    </>
  );
}
