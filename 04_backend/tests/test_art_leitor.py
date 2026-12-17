"""Leitura da ART em PDF (reunião com o cliente, 2026-12-03). Sem banco."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.api.deps import require_auditor
from app.main import app
from app.services.art_leitor import extrair_dados_art, texto_do_pdf

TEXTO_SITAC = """Anotação de Responsabilidade Técnica - ART
Lei nº 6.496, de 7 de dezembro de 1977
CREA-GO
ART de Obra ou Serviço
GO20240123456
1. Responsável Técnico
RONIEL DA SILVA SOUZA
Título profissional: ENGENHEIRO CIVIL   RNP: 1020613386
Registro: 1020613386D-GO
2. Dados do Contrato
Contratante: CONDOMINIO RESIDENCIAL OPUS   CPF/CNPJ: 12.345.678/0001-90
Logradouro: RUA 10
3. Dados da Obra/Serviço
Endereço: RUA 10, Nº 200, SETOR OESTE, GOIÂNIA-GO
Data de Início: 01/12/2026   Previsão de término: 31/12/2026
4. Atividade Técnica
Inspeção predial
"""


def test_extrai_os_campos_da_art_do_sitac():
    dados = extrair_dados_art(TEXTO_SITAC)
    assert dados["numero_art"] == "GO20240123456"
    assert dados["profissional_nome"] == "RONIEL DA SILVA SOUZA"
    assert dados["titulo_profissional"] == "ENGENHEIRO CIVIL"
    assert dados["rnp"] == "1020613386"
    assert dados["registro_crea"] == "1020613386D-GO"
    assert dados["contratante_nome"] == "CONDOMINIO RESIDENCIAL OPUS"
    assert dados["contratante_cpf_cnpj"] == "12.345.678/0001-90"
    assert dados["endereco_obra"] == "RUA 10, Nº 200, SETOR OESTE, GOIÂNIA-GO"
    assert dados["data_inicio"] == "01/12/2026"
    assert dados["previsao_termino"] == "31/12/2026"


def test_texto_sem_campos_reconhecidos_devolve_vazio():
    assert extrair_dados_art("") == {}
    assert extrair_dados_art("Um documento qualquer sem dados de ART.") == {}


def _pdf_com_texto(linhas: list[str]) -> bytes:
    """PDF mínimo (Helvetica, uma página) com as linhas dadas; só ASCII."""
    corpo = "BT /F1 10 Tf 40 800 Td 12 TL " + " ".join(f"({linha}) '" for linha in linhas) + " ET"
    objetos = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        "/Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(corpo)} >>\nstream\n{corpo}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    saida = b"%PDF-1.4\n"
    posicoes = []
    for indice, objeto in enumerate(objetos, start=1):
        posicoes.append(len(saida))
        saida += f"{indice} 0 obj\n{objeto}\nendobj\n".encode("latin-1")
    inicio_xref = len(saida)
    saida += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n".encode()
    for posicao in posicoes:
        saida += f"{posicao:010d} 00000 n \n".encode()
    saida += f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{inicio_xref}\n%%EOF\n".encode()
    return saida


def test_texto_do_pdf_le_um_pdf_real_e_ignora_lixo():
    pdf = _pdf_com_texto(["ART de Obra ou Servico", "GO20240123456", "RNP: 1020613386"])
    texto = texto_do_pdf(pdf)
    assert "GO20240123456" in texto
    assert texto_do_pdf(b"isto nao e um pdf") == ""


def test_endpoint_ler_art():
    app.dependency_overrides[require_auditor] = lambda: object()
    try:
        cliente = TestClient(app)
        pdf = _pdf_com_texto(["ART de Obra ou Servico", "GO20240123456", "1. Responsavel Tecnico", "RNP: 1020613386"])
        resposta = cliente.post("/api/v1/contratos/ler-art", files={"arquivo": ("art.pdf", pdf, "application/pdf")})
        assert resposta.status_code == 200, resposta.text
        corpo = resposta.json()
        assert corpo["numero_art"] == "GO20240123456"
        assert corpo["rnp"] == "1020613386"

        imagem = cliente.post("/api/v1/contratos/ler-art", files={"arquivo": ("art.jpg", b"\xff\xd8xx", "image/jpeg")})
        assert imagem.status_code == 422
        assert imagem.json()["type"].endswith("art-sem-texto")
    finally:
        app.dependency_overrides.pop(require_auditor, None)
