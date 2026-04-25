import type { Route } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";

import { buttonVariants } from "@/components/ui/button";
import { UsuariosTable } from "@/components/backoffice/usuarios/usuarios-table";
import { listarUsuarios } from "@/lib/api/usuarios";
import { auth } from "@/lib/auth";
import { cn } from "@/lib/utils";

type SearchParams = Promise<{ inativos?: string }>;

export default async function UsuariosPage({
  searchParams,
}: {
  searchParams: SearchParams;
}) {
  const session = await auth();
  if (!session) redirect("/login");
  if (session.user.role !== "admin") redirect("/backoffice");

  const params = await searchParams;
  const incluirInativos = params.inativos === "true";

  const usuarios = await listarUsuarios(session.accessToken, {
    incluirInativos,
    limit: 200,
  });

  return (
    <section className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Usuários</h1>
          <p className="text-sm text-muted-foreground">
            Administre operadores e administradores do sistema.
          </p>
        </div>
        <div className="flex gap-2">
          <Link
            href={
              incluirInativos
                ? "/backoffice/usuarios"
                : "/backoffice/usuarios?inativos=true"
            }
            className={cn(buttonVariants({ variant: "secondary" }))}
          >
            {incluirInativos ? "Ocultar inativos" : "Mostrar inativos"}
          </Link>
          <Link
            href={"/backoffice/usuarios/novo" as Route}
            className={cn(buttonVariants({}))}
          >
            Novo usuário
          </Link>
        </div>
      </div>
      <UsuariosTable usuarios={usuarios} meId={session.user.id} />
    </section>
  );
}
