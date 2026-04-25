"use server";

import { revalidateTag } from "next/cache";
import { redirect } from "next/navigation";
import { z } from "zod";

import { auth } from "@/lib/auth";
import { ApiError } from "@/lib/api-client";
import {
  USUARIOS_TAG,
  atualizarUsuario,
  criarUsuario,
  desativarUsuario,
  redefinirSenhaUsuario,
} from "@/lib/api/usuarios";
import {
  usuarioCreateSchema,
  usuarioUpdateSchema,
} from "@/lib/schemas/usuario";

const idSchema = z.string().uuid();
// Inline senha validation — redefinirSenhaSchema has a .refine() that makes
// .shape inaccessible at the top level; reuse the same constraints directly.
const senhaNovaSchema = z.string().min(12).max(200);

async function requireAdminToken(): Promise<string> {
  const session = await auth();
  if (!session) redirect("/login");
  if (session.user.role !== "admin") {
    throw new Error("Acesso restrito a administradores");
  }
  return session.accessToken;
}

export async function criarUsuarioAction(
  raw: unknown,
): Promise<{ erro?: string; id?: string }> {
  const token = await requireAdminToken();
  const parsed = usuarioCreateSchema.safeParse(raw);
  if (!parsed.success) return { erro: "Dados inválidos" };
  try {
    const created = await criarUsuario(token, parsed.data);
    revalidateTag(USUARIOS_TAG);
    return { id: created.id };
  } catch (e) {
    if (e instanceof ApiError && e.status === 409) {
      return { erro: "E-mail já cadastrado" };
    }
    return { erro: "Erro ao criar usuário" };
  }
}

export async function atualizarUsuarioAction(
  id: string,
  raw: unknown,
): Promise<{ erro?: string }> {
  const token = await requireAdminToken();
  if (!idSchema.safeParse(id).success) return { erro: "ID inválido" };
  const parsed = usuarioUpdateSchema.safeParse(raw);
  if (!parsed.success) return { erro: "Dados inválidos" };
  try {
    await atualizarUsuario(token, id, parsed.data);
    revalidateTag(USUARIOS_TAG);
    return {};
  } catch (e) {
    if (e instanceof ApiError) {
      if (e.status === 409) return { erro: "E-mail já cadastrado" };
      if (e.status === 400) return { erro: "Operação não permitida sobre o próprio usuário" };
      if (e.status === 404) return { erro: "Usuário não encontrado" };
    }
    return { erro: "Erro ao salvar" };
  }
}

export async function desativarUsuarioAction(
  id: string,
): Promise<{ erro?: string }> {
  const token = await requireAdminToken();
  if (!idSchema.safeParse(id).success) return { erro: "ID inválido" };
  try {
    await desativarUsuario(token, id);
    revalidateTag(USUARIOS_TAG);
    return {};
  } catch (e) {
    if (e instanceof ApiError && e.status === 400) {
      return { erro: "Você não pode desativar a si mesmo" };
    }
    return { erro: "Erro ao desativar" };
  }
}

export async function redefinirSenhaAction(
  id: string,
  senha_nova: string,
): Promise<{ erro?: string }> {
  const token = await requireAdminToken();
  if (!idSchema.safeParse(id).success) return { erro: "ID inválido" };
  if (!senhaNovaSchema.safeParse(senha_nova).success) {
    return { erro: "Senha inválida (mínimo 12 caracteres)" };
  }
  try {
    await redefinirSenhaUsuario(token, id, senha_nova);
    // Não invalida cache — UsuarioOut não expõe campos relacionados a senha
    return {};
  } catch (e) {
    if (e instanceof ApiError && e.status === 400) {
      return { erro: "Operação não permitida" };
    }
    return { erro: "Erro ao redefinir senha" };
  }
}
