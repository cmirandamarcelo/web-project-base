import type { Route } from "next";
import { notFound, redirect } from "next/navigation";

import { RedefinirSenhaForm } from "@/components/backoffice/usuarios/redefinir-senha-form";
import { ApiError } from "@/lib/api-client";
import { buscarUsuario } from "@/lib/api/usuarios";
import { auth } from "@/lib/auth";

export default async function RedefinirSenhaPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const session = await auth();
  if (!session) redirect("/login");
  if (session.user.role !== "admin") redirect("/backoffice");

  const { id } = await params;
  if (id === session.user.id) redirect(`/backoffice/configuracoes/senha` as Route);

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
        <h1 className="text-2xl font-semibold">Redefinir senha</h1>
        <p className="text-sm text-muted-foreground">
          Definindo nova senha para <strong>{usuario.nome}</strong>. Comunique a senha ao usuário fora do sistema.
        </p>
      </div>
      <RedefinirSenhaForm usuarioId={usuario.id} usuarioNome={usuario.nome} />
    </section>
  );
}
