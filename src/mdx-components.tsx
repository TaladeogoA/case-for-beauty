import type { MDXComponents } from "mdx/types";
import styles from "./mdx-components.module.css";

const components = {
  h2: (props) => <h2 className={styles.heading} {...props} />,
  p: (props) => <p className={styles.paragraph} {...props} />,
  a: (props) => <a className={styles.link} {...props} />,
} satisfies MDXComponents;

export function useMDXComponents(): MDXComponents {
  return components;
}
