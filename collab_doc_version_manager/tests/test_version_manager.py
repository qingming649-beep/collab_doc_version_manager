import tempfile
import shutil
import os
import sys
from pathlib import Path
from datetime import datetime

import pytest

project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from src.models.document import Document, Version, DocumentNotFoundError
from src.store.document_store import DocumentStore
from src.core.version_manager import VersionManager
from src.core.diff_utils import DiffUtils


class TestDocumentStore:
    def setup_method(self):
        self.test_dir = tempfile.mkdtemp()

    def teardown_method(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_default_data_dir_relative_to_project(self):
        store = DocumentStore()
        expected_data_dir = project_root / "data"
        assert store.data_dir == expected_data_dir
        assert store.docs_dir == expected_data_dir / "documents"

    def test_custom_data_dir(self):
        custom_dir = Path(self.test_dir) / "custom_data"
        store = DocumentStore(data_dir=str(custom_dir))
        assert store.data_dir == custom_dir
        assert store.docs_dir == custom_dir / "documents"
        assert custom_dir.exists()
        assert (custom_dir / "documents").exists()

    def test_save_and_load_document(self):
        store = DocumentStore(data_dir=self.test_dir)
        
        now = datetime.now()
        version = Version(
            version_id="v1",
            content="测试内容",
            author="测试作者",
            created_at=now,
            parent_id=None,
            message="初始版本",
        )
        
        doc = Document(
            doc_id="test-doc",
            title="测试文档",
            current_version_id="v1",
            versions=[version],
            created_at=now,
            updated_at=now,
        )
        
        store.save(doc)
        
        doc_path = Path(self.test_dir) / "documents" / "test-doc.json"
        assert doc_path.exists()
        
        loaded_doc = store.load("test-doc")
        assert loaded_doc.doc_id == "test-doc"
        assert loaded_doc.title == "测试文档"
        assert loaded_doc.current_version_id == "v1"
        assert loaded_doc.current_content == "测试内容"

    def test_document_not_found(self):
        store = DocumentStore(data_dir=self.test_dir)
        
        with pytest.raises(DocumentNotFoundError) as exc_info:
            store.load("nonexistent-doc")
        
        assert "nonexistent-doc" in str(exc_info.value)

    def test_list_all_documents(self):
        store = DocumentStore(data_dir=self.test_dir)
        
        now = datetime.now()
        v1 = Version(version_id="v1", content="c1", author="a1", created_at=now)
        v2 = Version(version_id="v2", content="c2", author="a2", created_at=now)
        
        doc1 = Document(
            doc_id="doc1", title="文档1", current_version_id="v1",
            versions=[v1], created_at=now, updated_at=now
        )
        doc2 = Document(
            doc_id="doc2", title="文档2", current_version_id="v2",
            versions=[v2], created_at=now, updated_at=now
        )
        
        store.save(doc1)
        store.save(doc2)
        
        docs = store.list_all()
        assert len(docs) == 2
        doc_ids = {d.doc_id for d in docs}
        assert "doc1" in doc_ids
        assert "doc2" in doc_ids

    def test_exists_and_delete(self):
        store = DocumentStore(data_dir=self.test_dir)
        
        assert not store.exists("test-doc")
        
        now = datetime.now()
        v = Version(version_id="v1", content="c", author="a", created_at=now)
        doc = Document(
            doc_id="test-doc", title="t", current_version_id="v1",
            versions=[v], created_at=now, updated_at=now
        )
        store.save(doc)
        
        assert store.exists("test-doc")
        
        assert store.delete("test-doc")
        assert not store.exists("test-doc")
        
        assert not store.delete("nonexistent")


class TestVersionManager:
    def setup_method(self):
        self.test_dir = tempfile.mkdtemp()
        self.store = DocumentStore(data_dir=self.test_dir)
        self.manager = VersionManager(document_store=self.store)

    def teardown_method(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_create_document(self):
        doc = self.manager.create_document(
            doc_id="test-doc",
            title="测试文档",
            author="张三",
            content="初始内容\n第二行",
            message="创建文档",
        )
        
        assert doc.doc_id == "test-doc"
        assert doc.title == "测试文档"
        assert len(doc.versions) == 1
        assert doc.current_version is not None
        assert doc.current_version.author == "张三"
        assert doc.current_version.content == "初始内容\n第二行"
        assert doc.current_version.message == "创建文档"
        
        assert self.store.exists("test-doc")

    def test_create_document_duplicate_id(self):
        self.manager.create_document("doc1", "标题", "作者", "内容")
        
        with pytest.raises(ValueError) as exc_info:
            self.manager.create_document("doc1", "另一个标题", "另一个作者", "内容")
        
        assert "已存在" in str(exc_info.value)

    def test_save_new_version(self):
        self.manager.create_document(
            doc_id="doc1",
            title="文档",
            author="张三",
            content="版本1内容",
            message="v1",
        )
        
        v2 = self.manager.save_version(
            doc_id="doc1",
            content="版本2内容\n新增行",
            author="李四",
            message="李四的修改",
        )
        
        assert v2.author == "李四"
        assert v2.content == "版本2内容\n新增行"
        assert v2.message == "李四的修改"
        
        doc = self.manager.get_document("doc1")
        assert len(doc.versions) == 2
        assert doc.current_version_id == v2.version_id
        assert doc.current_version.parent_id == doc.versions[0].version_id

    def test_save_version_same_content(self):
        self.manager.create_document("doc1", "t", "a", "内容")
        
        with pytest.raises(ValueError) as exc_info:
            self.manager.save_version("doc1", "内容", "a2")
        
        assert "未发生变化" in str(exc_info.value)

    def test_get_history(self):
        self.manager.create_document("doc1", "t", "a1", "v1")
        self.manager.save_version("doc1", "v2", "a2")
        self.manager.save_version("doc1", "v3", "a3")
        
        history = self.manager.get_history("doc1")
        
        assert len(history) == 3
        assert history[0].content == "v3"
        assert history[1].content == "v2"
        assert history[2].content == "v1"
        
        for i in range(len(history) - 1):
            assert history[i].created_at >= history[i + 1].created_at

    def test_rollback_creates_new_version(self):
        self.manager.create_document(
            doc_id="doc1",
            title="t",
            author="a1",
            content="版本1的内容",
            message="v1",
        )
        doc = self.manager.get_document("doc1")
        v1_id = doc.current_version_id
        v1_content = doc.current_content
        
        self.manager.save_version(
            doc_id="doc1",
            content="版本2的内容，完全不同",
            author="a2",
            message="v2",
        )
        v2_id = self.manager.get_current_version("doc1").version_id
        
        rollback_version = self.manager.rollback_to_version(
            doc_id="doc1",
            version_id=v1_id,
            author="管理员",
            message="回滚到v1",
        )
        
        doc = self.manager.get_document("doc1")
        versions = doc.versions
        
        assert len(versions) == 3
        
        assert doc.current_version_id == rollback_version.version_id
        assert rollback_version.version_id != v1_id
        assert rollback_version.version_id != v2_id
        
        assert rollback_version.content == v1_content
        assert rollback_version.author == "管理员"
        assert "回滚" in rollback_version.message
        
        assert doc.get_version(v1_id) is not None
        assert doc.get_version(v2_id) is not None

    def test_rollback_same_version(self):
        self.manager.create_document("doc1", "t", "a", "内容")
        doc = self.manager.get_document("doc1")
        current_id = doc.current_version_id
        
        with pytest.raises(ValueError) as exc_info:
            self.manager.rollback_to_version("doc1", current_id, "a")
        
        assert "已处于目标版本" in str(exc_info.value)

    def test_rollback_nonexistent_version(self):
        self.manager.create_document("doc1", "t", "a", "内容")
        
        with pytest.raises(ValueError) as exc_info:
            self.manager.rollback_to_version("doc1", "nonexistent", "a")
        
        assert "不存在" in str(exc_info.value)

    def test_list_and_delete_documents(self):
        assert len(self.manager.list_documents()) == 0
        
        self.manager.create_document("d1", "t1", "a1", "c1")
        self.manager.create_document("d2", "t2", "a2", "c2")
        
        assert len(self.manager.list_documents()) == 2
        
        assert self.manager.delete_document("d1")
        assert len(self.manager.list_documents()) == 1
        assert self.manager.list_documents()[0].doc_id == "d2"
        
        assert not self.manager.delete_document("nonexistent")

    def test_get_version(self):
        self.manager.create_document("doc1", "t", "a", "v1")
        doc = self.manager.get_document("doc1")
        v1_id = doc.current_version_id
        
        self.manager.save_version("doc1", "v2", "a2")
        v2 = self.manager.get_current_version("doc1")
        
        v1 = self.manager.get_version("doc1", v1_id)
        assert v1 is not None
        assert v1.content == "v1"
        
        current = self.manager.get_current_version("doc1")
        assert current.version_id == v2.version_id


class TestDiffUtils:
    def test_compare_unified(self):
        old = "第一行\n第二行\n第三行"
        new = "第一行\n修改的行\n第三行\n新增行"
        
        diff = DiffUtils.compare_unified(old, new)
        
        assert "-第二行" in diff
        assert "+修改的行" in diff
        assert "+新增行" in diff

    def test_compare_ndiff(self):
        old = "行1\n行2"
        new = "行1\n行3"
        
        diff = DiffUtils.compare_ndiff(old, new)
        
        assert "- 行2" in diff
        assert "+ 行3" in diff

    def test_get_change_summary(self):
        old = "a\nb\nc"
        new = "a\nx\ny"
        
        added, removed, changed = DiffUtils.get_change_summary(old, new)
        
        assert added >= 0
        assert removed >= 0

    def test_compare_versions(self):
        now = datetime.now()
        v1 = Version(
            version_id="abc123",
            content="旧内容",
            author="作者1",
            created_at=now,
        )
        v2 = Version(
            version_id="def456",
            content="新内容",
            author="作者2",
            created_at=now,
        )
        
        diff = DiffUtils.compare_versions(v1, v2, format_type="unified")
        
        assert "abc123" in diff
        assert "def456" in diff
        assert "-旧内容" in diff
        assert "+新内容" in diff

    def test_compare_versions_html(self):
        now = datetime.now()
        v1 = Version(version_id="v1", content="a", author="a1", created_at=now)
        v2 = Version(version_id="v2", content="b", author="a2", created_at=now)
        
        html = DiffUtils.compare_versions(v1, v2, format_type="html")
        
        assert "<html" in html.lower() or "<!DOCTYPE" in html
