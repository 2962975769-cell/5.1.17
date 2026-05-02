import base64
import os
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
from django.conf import settings


class EncryptionManager:
    def __init__(self, key=None):
        self.key = key or settings.ENCRYPTION_KEY
        self.backend = default_backend()
    
    def _get_kdf(self, salt=None):
        if salt is None:
            salt = os.urandom(16)
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
            backend=self.backend
        )
        return kdf, salt
    
    def _derive_key(self, password, salt=None):
        kdf, salt = self._get_kdf(salt)
        derived_key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return derived_key, salt
    
    def generate_key(self):
        return Fernet.generate_key()
    
    def encrypt(self, data, key=None):
        if key is None:
            key = self.key
        fernet = Fernet(key)
        if isinstance(data, str):
            data = data.encode('utf-8')
        return fernet.encrypt(data).decode('utf-8')
    
    def decrypt(self, encrypted_data, key=None):
        if key is None:
            key = self.key
        fernet = Fernet(key)
        if isinstance(encrypted_data, str):
            encrypted_data = encrypted_data.encode('utf-8')
        return fernet.decrypt(encrypted_data).decode('utf-8')
    
    def encrypt_with_password(self, data, password):
        derived_key, salt = self._derive_key(password)
        fernet = Fernet(derived_key)
        if isinstance(data, str):
            data = data.encode('utf-8')
        encrypted = fernet.encrypt(data)
        return base64.urlsafe_b64encode(salt + encrypted).decode('utf-8')
    
    def decrypt_with_password(self, encrypted_data, password):
        decoded = base64.urlsafe_b64decode(encrypted_data)
        salt = decoded[:16]
        encrypted = decoded[16:]
        derived_key, _ = self._derive_key(password, salt)
        fernet = Fernet(derived_key)
        return fernet.decrypt(encrypted).decode('utf-8')
    
    def encrypt_for_couple(self, data, couple_key):
        return self.encrypt(data, couple_key)
    
    def decrypt_for_couple(self, encrypted_data, couple_key):
        return self.decrypt(encrypted_data, couple_key)


class SecureStorage:
    def __init__(self):
        self.encryption_manager = EncryptionManager()
    
    def secure_store(self, sensitive_data, user_key=None):
        if user_key:
            return self.encryption_manager.encrypt_with_password(sensitive_data, user_key)
        return self.encryption_manager.encrypt(sensitive_data)
    
    def secure_retrieve(self, encrypted_data, user_key=None):
        try:
            if user_key:
                return self.encryption_manager.decrypt_with_password(encrypted_data, user_key)
            return self.encryption_manager.decrypt(encrypted_data)
        except Exception:
            return None


def generate_secure_token(length=32):
    return base64.urlsafe_b64encode(os.urandom(length)).decode('utf-8')[:length]


def hash_data(data):
    digest = hashes.Hash(hashes.SHA256(), backend=default_backend())
    if isinstance(data, str):
        data = data.encode('utf-8')
    digest.update(data)
    return base64.urlsafe_b64encode(digest.finalize()).decode('utf-8')


def generate_invitation_code(length=8):
    import random
    import string
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choice(chars) for _ in range(length))


encryption_manager = EncryptionManager()
secure_storage = SecureStorage()
