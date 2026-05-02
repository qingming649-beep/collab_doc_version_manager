import json
import os
from pathlib import Path
from typing import Optional, Dict, List

from src.models.document import Document, DocumentNotFoundError


ENV_DATA_DIR = "DOC_VERSION_DATA_DIR"


class DocumentStore:
    def __init__(self, data_dir: Optional[str] = None):
        if data_dir is None:
            data_dir = os.environ.get(ENV_DATA_DIR)
        
        if data_dir is None:
            self.data_dir = self._get_default_data_dir()
        else:
            self.data_dir = Path(data_dir)
        
        self.docs_dir = self.data_dir / "documents"
        self._ensure_directories()

    @staticmethod
    def _get_project_root() -> Path:
        current_file = Path(__file__).resolve()
        return current_file.parent.parent.parent

    @staticmethod
    def _get_default_data_dir() -> Path:
        return DocumentStore._get_project_root() / "data"

    def _ensure_directories(self):
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.docs_dir.mkdir(parents=True, exist_ok=True)

    def _get_doc_path(self, doc_id: str) -> Path:
        return self.docs_dir / f"{doc_id}.json"

    def save(self, document: Document) -> None:
        doc_path = self._get_doc_path(document.doc_id)
        with open(doc_path, "w", encoding="utf-8") as f:
            json.dump(document.to_dict(), f, ensure_ascii=False, indent=2)

    def load(self, doc_id: str) -> Document:
        doc_path = self._get_doc_path(doc_id)
        if not doc_path.exists():
            raise DocumentNotFoundError(f"文档 {doc_id} 不存在")
        
        with open(doc_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return Document.from_dict(data)

    def list_all(self) -> List[Document]:
        documents = []
        for doc_file in self.docs_dir.glob("*.json"):
            with open(doc_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                documents.append(Document.from_dict(data))
        return documents

    def delete(self, doc_id: str) -> bool:
        doc_path = self._get_doc_path(doc_id)
        if doc_path.exists():
            doc_path.unlink()
            return True
        return False

    def exists(self, doc_id: str) -> bool:
        return self._get_doc_path(doc_id).exists()
