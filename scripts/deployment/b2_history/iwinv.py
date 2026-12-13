"""Restricted transport for WI059. No CLI, default credential lookup, LIST or delete."""
import configparser
import re

from history import PREFIX, SEALED, checked_path, digest, observer, require


def connect(policy, config):
    """Reuse the explicit private credential and pinned endpoint model of b2_observe."""
    import boto3
    from botocore.config import Config
    from botocore.exceptions import ClientError

    policy.domain()
    require(config["repository"] == policy.repository and config["s3_bucket_lookup"] == "path"
            and re.fullmatch("[a-z0-9-]{1,48}", config["region"]), "HISTORY_ENDPOINT")
    path = checked_path(config["aws_credentials_file"], private=True)
    require(path.is_file() and path.stat().st_nlink == 1, "HISTORY_CREDENTIAL")
    credentials = configparser.ConfigParser(interpolation=None)
    credentials.read_string(observer.restore.bounded_read(path, 65536).decode())
    values = credentials["default"]
    key, secret = values["aws_access_key_id"], values["aws_secret_access_key"]
    require(key and secret, "HISTORY_CREDENTIAL")
    api = boto3.client("s3", endpoint_url="https://kridc.object.iwinv.kr",
                       region_name=config["region"], verify=True,
                       config=Config(signature_version="s3v4", s3={"addressing_style": "path"},
                                     retries={"max_attempts": 0}, proxies={},
                                     read_timeout=10, connect_timeout=5),
                       aws_access_key_id=key, aws_secret_access_key=secret)
    return Objects(policy.repository, api, ClientError)


class Objects:
    def __init__(self, repository, api, client_error):
        self.repository = repository
        self.bucket = repository.rsplit("/", 1)[1]
        self.api, self.client_error = api, client_error

    def get(self, key):
        require(re.fullmatch(PREFIX + "[a-f0-9]{64}", key), "HISTORY_OBJECT_NAME")
        try:
            response = self.api.get_object(Bucket=self.bucket, Key=key)
        except self.client_error as exc:
            if (exc.response["ResponseMetadata"]["HTTPStatusCode"] == 404 and
                    exc.response["Error"]["Code"] == "NoSuchKey"):
                return None
            raise
        stream = response["Body"]
        try:
            require(response["ContentLength"] == SEALED
                    and response["ResponseMetadata"]["HTTPStatusCode"] == 200, "HISTORY_METADATA")
            block = stream.read(SEALED+1)
            require(len(block) == SEALED and PREFIX + digest(block) == key, "HISTORY_BODY")
            return block
        finally:
            stream.close()

    def put(self, key, block):
        # Single fenced publisher. The production client lacks conditional PUT.
        # A different ciphertext necessarily targets a different digest namespace.
        require(type(block) is bytes and len(block) == SEALED and key == PREFIX + digest(block),
                "HISTORY_CONTENT_ADDRESS")
        response = self.api.put_object(Bucket=self.bucket, Key=key, Body=block, ContentLength=SEALED)
        require(response["ResponseMetadata"]["HTTPStatusCode"] == 200, "HISTORY_PUT_UNKNOWN_HOLD")
