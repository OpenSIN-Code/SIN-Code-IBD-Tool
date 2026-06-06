"""Sample module after refactoring."""

import json
from typing import List, Dict


class AccountManager:
    """Manages account records."""

    def __init__(self, db_path: str):
        self.db_path = db_path

    def list_users(self) -> List[str]:
        return os.listdir(self.db_path)

    def get_user(self, user_id: int, details: bool = False) -> str:
        return f"user_{user_id}"


def new_auth(username: str, password: str, token: str) -> bool:
    return username == password and token != ""
