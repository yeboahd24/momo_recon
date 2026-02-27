"""Abstract base for parsers.

All parsers must accept raw bytes and return list[Transaction].
This module exists for documentation — parsers are not required to subclass anything.
"""
from abc import ABC, abstractmethod
from app.models.transaction import Transaction


class BaseParser(ABC):
    @abstractmethod
    def parse(self, file_bytes: bytes) -> list[Transaction]:
        ...
