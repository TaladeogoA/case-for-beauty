import { create } from "zustand";
import { applyReadingMode, isReadingModeApplied } from "./reading-mode";

type ReaderState = {
  readingMode: boolean;
  syncReadingMode: () => void;
  toggleReadingMode: () => void;
};

export const useReaderStore = create<ReaderState>()((set, get) => ({
  readingMode: false,
  syncReadingMode: () => set({ readingMode: isReadingModeApplied() }),
  toggleReadingMode: () => {
    const readingMode = !get().readingMode;
    applyReadingMode(readingMode);
    set({ readingMode });
  },
}));
