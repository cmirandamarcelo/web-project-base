# Re-exporta todos os modelos para o Alembic detectar.
# Adicione imports conforme novos modelos são criados.

from app.models.usuario import Usuario, UsuarioRole

__all__ = ["Usuario", "UsuarioRole"]
