"use server";

import { redirect } from "next/navigation";
import { z } from "zod";

import { ApiError } from "@/lib/api-client";
import { mudarPropriaSenha } from "@/lib/api/usuarios";
import { auth } from "@/lib/auth";

const senhaAtualSchema = z.string().min(1).max(200);
const senhaNovaSchema = z.string().min(12).max(200);

export async function mudarPropriaSenhaAction(
  senha_atual: string,
  senha_nova: string,
): Promise<{ erro?: string }> {
  const session = await auth();
  if (!session) redirect("/login");
  // Server-side validation as defense-in-depth — backend also validates
  if (!senhaAtualSchema.safeParse(senha_atual).success) {
    return { erro: "Dados inválidos" };
  }
  if (!senhaNovaSchema.safeParse(senha_nova).success) {
    return { erro: "Nova senha inválida (mínimo 12 caracteres)" };
  }
  try {
    await mudarPropriaSenha(session.accessToken, senha_atual, senha_nova);
    return {};
  } catch (e) {
    if (e instanceof ApiError && e.status === 400) {
      return { erro: "Senha atual incorreta" };
    }
    return { erro: "Erro ao alterar senha" };
  }
}
