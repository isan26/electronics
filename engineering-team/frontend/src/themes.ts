// Light/dark choice offered in the theme menu; "auto" follows the system preference.
export const MODES = ["auto", "light", "dark"] as const;
export type Mode = (typeof MODES)[number];
