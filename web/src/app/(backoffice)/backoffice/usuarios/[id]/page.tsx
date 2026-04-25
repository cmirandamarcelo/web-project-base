import type { Route } from "next";
import Link from "next/link";
import { notFound, redirect } from "next/navigation";

import { buttonVariants } from "@/components/ui/button";
import { EditarUsuarioClient } from "@/components/backoffice/usuarios/editar-usuario-client";
import { ApiError } from "@/lib/api-client";
import { buscarUsuario } from "@/lib/api/usuarios";
import { auth } from "@/lib/auth";
import { cn } from "@/lib/utils";

export default async function DetalheUsuarioPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const session = await auth();
  if (!session) redirect("/login");
  if (session.user.role !== "admin") redirect("/backoffice");

  const { id } = await params;
  let usuario;
  try {
    usuario = await buscarUsuario(session.accessToken, id);
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) notFound();
    throw e;
  }

  return (
    <section className="max-w-xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">{usuario.nome}</h1>
        <p className="text-sm text-muted-foreground">{usuario.email}</p>
      </div>
      <EditarUsuarioClient usuario={usuario} ehProprio={usuario.id === session.user.id} />
      <div className="border-t pt-4">
        <Link
          href={`/backoffice/usuarios/${usuario.id}/redefinir-senha` as Route}
          className={cn(buttonVariants({ variant: "secondary" }))}
        >
          Redefinir senha
        </Link>
      </div>
    </section>
  );
}
