import Link from "next/link";
import { redirect } from "next/navigation";

import { auth, signOut } from "@/lib/auth";
import { Button } from "@/components/ui/button";

export default async function BackofficeLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const session = await auth();
  if (!session) redirect("/login");

  const isAdmin = session.user.role === "admin";

  return (
    <div className="min-h-screen">
      <header className="flex items-center justify-between border-b border-border px-6 py-3">
        <div className="flex items-center gap-6">
          <Link href="/backoffice" className="font-semibold">
            Kern CRM
          </Link>
          <nav className="flex items-center gap-4 text-sm">
            <Link href="/backoffice" className="hover:underline">
              Dashboard
            </Link>
            {isAdmin && (
              <Link href="/backoffice/usuarios" className="hover:underline">
                Usuários
              </Link>
            )}
            <Link
              href="/backoffice/configuracoes/senha"
              className="hover:underline"
            >
              Minha senha
            </Link>
          </nav>
        </div>
        <div className="flex items-center gap-4">
          <span className="text-sm text-muted-foreground">
            {session.user.name} · {session.user.role}
          </span>
          <form
            action={async () => {
              "use server";
              await signOut({ redirectTo: "/login" });
            }}
          >
            <Button type="submit" variant="secondary">
              Sair
            </Button>
          </form>
        </div>
      </header>
      <main className="p-6">{children}</main>
    </div>
  );
}
