import NextAuth from "next-auth";
import Credentials from "next-auth/providers/credentials";
import { z } from "zod";

import { apiFetch, ApiError } from "@/lib/api-client";

const credSchema = z.object({
  email: z.string().email(),
  senha: z.string().min(1),
});

type TokenResponse = {
  access_token: string;
  refresh_token: string;
  token_type: string;
};

type UsuarioOut = {
  id: string;
  nome: string;
  email: string;
  // Sub-projeto 1: apenas admin/operador autenticam via Credentials.
  // "responsavel" autentica em fluxo separado (sub-projeto 4).
  role: "admin" | "operador";
  ativo: boolean;
};

export const { handlers, auth, signIn, signOut } = NextAuth({
  session: { strategy: "jwt", maxAge: 60 * 60 * 8 },
  pages: { signIn: "/login" },
  providers: [
    Credentials({
      credentials: { email: {}, senha: {} },
      async authorize(raw) {
        const parsed = credSchema.safeParse(raw);
        if (!parsed.success) return null;
        try {
          const tokens = await apiFetch<TokenResponse>("/auth/login", {
            method: "POST",
            body: parsed.data,
          });
          const me = await apiFetch<UsuarioOut>("/auth/me", {
            token: tokens.access_token,
            // Always fetch fresh user data during login — never serve a cached
            // /me from a previous session that might have stale role/ativo.
            cache: "no-store",
          });
          return {
            id: me.id,
            email: me.email,
            name: me.nome,
            role: me.role,
            accessToken: tokens.access_token,
            refreshToken: tokens.refresh_token,
          };
        } catch (e) {
          if (e instanceof ApiError && e.status === 401) return null;
          throw e;
        }
      },
    }),
  ],
  callbacks: {
    async jwt({ token, user }) {
      if (user) {
        token.id = user.id;
        token.role = user.role;
        token.accessToken = user.accessToken;
        token.refreshToken = user.refreshToken;
      }
      return token;
    },
    async session({ session, token }) {
      session.user.id = token.id as string;
      session.user.role = token.role as "admin" | "operador" | "responsavel";
      session.accessToken = token.accessToken as string;
      return session;
    },
  },
});
