import type { EssayMeta } from "@/lib/essays";
import styles from "./colophon.module.css";
import { PublishedDate } from "./published-date";

export function Colophon({ meta }: { meta: EssayMeta }) {
  return (
    <footer className={styles.colophon}>
      <h2 className={styles.title}>Colophon</h2>
      <dl className={styles.details}>
        <div>
          <dt>Author</dt>
          <dd>{meta.byline}</dd>
        </div>
        <div>
          <dt>Published</dt>
          <dd>
            <PublishedDate date={meta.date} />
          </dd>
        </div>
        {meta.credits.map((credit) => (
          <div key={`${credit.role}-${credit.name}`}>
            <dt>{credit.role}</dt>
            <dd>{credit.name}</dd>
          </div>
        ))}
      </dl>
      {meta.references.length > 0 && (
        <>
          <h3 className={styles.subtitle}>References</h3>
          <ol className={styles.references}>
            {meta.references.map((reference) => (
              <li key={reference.text}>
                {reference.href ? (
                  <a href={reference.href}>{reference.text}</a>
                ) : (
                  reference.text
                )}
              </li>
            ))}
          </ol>
        </>
      )}
    </footer>
  );
}
