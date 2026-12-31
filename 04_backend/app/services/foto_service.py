"""Service Layer de `Foto` (BL-11, RF-05, RNF-02 parcial, mitigações A08/A10 OWASP).

Todo upload (arquivo ou clipboard base64) passa por `app.services.image_processing`
antes de chegar ao `StorageClient` — nunca persiste o arquivo original sem
reprocessamento. Uploads nunca aceitam URL fornecida pelo cliente (A10).
"""
import asyncio
import base64
import binascii
import logging
import re
import time
import uuid
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from threading import Lock

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import ConflictError, DomainError, NotFoundError
from app.models import Foto, Ocorrencia, Responsavel, Usuario, Visita
from app.repositories import foto_repository
from app.schemas.foto import FotoRead
from app.services import auditoria_service, image_processing, prompt_ia_service
from app.services.legenda_ia import LegendaIAClient, montar_contexto, recuperacao, telemetria
from app.services.storage.base import StorageClient
from app.services.storage.s3_client import MAX_UPLOAD_SIZE_BYTES, ObjectNotFoundError

logger = logging.getLogger(__name__)

_PRESIGNED_URL_EXPIRES_IN_SECONDS = 15 * 60
# Teto de espera pela assinatura na leitura: abrir o cliente consulta o bucket, e o boto3 insiste por
# minutos quando o storage não responde. Passado o teto, a leitura segue com `url_publica` nula.
_ASSINATURA_TIMEOUT_SECONDS = 5.0

# Uma foto decodificada chega a ~150 MB (50 Mpx). Fora do event loop, uploads simultâneos
# decodificariam em paralelo; a trava mantém o pico de memória de uma foto por vez.
_TRAVA_PILLOW = Lock()

# Nome do prompt-sistema de legenda em `prompts_ia` (BL-34); a versão ativa é a usada (DP-2).
PROMPT_LEGENDA_IA_NOME = "legenda_foto"
STATUS_RASCUNHO = "rascunho"
STATUS_APROVADA = "aprovada"

# Chave emitida pelo servidor em `_processar_e_enviar` (DEC-39 A). `fullmatch` + UUID canônico
# impede `../`, caminho absoluto, outro prefixo e chaves de outros objetos do bucket.
_STORAGE_KEY_PATTERN = re.compile(
    r"fotos/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.(?:jpg|png|webp)"
)


def _validar_storage_key(storage_key: str) -> None:
    """Aceita apenas chaves no formato emitido pelo upload do servidor (A01)."""
    if not _STORAGE_KEY_PATTERN.fullmatch(storage_key):
        raise DomainError(
            "storage_key inválida: use a chave devolvida por /fotos/upload ou /fotos/upload-clipboard.",
            type_suffix="storage-key-invalida",
            title="Foto inválida",
        )


async def assinar_urls(fotos: Sequence[FotoRead], abrir_storage: Callable[[], StorageClient]) -> None:
    """Preenche `url_publica` com a URL assinada (15 min) nos schemas de leitura, fora do event loop.

    Recebe `FotoRead`, nunca o objeto ORM: a URL não pode ser gravada em `fotos`. Falha ao abrir o
    storage ou ao assinar vira `None` e log, sem derrubar a leitura. Sem fotos, não abre o storage.
    """
    if not fotos:
        return
    chaves = [(foto.id, foto.storage_key) for foto in fotos]

    def assinar() -> list[str | None]:
        storage = abrir_storage()
        urls: list[str | None] = []
        for foto_id, chave in chaves:
            try:
                urls.append(storage.generate_presigned_url(chave, expires_in=_PRESIGNED_URL_EXPIRES_IN_SECONDS))
            except Exception as exc:
                logger.warning("Falha ao assinar a URL da foto: foto_id=%s erro=%s", foto_id, type(exc).__name__)
                urls.append(None)
        return urls

    try:
        urls = await asyncio.wait_for(asyncio.to_thread(assinar), _ASSINATURA_TIMEOUT_SECONDS)
    except Exception as exc:
        logger.warning("Storage indisponível para assinar %d foto(s): erro=%s", len(chaves), type(exc).__name__)
        urls = [None] * len(chaves)
    for foto, url in zip(fotos, urls, strict=True):
        foto.url_publica = url


def validar_assinatura_storage_key(storage_key: str, storage: StorageClient) -> None:
    """Assinatura do responsável (V1-01): mesma regra de formato e existência no bucket do
    vínculo de foto. Não exige ausência de vínculo, pois a imagem não é uma `Foto`."""
    _validar_storage_key(storage_key)
    if not storage.exists(storage_key):
        raise DomainError(
            "A imagem da assinatura não existe no storage; envie-a antes de vincular.",
            type_suffix="assinatura-storage-key-inexistente",
            title="Assinatura inválida",
        )


async def _recusar_chave_de_assinatura(db: AsyncSession, storage_key: str) -> None:
    """A assinatura usa o mesmo formato de chave, mas não é `Foto`: descartá-la, ou vinculá-la como
    foto e depois remover a foto, apagaria a imagem do responsável."""
    em_uso = await db.scalar(
        select(Responsavel.id).where(Responsavel.assinatura_storage_key == storage_key).limit(1)
    )
    if em_uso is not None:
        raise ConflictError(
            "A imagem está em uso como assinatura de um responsável.",
            type_suffix="storage-key-ja-vinculada",
        )


async def _validar_chave_para_vinculo(db: AsyncSession, storage_key: str, storage: StorageClient) -> None:
    """Chave no padrão do servidor, existente no bucket e ainda não vinculada (DEC-39 A)."""
    _validar_storage_key(storage_key)
    if not await asyncio.to_thread(storage.exists, storage_key):
        raise DomainError(
            "O arquivo informado não existe no storage; envie-o antes de vincular.",
            type_suffix="storage-key-inexistente",
            title="Foto inválida",
        )
    if await foto_repository.get_by_storage_key(db, storage_key) is not None:
        raise ConflictError(
            "Esta foto já está vinculada a outro registro.", type_suffix="storage-key-ja-vinculada"
        )
    await _recusar_chave_de_assinatura(db, storage_key)


def _validar_tamanho(conteudo: bytes) -> None:
    if not conteudo:
        raise DomainError(
            "O arquivo enviado está vazio.", type_suffix="arquivo-vazio", title="Foto inválida"
        )
    if len(conteudo) > MAX_UPLOAD_SIZE_BYTES:
        raise DomainError(
            f"Arquivo de {len(conteudo)} bytes excede o limite máximo de {MAX_UPLOAD_SIZE_BYTES} bytes.",
            type_suffix="arquivo-excede-tamanho-maximo",
            title="Foto inválida",
        )


def _reprocessar_uma_por_vez(conteudo: bytes) -> tuple[bytes, str, str]:
    with _TRAVA_PILLOW:
        return image_processing.reprocessar_imagem(conteudo)


async def _processar_e_enviar(conteudo: bytes, storage: StorageClient) -> tuple[str, str]:
    """Reprocessa (Pillow, A08) e envia ao storage. Retorna `(storage_key, url_presignada)`."""
    _validar_tamanho(conteudo)
    conteudo_recodificado, extensao, content_type = await asyncio.to_thread(_reprocessar_uma_por_vez, conteudo)

    storage_key = f"fotos/{uuid.uuid4()}.{extensao}"
    await asyncio.to_thread(storage.upload, storage_key, conteudo_recodificado, content_type=content_type)
    url = await asyncio.to_thread(
        storage.generate_presigned_url, storage_key, expires_in=_PRESIGNED_URL_EXPIRES_IN_SECONDS
    )
    return storage_key, url


async def upload_arquivo(conteudo: bytes, storage: StorageClient) -> tuple[str, str]:
    """Upload manual (multipart) — Opção B da Seção 6 de `00_docs/arquitetura.md`."""
    return await _processar_e_enviar(conteudo, storage)


async def upload_clipboard(imagem_base64: str, storage: StorageClient) -> tuple[str, str]:
    """Upload via clipboard paste (base64) — Opção A da Seção 6 de `00_docs/arquitetura.md`."""
    try:
        conteudo = base64.b64decode(imagem_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise DomainError(
            "Conteúdo base64 inválido.", type_suffix="base64-invalido", title="Foto inválida"
        ) from exc
    return await _processar_e_enviar(conteudo, storage)


async def vincular_a_ocorrencia(
    db: AsyncSession, ocorrencia_id: uuid.UUID, storage: StorageClient, *, storage_key: str,
    legenda: str | None, ordem: int | None, origem: str, criado_por_id: uuid.UUID | None = None,
) -> Foto:
    ocorrencia = await db.get(Ocorrencia, ocorrencia_id)
    if ocorrencia is None:
        raise NotFoundError(
            f"Ocorrência '{ocorrencia_id}' não encontrada.", type_suffix="ocorrencia-nao-encontrada"
        )
    await _validar_chave_para_vinculo(db, storage_key, storage)
    auditoria_service.registrar(db, acao="criar", classe=Foto, usuario_id=criado_por_id)  # GT181
    return await foto_repository.create(
        db,
        storage_key=storage_key,
        legenda=legenda,
        ordem=ordem,
        origem=origem,
        ocorrencia_id=ocorrencia_id,
        criado_por_id=criado_por_id,
    )


async def vincular_a_visita(
    db: AsyncSession, visita_id: uuid.UUID, storage: StorageClient, *, storage_key: str,
    legenda: str | None, ordem: int | None, origem: str, criado_por_id: uuid.UUID | None = None,
) -> Foto:
    visita = await db.get(Visita, visita_id)
    if visita is None:
        raise NotFoundError(f"Visita '{visita_id}' não encontrada.", type_suffix="visita-nao-encontrada")
    await _validar_chave_para_vinculo(db, storage_key, storage)
    auditoria_service.registrar(db, acao="criar", classe=Foto, usuario_id=criado_por_id)  # GT181
    return await foto_repository.create(
        db,
        storage_key=storage_key,
        legenda=legenda,
        ordem=ordem,
        origem=origem,
        visita_id=visita_id,
        criado_por_id=criado_por_id,
    )


def _invalidar_aprovacao(foto: Foto) -> None:
    foto.status_validacao_ia = STATUS_RASCUNHO
    foto.aprovado_por_id = None
    foto.aprovado_em = None


def _versao_divergente(foto: Foto, versao_lida) -> bool:
    """True se a foto travada não é mais a que o cliente viu (`legenda` e instante da sugestão)."""
    lida = versao_lida if isinstance(versao_lida, dict) else versao_lida.model_dump()
    if (foto.legenda or "") != (lida.get("legenda") or ""):
        return True
    return foto.legenda_ia_gerada_em != lida.get("legenda_ia_gerada_em")


async def obter(db: AsyncSession, foto_id: uuid.UUID) -> Foto:
    """Lê uma foto (o painel recarrega após 409 `legenda-ia-desatualizada`, T144)."""
    foto = await foto_repository.get_by_id(db, foto_id)
    if foto is None:
        raise NotFoundError(f"Foto '{foto_id}' não encontrada.", type_suffix="foto-nao-encontrada")
    return foto


async def atualizar(
    db: AsyncSession, foto_id: uuid.UUID, campos: dict, *, usuario: Usuario | None = None
) -> Foto:
    """Atualiza só os campos presentes em `campos` (`legenda`/`ordem`); `legenda: None` limpa (DP-5).

    Com `aprovar_legenda_ia=True`, aprova a sugestão de IA (DEC-37 DP-3): `legenda` recebe o
    texto enviado ou, se ausente, a própria sugestão; `aprovado_por_id`/`aprovado_em` vêm de
    `usuario` (token), nunca do payload. Sem aprovação, os campos de IA não mudam.
    A linha fica travada até o commit, serializando com `remover` (R-30).

    `versao_lida` (T144, opcional): o que o cliente viu (`legenda`, `legenda_ia_gerada_em`). Na
    aprovação, é comparado com a linha já travada; divergência = 409 `legenda-ia-desatualizada`
    e nada é gravado. Ausente, a aprovação segue sem conferir (clientes antigos).
    """
    foto = await foto_repository.get_by_id_para_atualizacao(db, foto_id)
    if foto is None:
        raise NotFoundError(f"Foto '{foto_id}' não encontrada.", type_suffix="foto-nao-encontrada")
    antes = auditoria_service.snapshot(foto)  # GT181: antes de qualquer mudança no objeto
    acao = "alterar"
    campos = dict(campos)
    versao_lida = campos.pop("versao_lida", None)
    if campos.pop("aprovar_legenda_ia", False):
        if usuario is None:
            raise ValueError("A aprovação exige o usuário autenticado.")
        if versao_lida is not None and _versao_divergente(foto, versao_lida):
            raise ConflictError(
                "A legenda ou a sugestão da IA mudou depois que você abriu a foto. "
                "Revise a versão atual antes de aprovar.",
                type_suffix="legenda-ia-desatualizada",
            )
        if foto.status_validacao_ia is None:
            raise DomainError(
                "A foto não tem sugestão de legenda por IA para aprovar.",
                type_suffix="legenda-ia-sem-sugestao", title="Aprovação inválida",
            )
        legenda = campos["legenda"] if "legenda" in campos else foto.legenda_ia_sugerida
        if not (legenda or "").strip():
            raise DomainError(
                "A legenda aprovada não pode ser vazia.",
                type_suffix="legenda-aprovada-vazia", title="Aprovação inválida",
            )
        campos["legenda"] = legenda
        acao = "aprovar"
        foto.status_validacao_ia = STATUS_APROVADA
        foto.aprovado_por_id = usuario.id
        foto.aprovado_em = datetime.now(UTC)
    elif (
        "legenda" in campos
        and foto.status_validacao_ia == STATUS_APROVADA
        and campos["legenda"] != foto.legenda
    ):
        # DEC-42 B: mudar a legenda aprovada invalida a aprovação (fecha DP-10 de DEC-37).
        _invalidar_aprovacao(foto)
    auditoria_service.registrar(
        db, acao=acao, objeto=foto, antes=antes, usuario_id=usuario.id if usuario is not None else None
    )
    return await foto_repository.update(db, foto, campos)


async def gerar_legenda_ia(
    db: AsyncSession, foto_id: uuid.UUID, storage: StorageClient, cliente: LegendaIAClient,
    campos: dict, usuario_id: uuid.UUID | None = None,
) -> Foto:
    """Gera a sugestão de legenda por IA (BL-34; DEC-37 DP-2, DP-4; RN-16, RN-17).

    Escreve apenas os campos de sugestão (`legenda_ia_sugerida`, `legenda_bruta` se enviada em
    `campos`, alertas/pendências, prompt e hash, instante) e põe `status_validacao_ia` em
    `rascunho`. Nunca altera `legenda` nem os campos de aprovação.

    Telemetria e cache local (R-10): a mesma entrada (prompt, modelo, contexto) dentro do TTL
    reaproveita o último resultado de sucesso sem chamar a API; cada geração vira uma linha em
    `chamadas_ia` (origem `api` ou `cache_local`; erro do provedor também é registrado e relançado).

    Corridas (T149): nenhuma trava durante a chamada externa. Depois dela (ou do acerto de cache) a
    foto é relida com trava, até o commit, e a invalidação vale sobre o estado atual. Se a foto foi
    removida, a chamada é registrada sem `foto_id` e a resposta é 404, mesmo se o provedor falhou.
    """
    foto = await foto_repository.get_by_id(db, foto_id)
    if foto is None:
        raise NotFoundError(f"Foto '{foto_id}' não encontrada.", type_suffix="foto-nao-encontrada")
    prompt = await prompt_ia_service.obter_ativo(db, PROMPT_LEGENDA_IA_NOME)
    enviar_imagem = bool(getattr(cliente, "enviar_imagem", False))  # DEEPSEEK_ENVIAR_IMAGEM=true; senão só texto
    legenda_bruta = campos["legenda_bruta"] if "legenda_bruta" in campos else foto.legenda_bruta
    contexto = await montar_contexto(db, foto, legenda_bruta)

    settings = get_settings()
    if settings.legenda_ia_rag_ativo:
        # RAG (IA-05): few-shots aprovados + trechos de referência; os ids entram na chave de cache
        # via `contexto.canonico()`. Desligado, nenhuma consulta de RAG é feita.
        recuperado = await recuperacao.buscar(db, contexto, settings.legenda_ia_rag_k, excluir_foto_id=foto.id)
        contexto = recuperado.aplicar(contexto)
    provedor = settings.legenda_ia_provedor
    modelo = settings.deepseek_modelo if provedor == "deepseek" else "fake"
    prompt_hash = prompt_ia_service.calcular_hash(prompt.conteudo)
    # Em modo imagem o resultado também depende da foto (storage_key é único e imutável).
    chave = telemetria.chave_cache(
        prompt_hash, modelo, contexto, extra=f"imagem:{foto.storage_key}" if enviar_imagem else "texto"
    )
    comum = dict(
        chave=chave, provedor=provedor, usuario_id=usuario_id, foto_id=foto.id,
        prompt_ia_id=prompt.id, prompt_conteudo_hash=prompt_hash,
    )

    async def registrar_com_foto_travada(**chamada) -> Foto:
        """Trava a foto antes de inserir a chamada (a FK exige a linha); quem chama faz o commit."""
        atual = await foto_repository.get_by_id_para_atualizacao(db, foto_id)
        if atual is None:
            await telemetria.registrar(db, **{**comum, **chamada, "foto_id": None})  # commita
            raise NotFoundError(f"Foto '{foto_id}' não encontrada.", type_suffix="foto-nao-encontrada")
        await telemetria.registrar(db, commit=False, **comum, **chamada)
        return atual

    resultado = await telemetria.buscar_em_cache(db, chave, settings.legenda_ia_cache_ttl_h)
    if resultado is not None:
        foto = await registrar_com_foto_travada(
            origem="cache_local", sucesso=True, modelo=resultado.modelo or modelo,
            modo=resultado.modo, latencia_ms=0,
        )
    else:
        imagem: bytes | None = None
        if enviar_imagem:
            try:
                imagem = await asyncio.to_thread(storage.download, foto.storage_key)
            except ObjectNotFoundError as exc:
                raise DomainError(
                    "O arquivo da foto não existe no storage.", type_suffix="storage-key-inexistente",
                    title="Foto inválida",
                ) from exc
        inicio = time.perf_counter()
        try:
            resultado = await cliente.gerar_legenda(contexto, prompt.conteudo, imagem)
        except Exception as exc:
            # Só o tipo do erro: sem mensagem (pode ecoar conteúdo) e sem chave.
            await registrar_com_foto_travada(
                origem="api", sucesso=False, modelo=modelo, modo="imagem" if enviar_imagem else "texto",
                latencia_ms=round((time.perf_counter() - inicio) * 1000),
                erro_tipo=(getattr(exc, "type_suffix", None) or type(exc).__name__)[:100],
            )
            await db.commit()
            raise
        foto = await registrar_com_foto_travada(
            origem="api", sucesso=True, modelo=resultado.modelo or modelo, modo=resultado.modo,
            latencia_ms=round((time.perf_counter() - inicio) * 1000), uso=resultado.uso,
            precos=telemetria.Precos.de_settings(settings), resultado=resultado,
        )

    # GT181: a sugestão (e a invalidação da aprovação) é uma alteração da foto; estado lido já travado.
    auditoria_service.registrar(
        db, acao="alterar", objeto=foto, antes=auditoria_service.snapshot(foto), usuario_id=usuario_id
    )
    if "legenda_bruta" in campos:
        foto.legenda_bruta = legenda_bruta
    foto.legenda_ia_sugerida = resultado.legenda_sugerida
    foto.alertas_ia = list(resultado.alertas)
    foto.pendencias_ia = list(resultado.pendencias)
    foto.nivel_certeza_ia = resultado.nivel_certeza
    foto.prompt_ia_id = prompt.id
    foto.prompt_conteudo_hash = prompt_hash
    foto.legenda_ia_gerada_em = datetime.now(UTC)
    _invalidar_aprovacao(foto)  # DEC-42 B: regerar volta a rascunho e zera a aprovação
    await db.commit()
    await db.refresh(foto)
    return foto


async def remover(db: AsyncSession, foto_id: uuid.UUID, storage: StorageClient, *, usuario: Usuario) -> None:
    """Remove o registro e o objeto; foto com legenda IA aprovada só sai por `auditor` (SEG-IA-06).

    A linha fica travada da leitura até o commit: a checagem não usa um estado vencido (R-30).
    O objeto só é apagado depois do commit: se o commit falhar, a foto continua íntegra. Se o storage
    falhar, sobra um objeto órfão (localizável por `listar_orfaos`), nunca um registro sem arquivo.
    """
    foto = await foto_repository.get_by_id_para_atualizacao(db, foto_id)
    if foto is None:
        raise NotFoundError(f"Foto '{foto_id}' não encontrada.", type_suffix="foto-nao-encontrada")
    aprovada = foto.status_validacao_ia == STATUS_APROVADA
    # Antes de qualquer efeito: a recusa preserva o objeto no storage e o registro.
    if aprovada and usuario.role != "auditor":
        raise DomainError(
            "Somente o auditor pode remover uma foto com legenda aprovada.",
            type_suffix="acesso-negado", title="Acesso negado", status_code=403,
        )
    # Lidos antes do commit, que pode expirar objetos da sessão.
    usuario_id, storage_key = usuario.id, foto.storage_key
    auditoria_service.registrar(
        db, acao="excluir", objeto=foto, antes=auditoria_service.snapshot(foto), usuario_id=usuario_id
    )
    await foto_repository.delete(db, foto)
    try:
        await asyncio.to_thread(storage.delete, storage_key)
    except Exception as exc:
        # Só o id e o tipo do erro; a chave fica na trilha de auditoria da exclusão.
        logger.error("Foto removida, mas o objeto ficou no storage: foto_id=%s erro=%s", foto_id, type(exc).__name__)
    if aprovada:
        # Trilha da remoção: só ids, sem legenda, chave de storage ou dado pessoal.
        logger.info("Foto com legenda aprovada removida: foto_id=%s usuario_id=%s", foto_id, usuario_id)


async def descartar_upload(db: AsyncSession, storage_key: str, storage: StorageClient) -> None:
    """Descarta um upload que nunca foi vinculado (DEC-39 D); recusa chave já vinculada a uma `Foto`."""
    _validar_storage_key(storage_key)
    if await foto_repository.get_by_storage_key(db, storage_key) is not None:
        raise ConflictError(
            "A foto já está vinculada; remova-a por DELETE /fotos/{id}.",
            type_suffix="storage-key-ja-vinculada",
        )
    await _recusar_chave_de_assinatura(db, storage_key)
    await asyncio.to_thread(storage.delete, storage_key)
