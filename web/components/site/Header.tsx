import Link from "next/link";
import { Button } from "@/components/ui/button";

interface HeaderProps {
  variant?: "transparent" | "solid";
  logoOnly?: boolean;
}

export default function Header({ variant = "transparent", logoOnly = false }: HeaderProps) {
  const bg = variant === "solid" ? "bg-background/90 backdrop-blur" : "bg-transparent";
  return (
    <header className={`sticky top-0 z-40 ${bg} border-b border-transparent`}>
      <div
        className={`mx-auto flex h-20 max-w-[1400px] items-center px-8 ${
          logoOnly ? "justify-start" : "justify-between"
        }`}
      >
        <Link href="/" className="flex items-baseline gap-1">
          <span className="text-xl font-medium tracking-tight">Truth</span>
          <span className="font-mono text-[10px] text-muted-foreground">™</span>
        </Link>
        {!logoOnly && (
          <>
            <nav className="hidden items-center gap-10 md:flex">
              <a href="#features" className="text-sm text-foreground/80 hover:text-foreground">Features</a>
              <a href="#how" className="text-sm text-foreground/80 hover:text-foreground">How it works</a>
              <a href="#memo" className="text-sm text-foreground/80 hover:text-foreground">Memo</a>
              <a href="#pricing" className="text-sm text-foreground/80 hover:text-foreground">Pricing</a>
            </nav>
            <div className="flex items-center gap-4">
              <a href="#sign-in" className="hidden text-sm text-foreground/80 hover:text-foreground md:inline">Sign in</a>
              <Button asChild size="sm">
                <Link href="/analyze">Start analyzing</Link>
              </Button>
            </div>
          </>
        )}
      </div>
    </header>
  );
}
