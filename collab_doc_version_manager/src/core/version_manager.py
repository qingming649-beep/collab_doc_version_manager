import hashlib
from datetime import datetime
from typing import Optional, List

from src.models.document import Document, Version, DocumentNotFoundError
from src.store.document_store import DocumentStore


class VersionManager:
    def __init__(self, document_store: Optional[DocumentStore] = None):
        self.store = document_store or DocumentStore()

    def _generate_version_id(self, content: str, timestamp: datetime) -> str:
        combined = content + timestamp.isoformat()
        return hashlib.sha256(combined.encode("utf-8")).hexdigest()[:8]

    def create_document(self, doc_id: str, title: str, author: str, content: str = "", message: str = "初始版本") -> Document:
        if self.store.exists(doc_id):
            raise ValueError(f"文档 {doc_id} 已存在")

        now = datetime.now()
        version_id = self._generate_version_id(content, now)
        
        initial_version = Version(
            version_id=version_id,
            content=content,
            author=author,
            created_at=now,
            parent_id=None,
            message=message,
        )

        document = Document(
            doc_id=doc_id,
            title=title,
            current_version_id=version_id,
            versions=[initial_version],
            created_at=now,
            updated_at=now,
        )

        self.store.save(document)
        return document

    def save_version(self, doc_id: str, content: str, author: str, message: str = "") -> Version:
        document = self.store.load(doc_id)
        
        now = datetime.now()
        new_version_id = self._generate_version_id(content, now)
        
        current_version = document.current_version
        if current_version and current_version.content == content:
            raise ValueError("内容未发生变化，无需保存新版本")

        new_version = Version(
            version_id=new_version_id,
            content=content,
            author=author,
            created_at=now,
            parent_id=document.current_version_id,
            message=message,
        )

        document.versions.append(new_version)
        document.current_version_id = new_version_id
        document.updated_at = now

        self.store.save(document)
        return new_version

    def get_version(self, doc_id: str, version_id: str) -> Optional[Version]:
        document = self.store.load(doc_id)
        return document.get_version(version_id)

    def get_current_version(self, doc_id: str) -> Optional[Version]:
        document = self.store.load(doc_id)
        return document.current_version

    def get_history(self, doc_id: str) -> List[Version]:
        document = self.store.load(doc_id)
        return sorted(document.versions, key=lambda v: v.created_at, reverse=True)

    def rollback_to_version(self, doc_id: str, version_id: str, author: str, message: str = "") -> Version:
        document = self.store.load(doc_id)
        
        target_version = document.get_version(version_id)
        if target_version is None:
            raise ValueError(f"版本 {version_id} 不存在")

        if document.current_version_id == version_id:
            raise ValueError("当前已处于目标版本")

        rollback_message = message or f"回滚到版本 {version_id[:8]}"
        return self.save_version(
            doc_id=doc_id,
            content=target_version.content,
            author=author,
            message=rollback_message,
        )

    def get_document(self, doc_id: str) -> Document:
        return self.store.load(doc_id)

    def list_documents(self) -> List[Document]:
        return self.store.list_all()

    def delete_document(self, doc_id: str) -> bool:
        return self.store.delete(doc_id)

    def document_exists(self, doc_id: str) -> bool:
        return self.store.exists(doc_id)
