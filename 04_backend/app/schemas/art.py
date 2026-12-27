"""Dados lidos de uma ART em PDF (`POST /api/v1/contratos/ler-art`)."""
from pydantic import BaseModel


class ArtLida(BaseModel):
    """Campos encontrados no PDF; ausentes ficam `None`. É sugestão: o usuário confere antes de salvar."""

    numero_art: str | None = None
    profissional_nome: str | None = None
    titulo_profissional: str | None = None
    rnp: str | None = None
    registro_crea: str | None = None
    contratante_nome: str | None = None
    contratante_cpf_cnpj: str | None = None
    endereco_obra: str | None = None
    data_inicio: str | None = None
    previsao_termino: str | None = None
