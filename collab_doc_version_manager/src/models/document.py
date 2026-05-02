from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List


class DocumentNotFoundError(Exception):
    pass


@dataclass
class Version:
    version_id: str
    content: str
    author: str
    created_at: datetime
    parent_id: Optional[str] = None
    message: str = ""

    def to_dict(self) -> dict:
        return {
            "version_id": self.version_id,
            "content": self.content,
            "author": self.author,
            "created_at": self.created_at.isoformat(),
            "parent_id": self.parent_id,
            "message": self.message,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Version":
        return cls(
            version_id=data["version_id"],
            content=data["content"],
            author=data["author"],
            created_at=datetime.fromisoformat(data["created_at"]),
            parent_id=data.get("parent_id"),
            message=data.get("message", ""),
        )


@dataclass
class Document:
    doc_id: str
    title: str
    current_version_id: str
    versions: List[Version] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    @property
    def current_version(self) -> Optional[Version]:
        for v in self.versions:
            if v.version_id == self.current_version_id:
                return v
        return None

    @property
    def current_content(self) -> str:
        if self.current_version:
            return self.current_version.content
        return ""

    def get_version(self, version_id: str) -> Optional[Version]:
        for v in self.versions:
            if v.version_id == version_id:
                return v
        return None

    def to_dict(self) -> dict:
        return {
            "doc_id": self.doc_id,
            "title": self.title,
            "current_version_id": self.current_version_id,
            "versions": [v.to_dict() for v in self.versions],
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Document":
        return cls(
            doc_id=data["doc_id"],
            title=data["title"],
            current_version_id=data["current_version_id"],
            versions=[Version.from_dict(v) for v in data["versions"]],
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
        )
