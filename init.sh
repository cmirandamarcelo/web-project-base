#!/usr/bin/env bash
set -euo pipefail

# Web Project Base — init script
# Renames all "myapp" / "My App" placeholders to your project name.
# Run once after cloning the template. Deletes itself when done.

echo "=== Web Project Base — Setup ==="
echo ""

# Get project name
read -rp "Nome do projeto (kebab-case, ex: meu-crm): " PROJECT_SLUG

# Validate: must be lowercase kebab-case
if [[ ! "$PROJECT_SLUG" =~ ^[a-z][a-z0-9-]*$ ]]; then
  echo "Erro: use apenas letras minusculas, numeros e hifens (ex: meu-crm)"
  exit 1
fi

# Derive variants
DB_NAME="${PROJECT_SLUG//-/_}"
DB_USER="${DB_NAME}"
PROJECT_TITLE=$(echo "$PROJECT_SLUG" | sed 's/-/ /g' | awk '{for(i=1;i<=NF;i++) $i=toupper(substr($i,1,1)) tolower(substr($i,2))}1')

echo ""
echo "Slug:    $PROJECT_SLUG"
echo "Title:   $PROJECT_TITLE"
echo "DB name: $DB_NAME"
echo "DB user: $DB_USER"
echo ""
read -rp "Confirma? (s/n): " CONFIRM
if [[ "$CONFIRM" != "s" && "$CONFIRM" != "S" ]]; then
  echo "Cancelado."
  exit 0
fi

echo ""
echo "Aplicando..."

# Files to process
FILES=(
  "docker-compose.yml"
  ".env.example"
  "Makefile"
  "CLAUDE.md"
  "README.md"
  "api/pyproject.toml"
  "api/app/main.py"
  "api/scripts/seed.py"
  "web/package.json"
  "web/src/app/layout.tsx"
  "web/src/app/(backoffice)/layout.tsx"
  "web/src/app/(backoffice)/backoffice/page.tsx"
)

# macOS / Linux sed compatibility
sedi() {
  if [[ "$OSTYPE" == "darwin"* ]]; then
    sed -i '' "$@"
  else
    sed -i "$@"
  fi
}

for f in "${FILES[@]}"; do
  if [[ -f "$f" ]]; then
    # Order matters: specific patterns first, then generic
    sedi "s/myapp-api/${PROJECT_SLUG}-api/g" "$f"
    sedi "s/myapp-web/${PROJECT_SLUG}-web/g" "$f"
    sedi "s/myapp_pg_data/${DB_NAME}_pg_data/g" "$f"
    sedi "s|myapp:myapp@|${DB_USER}:${DB_USER}@|g" "$f"
    sedi "s/myapp:myapp/${DB_USER}:${DB_USER}/g" "$f"
    sedi "s|admin@myapp\.local|admin@${PROJECT_SLUG}.local|g" "$f"
    sedi "s/POSTGRES_USER: myapp/POSTGRES_USER: ${DB_USER}/g" "$f"
    sedi "s/POSTGRES_PASSWORD: myapp/POSTGRES_PASSWORD: ${DB_USER}/g" "$f"
    sedi "s/POSTGRES_DB: myapp/POSTGRES_DB: ${DB_NAME}/g" "$f"
    sedi "s/-U myapp/-U ${DB_USER}/g" "$f"
    sedi "s/-d myapp/-d ${DB_NAME}/g" "$f"
    # Title replacement (specific patterns first)
    sedi "s/My App API/${PROJECT_TITLE} API/g" "$f"
    sedi "s/My App/${PROJECT_TITLE}/g" "$f"
    # Generic myapp (db name in remaining contexts)
    sedi "s/myapp/${DB_NAME}/g" "$f"
  fi
done

# Remove template instructions from README
sedi '/<!-- TEMPLATE INSTRUCTIONS/,/<!-- END TEMPLATE INSTRUCTIONS -->/d' README.md

# Clean up
rm -f init.sh
echo ""
echo "Pronto! Projeto '$PROJECT_SLUG' configurado."
echo ""
echo "Proximos passos:"
echo "  make setup"
echo "  cp .env.example .env"
echo "  # Copie .env para api/.env e web/.env.local"
echo "  make db-up && make db-reset"
echo "  make dev-api  # porta 8000"
echo "  make dev-web  # porta 3000"
