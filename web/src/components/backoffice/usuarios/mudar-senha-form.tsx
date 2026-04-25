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
import { mudarPropriaSenhaAction } from "@/app/(backoffice)/backoffice/configuracoes/senha/actions";
import { mudarSenhaSchema, type MudarSenha } from "@/lib/schemas/usuario";

export function MudarSenhaForm() {
  const router = useRouter();
  const [erroGeral, setErroGeral] = useState<string | null>(null);
  const form = useForm<MudarSenha>({
    resolver: zodResolver(mudarSenhaSchema),
    defaultValues: { senha_atual: "", senha_nova: "", senha_nova_confirmacao: "" },
  });

  async function onSubmit(data: MudarSenha) {
    setErroGeral(null);
    const result = await mudarPropriaSenhaAction(data.senha_atual, data.senha_nova);
    if (result.erro) {
      setErroGeral(result.erro);
      return;
    }
    toast.success("Senha alterada");
    router.push("/backoffice");
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
        <FormField
          control={form.control}
          name="senha_atual"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Senha atual</FormLabel>
              <FormControl><Input type="password" autoComplete="current-password" {...field} /></FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="senha_nova"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Nova senha (mínimo 12 caracteres)</FormLabel>
              <FormControl><Input type="password" autoComplete="new-password" {...field} /></FormControl>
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
              <FormControl><Input type="password" autoComplete="new-password" {...field} /></FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        {erroGeral && <p className="text-sm text-red-600">{erroGeral}</p>}
        <Button type="submit" disabled={form.formState.isSubmitting}>
          {form.formState.isSubmitting ? "Salvando..." : "Alterar senha"}
        </Button>
      </form>
    </Form>
  );
}
