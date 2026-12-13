"use client";

import { useEffect } from "react";
import { useReaderStore } from "@/lib/reader-store";
import styles from "./reading-mode-button.module.css";

export function ReadingModeButton() {
  const readingMode = useReaderStore((state) => state.readingMode);
  const syncReadingMode = useReaderStore((state) => state.syncReadingMode);
  const toggleReadingMode = useReaderStore((state) => state.toggleReadingMode);

  useEffect(() => {
    syncReadingMode();
  }, [syncReadingMode]);

  return (
    <button
      type="button"
      aria-pressed={readingMode}
      className={styles.toggle}
      onClick={toggleReadingMode}
    >
      Reading mode
    </button>
  );
}
