from minio import Minio
from minio.error import S3Error
from app.config import settings
import io


def get_minio_client() -> Minio:
    return Minio(
        settings.minio_endpoint,
        access_key=settings.minio_access_key,
        secret_key=settings.minio_secret_key,
        secure=settings.minio_secure
    )


def ensure_bucket_exists(client: Minio, bucket_name: str):
    """Ensure the bucket exists, create if not."""
    try:
        if not client.bucket_exists(bucket_name):
            client.make_bucket(bucket_name)
    except S3Error as e:
        if e.code != "BucketAlreadyOwnedByYou":
            raise


def upload_file(file_data: bytes, filename: str, content_type: str) -> str:
    """Upload a file to MinIO and return the object name."""
    client = get_minio_client()
    ensure_bucket_exists(client, settings.minio_bucket)
    
    file_stream = io.BytesIO(file_data)
    client.put_object(
        settings.minio_bucket,
        filename,
        file_stream,
        length=len(file_data),
        content_type=content_type
    )
    return filename


def download_file(filename: str) -> bytes:
    """Download a file from MinIO."""
    client = get_minio_client()
    response = client.get_object(settings.minio_bucket, filename)
    data = response.read()
    response.close()
    response.release_conn()
    return data


def delete_file(filename: str):
    """Delete a file from MinIO."""
    client = get_minio_client()
    client.remove_object(settings.minio_bucket, filename)
