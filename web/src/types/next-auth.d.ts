import type { DefaultSession } from "next-auth";

type UserRole = "admin" | "operador" | "responsavel";

declare module "next-auth" {
  interface Session {
    user: DefaultSession["user"] & {
      id: string;
      role: UserRole;
    };
    accessToken: string;
  }

  interface User {
    id: string;
    email: string;
    name: string;
    role: UserRole;
    accessToken: string;
    refreshToken: string;
  }
}

declare module "next-auth/jwt" {
  interface JWT {
    id: string;
    role: UserRole;
    accessToken: string;
    refreshToken: string;
  }
}
