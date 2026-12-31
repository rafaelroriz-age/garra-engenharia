"""Endpoint e região do S3 configuráveis: MinIO local ou provedor gerenciado (R2, B2, Supabase)."""

from unittest.mock import patch

from app.core.config import Settings
from app.services.storage.s3_client import S3StorageClient


def _settings(**extra) -> Settings:
    return Settings(_env_file=None, minio_root_user="k", minio_root_password="s", **extra)


def test_endpoint_padrao_monta_host_porta_e_esquema():
    assert _settings(minio_host="minio", minio_api_port=9000).minio_endpoint_url == "http://minio:9000"
    assert _settings(minio_host="s3.x", minio_api_port=443, minio_use_ssl=True).minio_endpoint_url == "https://s3.x:443"


def test_endpoint_completo_substitui_host_e_porta():
    s = _settings(minio_host="ignorado", minio_endpoint=" https://abc.supabase.co/storage/v1/s3/ ")
    assert s.minio_endpoint_url == "https://abc.supabase.co/storage/v1/s3"


def test_regiao_vai_para_o_cliente_boto3():
    s = _settings(minio_endpoint="https://s3.us-east-005.backblazeb2.com", minio_region="us-east-005")
    with patch("app.services.storage.s3_client.boto3.client") as fabrica, patch.object(
        S3StorageClient, "_ensure_bucket_exists"
    ):
        S3StorageClient(s)
    kwargs = fabrica.call_args.kwargs
    assert kwargs["region_name"] == "us-east-005"
    assert kwargs["endpoint_url"] == "https://s3.us-east-005.backblazeb2.com"


def test_regiao_padrao_e_us_east_1():
    assert _settings().minio_region == "us-east-1"


def _url_assinada(**extra) -> str:
    with patch.object(S3StorageClient, "_ensure_bucket_exists"):
        return S3StorageClient(_settings(minio_host="minio", **extra)).generate_presigned_url("fotos/a.jpg")


def test_url_assinada_usa_o_endereco_publico_quando_configurado():
    """No compose a API fala com `minio:9000`, que o navegador não resolve (T196)."""
    assert _url_assinada(minio_public_endpoint=" http://localhost:9000/ ").startswith("http://localhost:9000/")


def test_url_assinada_sem_endereco_publico_usa_o_do_servidor():
    assert _url_assinada().startswith("http://minio:9000/")
