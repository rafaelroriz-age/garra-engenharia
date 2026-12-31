"""Configurações da aplicação, carregadas de variáveis de ambiente / `.env`.

Ver DEC-05 (`00_docs/projeto/decisoes.md`) e Seção 7 de `00_docs/arquitetura.md`.
Em desenvolvimento local (fora de Docker), copie `04_backend/.env.example` para
`04_backend/.env`. Ao rodar via `docker compose` (05_infra/), as variáveis são
injetadas diretamente pelo serviço `backend` e este arquivo `.env` não é necessário.
"""
import os
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Senha usada pelo `seed_admin` só em desenvolvimento/teste, quando ADMIN_SENHA não é definida.
SENHA_ADMIN_PADRAO_DEV = "Admin@Garra123"
# Origem do front publicado (GitHub Pages, DEC-59): sempre liberada no CORS quando no Render.
ORIGEM_FRONT_PRODUCAO = "https://rafaelroriz-age.github.io"


class Settings(BaseSettings):
    """Configurações da aplicação lidas do ambiente (case-insensitive)."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- Aplicação -----------------------------------------------------------
    app_name: str = "Sistema de Automação de Relatórios Prediais"
    environment: str = "development"
    backend_cors_origins: str = "http://localhost:3000"
    # Para plataformas sem Pre-Deploy Command (Render, runtime nativo): aplica
    # `alembic upgrade head` no boot. Ver `app/core/migrations.py`.
    run_migrations_on_startup: bool = False
    # Go-live (T110, DEC-59): roda os seeds idempotentes (gabarito + admin) no boot, depois das
    # migrations. Ver `app/core/bootstrap.py`. O admin só é criado se ADMIN_SENHA estiver definida.
    seed_on_startup: bool = False
    admin_email: str = "admin@garra-engenharia.com.br"
    admin_nome: str = "Administrador"
    admin_senha: SecretStr | None = None

    # --- PostgreSQL (DEC-07) ---------------------------------------------------
    postgres_user: str = "garra"
    postgres_password: str = ""
    postgres_db: str = "garra_engenharia"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    # TLS no Postgres gerenciado (Neon, DEC-58): acrescenta `?ssl=require` (parametro do asyncpg)
    # a `database_url`. Falso no Postgres local/Docker. Alembic e o boot usam a mesma URL.
    postgres_ssl: bool = False

    # --- MinIO (DEC-02) ---------------------------------------------------------
    minio_root_user: str = ""
    minio_root_password: str = ""
    minio_bucket_name: str = "relatorios-prediais"
    minio_host: str = "localhost"
    minio_api_port: int = 9000
    minio_use_ssl: bool = False
    # Provedor S3 gerenciado (Cloudflare R2, Backblaze B2, Supabase Storage, AWS): URL completa
    # do endpoint, com esquema e caminho se houver. Preenchida, substitui host/porta/SSL acima.
    minio_endpoint: str = ""
    # Endereço do storage visto pelo navegador, usado só nas URLs pré-assinadas. Vazio = o mesmo do
    # servidor. Necessário quando a API fala com o storage por um nome interno (compose: "minio").
    minio_public_endpoint: str = ""
    # Região da assinatura SigV4: "us-east-1" no MinIO e no R2 ("auto" também vale no R2);
    # a do bucket no B2 (ex.: "us-east-005") e no Supabase (ex.: "sa-east-1").
    minio_region: str = "us-east-1"

    # --- Storage (DEC-57): s3 (MinIO/AWS) ou disco local --------------------------
    storage_provedor: Literal["s3", "local"] = "s3"
    storage_local_dir: str = "../05_infra/local/storage"
    # URL pública do backend (ex.: túnel). Vazio = deriva do request (X-Forwarded-*) ou relativa.
    public_base_url: str = ""

    # --- Laudos ----------------------------------------------------------------------
    # Lado maior (px) das fotos no DOCX das vistorias Cautelar e Residencial (DEC-70). 640 dá
    # ~100 dpi em 160 mm; 1260 dá 200 dpi, com arquivo maior. LTIP e RFIP não usam este valor.
    docx_foto_max_lado_vistorias: int = Field(default=640, ge=320, le=2000)
    # Emissões geradas ao mesmo tempo por processo (T197). Cada uma pode ocupar centenas de MB;
    # sem vaga em poucos segundos, a API responde 503 com Retry-After.
    relatorio_emissoes_simultaneas: int = Field(default=1, ge=1)

    # --- JWT (RNF-05, DEC-05) ----------------------------------------------------
    jwt_secret_key: str = "changeme"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60

    # --- Limite de requisições autenticadas da API (GT184) ---------------------
    # Por usuário (JWT) ou por token pessoal, em janela deslizante em memória. 0 desliga.
    api_rate_limit_requisicoes: int = Field(default=600, ge=0)
    api_rate_limit_janela_segundos: int = Field(default=60, ge=1)

    # --- E-mail e redefinição de senha (DEC-77) --------------------------------------
    # "desligado": nada é enviado e a tela de recuperação manda procurar o administrador.
    email_provedor: Literal["desligado", "smtp"] = "desligado"
    email_remetente: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_usuario: str = ""
    smtp_senha: SecretStr | None = None
    smtp_seguranca: Literal["starttls", "ssl", "nenhuma"] = "starttls"
    # Endereço do front usado no link do e-mail (no Pages inclui /garra-engenharia).
    frontend_base_url: str = "http://localhost:3000"
    senha_token_validade_minutos: int = Field(default=30, ge=5, le=1440)

    # --- Legenda por IA: limites de geração e da saída do LLM (DEC-42 C) ----------
    legenda_ia_limite_por_usuario: int = Field(default=10, ge=1)
    legenda_ia_janela_usuario_segundos: int = Field(default=60, ge=1)
    legenda_ia_limite_diario_por_usuario: int = Field(default=200, ge=1)
    legenda_ia_limite_por_foto: int = Field(default=5, ge=1)
    legenda_ia_janela_foto_segundos: int = Field(default=3600, ge=1)
    # Até 500: a sugestão aprovada vira `legenda`, cujo teto é LEGENDA_MAX_LENGTH (schemas/foto.py).
    legenda_ia_saida_max_caracteres: int = Field(default=500, ge=1, le=500)
    legenda_ia_saida_max_itens: int = Field(default=20, ge=1)
    legenda_ia_saida_max_caracteres_item: int = Field(default=300, ge=1)

    # --- Legenda por IA: provedor (B-04 decidido: DeepSeek Platform API, V1-07) -----
    legenda_ia_provedor: Literal["fake", "deepseek"] = "fake"
    deepseek_api_key: SecretStr | None = None
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_modelo: str = "deepseek-flash"
    deepseek_timeout_s: float = Field(default=30.0, gt=0)
    # A doc oficial não confirma modelo com visão: por padrão só texto (modo='texto').
    deepseek_enviar_imagem: bool = False
    # Telemetria e cache local da legenda IA (BL-34, R-10). TTL em horas; preços em USD por 1M de
    # tokens (vazio = custo null; valores reais vêm da página oficial de preços, tarefa IA-07).
    legenda_ia_cache_ttl_h: int = Field(default=720, ge=0)
    deepseek_preco_entrada_cache_hit_usd: float | None = Field(default=None, ge=0)
    deepseek_preco_entrada_cache_miss_usd: float | None = Field(default=None, ge=0)
    deepseek_preco_saida_usd: float | None = Field(default=None, ge=0)
    # RAG por busca textual (BL-34, IA-05): few-shots com legendas aprovadas parecidas + trechos de
    # laudos anteriores (FTS 'portuguese' + pg_trgm). K = máximo de exemplos aprovados por chamada.
    # Padrão false por R-21 (texto de outros clientes iria ao provedor de IA) até a decisão de LGPD.
    # Para ligar: LEGENDA_IA_RAG_ATIVO=true no ambiente (e rodar a ingestão, ver 04_backend/README.md).
    legenda_ia_rag_ativo: bool = False
    legenda_ia_rag_k: int = Field(default=3, ge=0, le=10)

    @field_validator(
        "deepseek_preco_entrada_cache_hit_usd",
        "deepseek_preco_entrada_cache_miss_usd",
        "deepseek_preco_saida_usd",
        mode="before",
    )
    @classmethod
    def _preco_vazio_vira_none(cls, valor):
        return None if isinstance(valor, str) and not valor.strip() else valor

    @property
    def database_url(self) -> str:
        """URL de conexão assíncrona do SQLAlchemy (driver `asyncpg`)."""
        url = (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )
        return f"{url}?ssl=require" if self.postgres_ssl else url

    @property
    def minio_endpoint_url(self) -> str:
        """URL completa (com esquema) do endpoint S3-compatível (MinIO ou provedor gerenciado)."""
        if self.minio_endpoint.strip():
            return self.minio_endpoint.strip().rstrip("/")
        scheme = "https" if self.minio_use_ssl else "http"
        return f"{scheme}://{self.minio_host}:{self.minio_api_port}"

    @property
    def minio_public_endpoint_url(self) -> str:
        """Endpoint das URLs pré-assinadas, que o navegador abre."""
        return self.minio_public_endpoint.strip().rstrip("/") or self.minio_endpoint_url

    @property
    def cors_origins_list(self) -> list[str]:
        """Lista de origens permitidas para CORS a partir da string separada por vírgulas."""
        origens = [o.strip().rstrip("/") for o in self.backend_cors_origins.split(",") if o.strip()]
        # O Render define RENDER=true. Evita que um BACKEND_CORS_ORIGINS errado no painel
        # bloqueie o login ("Falha de conexão") no front publicado.
        if os.environ.get("RENDER") and ORIGEM_FRONT_PRODUCAO not in origens:
            origens.append(ORIGEM_FRONT_PRODUCAO)
        return origens

    @property
    def is_development(self) -> bool:
        return self.environment.lower() in {"development", "dev", "local", "test"}

    @model_validator(mode="after")
    def _validar_email(self) -> "Settings":
        """Não sobe com envio ligado pela metade nem com credencial SMTP em claro fora de dev."""
        if self.email_provedor == "smtp":
            if not self.smtp_host.strip() or not self.email_remetente.strip():
                raise ValueError("EMAIL_PROVEDOR=smtp exige SMTP_HOST e EMAIL_REMETENTE.")
            if not self.is_development and self.smtp_usuario and self.smtp_seguranca == "nenhuma":
                raise ValueError("SMTP com usuário exige SMTP_SEGURANCA=starttls ou ssl fora de desenvolvimento.")
        return self

    @model_validator(mode="after")
    def _validar_segredos_de_producao(self) -> "Settings":
        """Fail-closed (OWASP A05, BL-23): impede subir produção com segredo default."""
        if not self.is_development:
            if self.jwt_secret_key in {"", "changeme"} or len(self.jwt_secret_key) < 32:
                raise ValueError(
                    "JWT_SECRET_KEY ausente, default ou curta demais para ENVIRONMENT="
                    f"'{self.environment}'. Defina um valor aleatório de pelo menos 32 caracteres."
                )
            if "*" in self.cors_origins_list:
                raise ValueError("BACKEND_CORS_ORIGINS não pode ser '*' fora de desenvolvimento.")
            chave = self.deepseek_api_key.get_secret_value().strip() if self.deepseek_api_key else ""
            if self.legenda_ia_provedor == "deepseek" and not chave:
                raise ValueError(
                    "LEGENDA_IA_PROVEDOR=deepseek exige DEEPSEEK_API_KEY em ENVIRONMENT="
                    f"'{self.environment}'. Defina a chave ou use LEGENDA_IA_PROVEDOR=fake."
                )
            senha_admin = self.admin_senha.get_secret_value() if self.admin_senha else ""
            # Sem admin semeado no boot, o 1º POST /auth/register da internet vira auditor.
            if self.seed_on_startup and (
                len(senha_admin) < 12 or senha_admin == SENHA_ADMIN_PADRAO_DEV
            ):
                raise ValueError(
                    "SEED_ON_STARTUP=true exige ADMIN_SENHA com pelo menos 12 caracteres (e "
                    f"diferente da senha padrão de dev) em ENVIRONMENT='{self.environment}'."
                )
        return self


@lru_cache
def get_settings() -> Settings:
    """Retorna a instância cacheada de `Settings` (evita reparsing repetido do ambiente)."""
    return Settings()
