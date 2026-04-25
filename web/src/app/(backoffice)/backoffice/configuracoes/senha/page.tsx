import { redirect } from "next/navigation";

import { MudarSenhaForm } from "@/components/backoffice/usuarios/mudar-senha-form";
import { auth } from "@/lib/auth";

export default async function MudarSenhaPage() {
  const session = await auth();
  if (!session) redirect("/login");

  return (
    <section className="max-w-xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Alterar minha senha</h1>
        <p className="text-sm text-muted-foreground">
          Para sua segurança, confirme a senha atual antes de definir uma nova.
        </p>
      </div>
      <MudarSenhaForm />
    </section>
  );
}
