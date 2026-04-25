import { apiFetch } from "@/lib/api-client";
import type {
  UsuarioCreate,
  UsuarioOut,
  UsuarioUpdate,
} from "@/lib/schemas/usuario";

const TAG = "usuarios";

export async function listarUsuarios(
  token: string,
  opts: { incluirInativos?: boolean; limit?: number; offset?: number } = {},
): Promise<UsuarioOut[]> {
  const params = new URLSearchParams();
  if (opts.incluirInativos) params.set("incluir_inativos", "true");
  if (opts.limit !== undefined) params.set("limit", String(opts.limit));
  if (opts.offset !== undefined) params.set("offset", String(opts.offset));
  const qs = params.toString();
  const path = `/usuarios${qs ? `?${qs}` : ""}`;
  return apiFetch<UsuarioOut[]>(path, {
    token,
    next: { tags: [TAG] },
  });
}

export async function buscarUsuario(token: string, id: string): Promise<UsuarioOut> {
  return apiFetch<UsuarioOut>(`/usuarios/${id}`, {
    token,
    next: { tags: [TAG, `${TAG}:${id}`] },
  });
}

export async function criarUsuario(
  token: string,
  payload: UsuarioCreate,
): Promise<UsuarioOut> {
  return apiFetch<UsuarioOut>("/usuarios", {
    method: "POST",
    token,
    body: payload,
  });
}

export async function atualizarUsuario(
  token: string,
  id: string,
  payload: UsuarioUpdate,
): Promise<UsuarioOut> {
  return apiFetch<UsuarioOut>(`/usuarios/${id}`, {
    method: "PATCH",
    token,
    body: payload,
  });
}

export async function desativarUsuario(token: string, id: string): Promise<UsuarioOut> {
  return apiFetch<UsuarioOut>(`/usuarios/${id}`, {
    method: "DELETE",
    token,
  });
}

export async function redefinirSenhaUsuario(
  token: string,
  id: string,
  senha_nova: string,
): Promise<void> {
  await apiFetch<void>(`/usuarios/${id}/redefinir-senha`, {
    method: "POST",
    token,
    body: { senha_nova },
  });
}

export async function mudarPropriaSenha(
  token: string,
  senha_atual: string,
  senha_nova: string,
): Promise<void> {
  await apiFetch<void>("/usuarios/me/senha", {
    method: "PATCH",
    token,
    body: { senha_atual, senha_nova },
  });
}

export const USUARIOS_TAG = TAG;
