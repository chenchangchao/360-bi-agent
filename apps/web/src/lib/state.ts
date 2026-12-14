import { create } from "zustand";
type Prefs = { dark: boolean; en: boolean; toggle: (key: "dark" | "en") => void };
export const usePrefs = create<Prefs>((set) => ({
  dark: false,
  en: false,
  toggle: (key) =>
    set((s) => {
      localStorage.setItem(`bi-${key}`, String(!s[key]));
      return { ...s, [key]: !s[key] };
    }),
}));
