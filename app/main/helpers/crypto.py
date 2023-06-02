import secrets
import string


def generate_token(count: int = 20):
    alphabet = string.ascii_letters + string.digits
    token = ''.join(secrets.choice(alphabet) for _ in range(count))
    return token
