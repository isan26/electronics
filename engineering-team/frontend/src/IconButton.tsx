import type { ButtonHTMLAttributes, ReactNode } from "react";

// A small square icon button. `label` is both its accessible name and its tooltip (Pico's
// data-tooltip, shown on hover and keyboard focus).
export default function IconButton({ label, children, className, ...rest }:
  { label: string; children: ReactNode } & ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button type="button" aria-label={label} data-tooltip={label} data-placement="bottom"
      className={`icon-button${className ? ` ${className}` : ""}`} {...rest}>
      {children}
    </button>
  );
}
