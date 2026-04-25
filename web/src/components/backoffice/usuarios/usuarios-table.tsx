"use client";
// client component — toggle ativo/inativo + filtro client-side + actions de linha.

import type { Route } from "next";
import Link from "next/link";
import { useState } from "react";
import { toast } from "sonner";

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { cn } from "@/lib/utils";
import { desativarUsuarioAction } from "@/app/(backoffice)/backoffice/usuarios/actions";
import type { UsuarioOut } from "@/lib/schemas/usuario";

type Props = {
  usuarios: UsuarioOut[];
  meId: string;
};

export function UsuariosTable({ usuarios, meId }: Props) {
  const [busca, setBusca] = useState("");
  const filtrados = usuarios.filter((u) =>
    `${u.nome} ${u.email}`.toLowerCase().includes(busca.toLowerCase()),
  );

  async function handleDesativar(id: string) {
    const result = await desativarUsuarioAction(id);
    if (result.erro) toast.error(result.erro);
    else toast.success("Usuário desativado");
  }

  return (
    <div className="space-y-4">
      <Input
        placeholder="Buscar por nome ou e-mail..."
        value={busca}
        onChange={(e) => setBusca(e.target.value)}
        className="max-w-md"
      />
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Nome</TableHead>
            <TableHead>E-mail</TableHead>
            <TableHead>Papel</TableHead>
            <TableHead>Status</TableHead>
            <TableHead className="text-right">Ações</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {filtrados.map((u) => (
            <TableRow key={u.id}>
              <TableCell>{u.nome}</TableCell>
              <TableCell>{u.email}</TableCell>
              <TableCell>
                <Badge variant={u.role === "admin" ? "default" : "secondary"}>
                  {u.role}
                </Badge>
              </TableCell>
              <TableCell>
                <Badge variant={u.ativo ? "default" : "destructive"}>
                  {u.ativo ? "Ativo" : "Inativo"}
                </Badge>
              </TableCell>
              <TableCell className="text-right">
                <div className="flex justify-end gap-2">
                  <Link
                    href={`/backoffice/usuarios/${u.id}` as Route}
                    className={cn(buttonVariants({ variant: "ghost", size: "sm" }))}
                  >
                    Editar
                  </Link>
                  {u.id !== meId && u.ativo && (
                    <AlertDialog>
                      <AlertDialogTrigger render={<Button variant="ghost" size="sm" />}>
                        Desativar
                      </AlertDialogTrigger>
                      <AlertDialogContent>
                        <AlertDialogHeader>
                          <AlertDialogTitle>Desativar usuário?</AlertDialogTitle>
                          <AlertDialogDescription>
                            {u.nome} não poderá mais fazer login até ser reativado.
                          </AlertDialogDescription>
                        </AlertDialogHeader>
                        <AlertDialogFooter>
                          <AlertDialogCancel>Cancelar</AlertDialogCancel>
                          <AlertDialogAction onClick={() => handleDesativar(u.id)}>
                            Desativar
                          </AlertDialogAction>
                        </AlertDialogFooter>
                      </AlertDialogContent>
                    </AlertDialog>
                  )}
                </div>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
      {filtrados.length === 0 && (
        <p className="text-center text-sm text-muted-foreground py-8">
          Nenhum usuário encontrado.
        </p>
      )}
    </div>
  );
}
