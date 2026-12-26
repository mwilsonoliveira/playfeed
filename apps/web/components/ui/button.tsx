import type { ButtonHTMLAttributes } from "react";
import { cn } from "@/lib/utils";

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "outline" | "ghost";
};
export function Button({ className, variant = "primary", type = "button", ...props }: ButtonProps) {
  return <button type={type} className={cn(
    "inline-flex items-center justify-center gap-2 rounded-md px-4 py-2.5 text-sm font-semibold transition-colors focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-lime-300 disabled:cursor-not-allowed disabled:opacity-50",
    variant === "primary" && "bg-lime-300 text-neutral-950 hover:bg-lime-200",
    variant === "outline" && "border border-white/15 text-zinc-200 hover:bg-white/10",
    variant === "ghost" && "text-zinc-400 hover:bg-white/10 hover:text-white",
    className
  )} {...props} />;
}
