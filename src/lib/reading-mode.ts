const storageKey = "reading-mode";
const attribute = "data-reading-mode";

export const readingModeScript = `try{if(localStorage.getItem("${storageKey}")==="on")document.documentElement.setAttribute("${attribute}","")}catch(e){}`;

export function isReadingModeApplied() {
  return document.documentElement.hasAttribute(attribute);
}

export function applyReadingMode(on: boolean) {
  document.documentElement.toggleAttribute(attribute, on);

  try {
    if (on) {
      localStorage.setItem(storageKey, "on");
    } else {
      localStorage.removeItem(storageKey);
    }
  } catch {
    return;
  }
}
