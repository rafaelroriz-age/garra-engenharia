"""Envio de e-mail (DEC-77): provedor escolhido por `EMAIL_PROVEDOR`.

`desligado` (padrão) não envia nada. `smtp` usa a biblioteca padrão. Um provedor com API HTTPS
(necessário no Render gratuito, que bloqueia SMTP) entra como mais uma classe com `enviar`.
"""
import logging
import smtplib
import ssl
from email.message import EmailMessage
from typing import Protocol

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


class EnviadorEmail(Protocol):
    ativo: bool

    def enviar(self, *, para: str, assunto: str, texto: str) -> None: ...


class EnviadorDesligado:
    ativo = False

    def enviar(self, *, para: str, assunto: str, texto: str) -> None:
        logger.warning("E-mail não enviado (EMAIL_PROVEDOR=desligado): %s", assunto)


class EnviadorSmtp:
    ativo = True

    def __init__(self, settings: Settings) -> None:
        self._s = settings

    def enviar(self, *, para: str, assunto: str, texto: str) -> None:
        """Bloqueante: chamar em tarefa de fundo. Falha vai para o log, sem destinatário nem corpo."""
        s = self._s
        mensagem = EmailMessage()
        mensagem["From"] = s.email_remetente
        mensagem["To"] = para
        mensagem["Subject"] = assunto
        mensagem.set_content(texto)
        try:
            if s.smtp_seguranca == "ssl":
                conexao = smtplib.SMTP_SSL(s.smtp_host, s.smtp_port, timeout=20, context=ssl.create_default_context())
            else:
                conexao = smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=20)
            with conexao:
                if s.smtp_seguranca == "starttls":
                    conexao.starttls(context=ssl.create_default_context())
                if s.smtp_usuario:
                    conexao.login(s.smtp_usuario, s.smtp_senha.get_secret_value() if s.smtp_senha else "")
                conexao.send_message(mensagem)
        except (OSError, smtplib.SMTPException):
            logger.exception("Falha ao enviar e-mail: %s", assunto)


def get_enviador_email() -> EnviadorEmail:
    """Dependency do FastAPI, sobrescrevível nos testes."""
    settings = get_settings()
    return EnviadorSmtp(settings) if settings.email_provedor == "smtp" else EnviadorDesligado()
