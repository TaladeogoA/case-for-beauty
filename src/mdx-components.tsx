import type { MDXComponents } from "mdx/types";
import { Interlude } from "./components/mdx/interlude";
import { Note } from "./components/mdx/note";
import { Plate } from "./components/mdx/plate";
import { Section } from "./components/mdx/section";
import styles from "./mdx-components.module.css";

const components = {
  h2: (props) => <h2 className={styles.heading} {...props} />,
  p: (props) => <p className={styles.paragraph} {...props} />,
  a: (props) => <a className={styles.link} {...props} />,
  Interlude,
  Note,
  Plate,
  Section,
} satisfies MDXComponents;

export function useMDXComponents(): MDXComponents {
  return components;
}
