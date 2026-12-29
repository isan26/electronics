// Pico colour themes offered in the theme menu; each is served as /pico/<colour>.css.
export const COLOURS = ["azure", "blue", "cyan", "green", "jade", "amber", "orange", "red", "pink", "purple", "violet", "slate"];
export const MODES = ["auto", "light", "dark"] as const;
export type Mode = (typeof MODES)[number];
