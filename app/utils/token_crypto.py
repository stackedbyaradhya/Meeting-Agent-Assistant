from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


class TokenCryptoError(ValueError):
    pass


class TokenCrypto:
    def __init__(self) -> None:
        self._fernet = Fernet(settings.integration_encryption_key.encode("utf-8"))

    def encrypt(self, plain_value: str) -> str:
        return self._fernet.encrypt(plain_value.encode("utf-8")).decode("utf-8")

    def decrypt(self, encrypted_value: str) -> str:
        try:
            return self._fernet.decrypt(encrypted_value.encode("utf-8")).decode("utf-8")
        except InvalidToken as exc:
            raise TokenCryptoError("Invalid encrypted token payload") from exc


token_crypto = TokenCrypto()
