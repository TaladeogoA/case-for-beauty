import Image, { type StaticImageData } from "next/image";
import styles from "./plate.module.css";

type PlateProps = {
  src: StaticImageData;
  alt: string;
  caption?: string;
};

export function Plate({ src, alt, caption }: PlateProps) {
  return (
    <figure className={`flow bleed ${styles.plate}`}>
      <Image src={src} alt={alt} sizes="100vw" className={`bleed ${styles.image}`} />
      {caption && <figcaption className={styles.caption}>{caption}</figcaption>}
    </figure>
  );
}
