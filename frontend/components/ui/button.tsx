import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva } from "class-variance-authority";
const styles = cva("action", {
  variants: { variant: { primary: "primary", secondary: "secondary" } },
  defaultVariants: { variant: "primary" },
});
export function Button({
  asChild = false,
  variant = "primary",
  className = "",
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  asChild?: boolean;
  variant?: "primary" | "secondary";
}) {
  const Component = asChild ? Slot : "button";
  return <Component className={styles({ variant, className })} {...props} />;
}
