"use client";
// client component — precisa de useState para controle do form e signIn().
// useSearchParams() requer Suspense; o componente interno é envolvido abaixo.

import { Suspense, useState, type FormEvent } from "react";
import { signIn } from "next-auth/react";
import { useSearchParams } from "next/navigation";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

function LoginForm() {
  const params = useSearchParams();
  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const [carregando, setCarregando] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setErro(null);
    setCarregando(true);
    const res = await signIn("credentials", { email, senha, redirect: false });
    setCarregando(false);
    if (res?.error) {
      setErro("Credenciais inválidas.");
      return;
    }
    // Use window.location.assign so typed-routes doesn't constrain the runtime path.
    // callbackUrl from NextAuth is always an internal path.
    const callback = params.get("callbackUrl") ?? "/backoffice";
    window.location.assign(callback);
  }

  return (
    <form
      onSubmit={onSubmit}
      className="w-full max-w-sm space-y-4 rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] p-6"
    >
      <h1 className="text-xl font-semibold">Entrar</h1>
      <div>
        <Label htmlFor="email" className="font-medium">E-mail</Label>
        <Input
          id="email"
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
          autoComplete="email"
          placeholder="seu@email.com"
          className="mt-2"
        />
      </div>
      <div>
        <Label htmlFor="senha" className="font-medium">Senha</Label>
        <Input
          id="senha"
          type="password"
          value={senha}
          onChange={(e) => setSenha(e.target.value)}
          required
          autoComplete="current-password"
          className="mt-2"
        />
      </div>
      {erro && <p className="text-sm text-red-600 dark:text-red-500">{erro}</p>}
      <Button type="submit" disabled={carregando} className="w-full">
        {carregando ? "Entrando..." : "Entrar"}
      </Button>
    </form>
  );
}

export default function LoginPage() {
  return (
    <main className="flex min-h-screen items-center justify-center p-6">
      <Suspense>
        <LoginForm />
      </Suspense>
    </main>
  );
}
