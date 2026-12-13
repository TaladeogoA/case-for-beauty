import styles from "./interlude.module.css";

type InterludeProps = {
  kind: "light";
  caption: string;
  description: string;
};

export function Interlude({ kind, caption, description }: InterludeProps) {
  return (
    <figure className={`flow bleed ${styles.interlude}`} data-interlude={kind}>
      <p className="visually-hidden">{description}</p>
      <figcaption className={styles.caption}>{caption}</figcaption>
    </figure>
  );
}
