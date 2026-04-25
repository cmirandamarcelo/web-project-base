import { z } from "zod";

export const usuarioRoleSchema = z.enum(["admin", "operador"]);
export type UsuarioRole = z.infer<typeof usuarioRoleSchema>;

export const usuarioOutSchema = z.object({
  id: z.string().uuid(),
  nome: z.string(),
  email: z.string().email(),
  role: usuarioRoleSchema,
  ativo: z.boolean(),
});
export type UsuarioOut = z.infer<typeof usuarioOutSchema>;

export const usuarioCreateSchema = z.object({
  nome: z.string().min(1).max(120),
  email: z.string().email().transform((s) => s.trim().toLowerCase()),
  senha: z.string().min(12).max(200),
  role: usuarioRoleSchema,
});
export type UsuarioCreate = z.infer<typeof usuarioCreateSchema>;

export const usuarioUpdateSchema = z.object({
  nome: z.string().min(1).max(120).optional(),
  email: z.string().email().transform((s) => s.trim().toLowerCase()).optional(),
  role: usuarioRoleSchema.optional(),
  ativo: z.boolean().optional(),
});
export type UsuarioUpdate = z.infer<typeof usuarioUpdateSchema>;

export const mudarSenhaSchema = z
  .object({
    senha_atual: z.string().min(1),
    senha_nova: z.string().min(12).max(200),
    senha_nova_confirmacao: z.string().min(12).max(200),
  })
  .refine((data) => data.senha_nova === data.senha_nova_confirmacao, {
    path: ["senha_nova_confirmacao"],
    message: "As senhas não coincidem",
  });
export type MudarSenha = z.infer<typeof mudarSenhaSchema>;

export const redefinirSenhaSchema = z
  .object({
    senha_nova: z.string().min(12).max(200),
    senha_nova_confirmacao: z.string().min(12).max(200),
  })
  .refine((data) => data.senha_nova === data.senha_nova_confirmacao, {
    path: ["senha_nova_confirmacao"],
    message: "As senhas não coincidem",
  });
export type RedefinirSenha = z.infer<typeof redefinirSenhaSchema>;
