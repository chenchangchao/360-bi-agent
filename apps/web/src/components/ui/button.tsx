import type { ComponentProps } from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex shrink-0 items-center justify-center gap-2 rounded-lg text-sm font-medium transition-colors disabled:opacity-50 disabled:pointer-events-none [&_svg]:size-4",
  {
    variants: {
      variant: {
        default: "bg-blue-600 text-white hover:bg-blue-700",
        outline: "border border-[var(--line)] bg-[var(--panel)] hover:bg-[var(--hover)]",
        ghost: "hover:bg-[var(--hover)]",
      },
      size: { default: "h-9 px-3.5", icon: "size-9", sm: "h-8 px-3" },
    },
    defaultVariants: { variant: "default", size: "default" },
  },
);
export function Button({
  variant,
  size,
  asChild,
  className,
  ...props
}: ComponentProps<"button"> & VariantProps<typeof buttonVariants> & { asChild?: boolean }) {
  const Tag = asChild ? Slot : "button";
  return (
    <Tag data-slot="button" className={cn(buttonVariants({ variant, size, className }))} {...props} />
  );
}
