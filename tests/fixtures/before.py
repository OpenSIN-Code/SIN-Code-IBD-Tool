"""Sample module before refactoring."""

import os
import sys
from typing import List


class UserManager:
    """Manages user records."""

    def __init__(self, db_path: str):
        self.db_path = db_path

    def list_users(self) -> List[str]:
        return os.listdir(self.db_path)

    def get_user(self, user_id: int) -> str:
        return f"user_{user_id}"


def helper():
    pass


def old_auth(username: str, password: str) -> bool:
    return username == password
