import { redirect } from "next/navigation";

import { NovoUsuarioClient } from "@/components/backoffice/usuarios/novo-usuario-client";
import { auth } from "@/lib/auth";

export default async function NovoUsuarioPage() {
  const session = await auth();
  if (!session) redirect("/login");
  if (session.user.role !== "admin") redirect("/backoffice");

  return (
    <section className="max-w-xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Novo usuário</h1>
        <p className="text-sm text-muted-foreground">
          Defina nome, e-mail, senha inicial e papel. Comunique a senha ao usuário fora do sistema.
        </p>
      </div>
      <NovoUsuarioClient />
    </section>
  );
}
