"use client";
// client component — useRouter para redirect pós-criação e toast.

import { useRouter } from "next/navigation";
import { toast } from "sonner";

import { criarUsuarioAction } from "@/app/(authenticated)/usuarios/actions";
import { UsuarioForm } from "@/components/usuarios/usuario-form";
import type { UsuarioCreate } from "@/lib/schemas/usuario";

export function NovoUsuarioClient() {
  const router = useRouter();

  async function handleSubmit(data: UsuarioCreate): Promise<{ erro?: string }> {
    const result = await criarUsuarioAction(data);
    if (result.erro) return { erro: result.erro };
    toast.success("Usuário criado");
    router.push("/usuarios");
    return {};
  }

  return (
    <UsuarioForm
      modo="criar"
      onSubmit={handleSubmit}
      onCancel={() => router.push("/usuarios")}
    />
  );
}
