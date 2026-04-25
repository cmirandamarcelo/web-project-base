"use client";
// client component — react-hook-form + zodResolver + estado de submit.

import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { useState } from "react";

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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  usuarioCreateSchema,
  usuarioUpdateSchema,
  type UsuarioCreate,
  type UsuarioOut,
  type UsuarioUpdate,
} from "@/lib/schemas/usuario";

type CreateMode = {
  modo: "criar";
  initial?: undefined;
  onSubmit: (data: UsuarioCreate) => Promise<{ erro?: string }>;
};

type EditMode = {
  modo: "editar";
  initial: UsuarioOut;
  onSubmit: (data: UsuarioUpdate) => Promise<{ erro?: string }>;
};

type Props = (CreateMode | EditMode) & { onCancel?: () => void };

export function UsuarioForm(props: Props) {
  const [erroGeral, setErroGeral] = useState<string | null>(null);

  if (props.modo === "criar") {
    return <CreateForm {...props} erroGeral={erroGeral} setErroGeral={setErroGeral} />;
  }
  return <EditForm {...props} erroGeral={erroGeral} setErroGeral={setErroGeral} />;
}

function CreateForm({
  onSubmit,
  onCancel,
  erroGeral,
  setErroGeral,
}: CreateMode & {
  onCancel?: () => void;
  erroGeral: string | null;
  setErroGeral: (e: string | null) => void;
}) {
  const form = useForm<UsuarioCreate>({
    resolver: zodResolver(usuarioCreateSchema),
    defaultValues: { nome: "", email: "", senha: "", role: "operador" },
  });

  async function handleSubmit(data: UsuarioCreate) {
    setErroGeral(null);
    const result = await onSubmit(data);
    if (result.erro) setErroGeral(result.erro);
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-4">
        <FormField
          control={form.control}
          name="nome"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Nome</FormLabel>
              <FormControl><Input {...field} /></FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="email"
          render={({ field }) => (
            <FormItem>
              <FormLabel>E-mail</FormLabel>
              <FormControl><Input type="email" {...field} /></FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="senha"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Senha (mínimo 12 caracteres)</FormLabel>
              <FormControl><Input type="password" {...field} /></FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="role"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Papel</FormLabel>
              <Select onValueChange={field.onChange} value={field.value}>
                <FormControl>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                </FormControl>
                <SelectContent>
                  <SelectItem value="operador">Operador</SelectItem>
                  <SelectItem value="admin">Admin</SelectItem>
                </SelectContent>
              </Select>
              <FormMessage />
            </FormItem>
          )}
        />
        {erroGeral && <p className="text-sm text-red-600">{erroGeral}</p>}
        <div className="flex gap-2">
          <Button type="submit" disabled={form.formState.isSubmitting}>
            {form.formState.isSubmitting ? "Criando..." : "Criar"}
          </Button>
          {onCancel && (
            <Button type="button" variant="secondary" onClick={onCancel}>
              Cancelar
            </Button>
          )}
        </div>
      </form>
    </Form>
  );
}

function EditForm({
  initial,
  onSubmit,
  onCancel,
  erroGeral,
  setErroGeral,
}: EditMode & {
  onCancel?: () => void;
  erroGeral: string | null;
  setErroGeral: (e: string | null) => void;
}) {
  const form = useForm<UsuarioUpdate>({
    resolver: zodResolver(usuarioUpdateSchema),
    defaultValues: {
      nome: initial.nome,
      email: initial.email,
      role: initial.role,
      ativo: initial.ativo,
    },
  });

  async function handleSubmit(data: UsuarioUpdate) {
    setErroGeral(null);
    const result = await onSubmit(data);
    if (result.erro) setErroGeral(result.erro);
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-4">
        <FormField
          control={form.control}
          name="nome"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Nome</FormLabel>
              <FormControl>
                <Input value={field.value ?? ""} onChange={field.onChange} onBlur={field.onBlur} name={field.name} ref={field.ref} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="email"
          render={({ field }) => (
            <FormItem>
              <FormLabel>E-mail</FormLabel>
              <FormControl>
                <Input type="email" value={field.value ?? ""} onChange={field.onChange} onBlur={field.onBlur} name={field.name} ref={field.ref} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />
        <FormField
          control={form.control}
          name="role"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Papel</FormLabel>
              <Select onValueChange={field.onChange} value={field.value ?? "operador"}>
                <FormControl>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                </FormControl>
                <SelectContent>
                  <SelectItem value="operador">Operador</SelectItem>
                  <SelectItem value="admin">Admin</SelectItem>
                </SelectContent>
              </Select>
              <FormMessage />
            </FormItem>
          )}
        />
        {erroGeral && <p className="text-sm text-red-600">{erroGeral}</p>}
        <div className="flex gap-2">
          <Button type="submit" disabled={form.formState.isSubmitting}>
            {form.formState.isSubmitting ? "Salvando..." : "Salvar"}
          </Button>
          {onCancel && (
            <Button type="button" variant="secondary" onClick={onCancel}>
              Cancelar
            </Button>
          )}
        </div>
      </form>
    </Form>
  );
}
