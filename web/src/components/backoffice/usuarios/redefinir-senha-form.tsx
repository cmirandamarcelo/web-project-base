"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import { redefinirSenhaAction } from "@/app/(backoffice)/backoffice/usuarios/actions";
import { redefinirSenhaSchema, type RedefinirSenha } from "@/lib/schemas/usuario";

export function RedefinirSenhaForm({ usuarioId, usuarioNome }: { usuarioId: string; usuarioNome: string }) {
  const router = useRouter();
  const [erroGeral, setErroGeral] = useState<string | null>(null);
  const form = useForm<RedefinirSenha>({
    resolver: zodResolver(redefinirSenhaSchema),
    defaultValues: { senha_nova: "", senha_nova_confirmacao: "" },
  });

  async function onSubmit(data: RedefinirSenha) {
    setErroGeral(null);
    const result = await redefinirSenhaAction(usuarioId, data.senha_nova);
    if (result.erro) {
      setErroGeral(result.erro);
      return;
    }
    toast.success(`Senha redefinida para ${usuarioNome}`);
    router.push(`/backoffice/usuarios/${usuarioId}`);
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
        <FormField
          control={form.control}
          name="senha_nova"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Nova senha (mínimo 12 caracteres)</FormLabel>
              <FormControl><Input type="password" {...field} /></FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="senha_nova_confirmacao"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Confirme a nova senha</FormLabel>
              <FormControl><Input type="password" {...field} /></FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        {erroGeral && <p className="text-sm text-red-600">{erroGeral}</p>}
        <div className="flex gap-2">
          <Button type="submit" disabled={form.formState.isSubmitting}>
            {form.formState.isSubmitting ? "Salvando..." : "Redefinir senha"}
          </Button>
          <Button
            type="button"
            variant="secondary"
            onClick={() => router.push(`/backoffice/usuarios/${usuarioId}`)}
          >
            Cancelar
          </Button>
        </div>
      </form>
    </Form>
  );
}
