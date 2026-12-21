"""
Password hasher that verifies legacy bcrypt hashes imported from MongoDB
(`$2a$`, `$2b$`, `$2y$`) stored with the `mongo_bcrypt$` prefix.
Django automatically re-hashes to the default PBKDF2PasswordHasher on login.
"""
import bcrypt
from django.contrib.auth.hashers import BasePasswordHasher
from django.utils.crypto import constant_time_compare


class MongoBCryptPasswordHasher(BasePasswordHasher):
    algorithm = "mongo_bcrypt"

    def encode(self, password, salt=None):
        hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=10))
        return f"{self.algorithm}${hashed.decode('utf-8')}"

    def verify(self, password, encoded):
        try:
            algorithm, bcrypt_hash = encoded.split("$", 1)
        except ValueError:
            return False
        if not constant_time_compare(algorithm, self.algorithm):
            return False
        if bcrypt_hash.startswith("$2y$"):
            bcrypt_hash = "$2b$" + bcrypt_hash[4:]
        return bcrypt.checkpw(password.encode("utf-8"), bcrypt_hash.encode("utf-8"))

    def safe_summary(self, encoded):
        algorithm, bcrypt_hash = encoded.split("$", 1)
        return {
            "algorithm": algorithm,
            "hash": f"{bcrypt_hash[:12]}...",
        }

    def must_update(self, encoded):
        return True

    def harden_runtime(self, password, encoded):
        pass

