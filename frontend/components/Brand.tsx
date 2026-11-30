import Link from "next/link";
import { Activity } from "lucide-react";

export function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <Link href="/" className="brand" aria-label="SentinelFlow home">
      <span className="brand-mark"><Activity size={18} strokeWidth={2.2} /></span>
      {!compact && <span className="brand-name">sentinel<span>flow</span></span>}
    </Link>
  );
}
