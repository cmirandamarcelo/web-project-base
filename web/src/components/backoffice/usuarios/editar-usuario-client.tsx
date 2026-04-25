"use client";
// client component — handler de submit precisa de useRouter para refresh após update.

import { useRouter } from "next/navigation";
import { toast } from "sonner";

import { UsuarioForm } from "@/components/backoffice/usuarios/usuario-form";
import { atualizarUsuarioAction } from "@/app/(backoffice)/backoffice/usuarios/actions";
import type { UsuarioOut, UsuarioUpdate } from "@/lib/schemas/usuario";

export function EditarUsuarioClient({
  usuario,
  ehProprio,
}: {
  usuario: UsuarioOut;
  ehProprio: boolean;
}) {
  const router = useRouter();

  async function handleSubmit(data: UsuarioUpdate): Promise<{ erro?: string }> {
    const result = await atualizarUsuarioAction(usuario.id, data);
    if (result.erro) return { erro: result.erro };
    toast.success("Alterações salvas");
    router.refresh();
    return {};
  }

  return (
    <>
      {ehProprio && (
        <p className="text-xs text-muted-foreground">
          Você não pode alterar seu próprio papel ou se desativar.
        </p>
      )}
      <UsuarioForm
        modo="editar"
        initial={usuario}
        onSubmit={handleSubmit}
        onCancel={() => router.push("/backoffice/usuarios")}
      />
    </>
  );
}
