import os
import subprocess
import tempfile
import shutil
import json
import sys
from pathlib import Path

import pytest

project_root = Path(__file__).resolve().parent.parent
main_py = project_root / "main.py"


class TestCliFlow:
    def setup_method(self):
        self.test_dir = tempfile.mkdtemp()
        self.env = os.environ.copy()
        self.env["DOC_VERSION_DATA_DIR"] = str(self.test_dir)
        self.env["PYTHONPATH"] = str(project_root)
        
        self.python = sys.executable

    def teardown_method(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def _run_cli(self, *args, expect_success=True):
        cmd = [self.python, str(main_py)] + list(args)
        result = subprocess.run(
            cmd,
            env=self.env,
            capture_output=True,
            text=True,
            cwd=str(project_root),
        )
        
        if expect_success:
            assert result.returncode == 0, f"命令失败: {result.stderr}"
        
        return result

    def test_full_flow_create_update_rollback(self):
        """
        完整流程测试：
        1. 创建文档
        2. 更新两次
        3. 查看历史（验证版本数为 3）
        4. 回滚到旧版本
        5. 再次查看历史（验证版本数增加到 4，而非减少）
        """
        
        doc_id = "test-flow-doc"
        title = "流程测试文档"
        
        # === 步骤 1: 创建文档 ===
        result = self._run_cli(
            "create", doc_id, title,
            "-a", "创建者",
            "-c", "初始版本内容\n第二行",
            "-m", "创建文档"
        )
        assert "文档创建成功" in result.stdout
        assert doc_id in result.stdout
        
        # 验证 JSON 文件已创建
        doc_json = Path(self.test_dir) / "documents" / f"{doc_id}.json"
        assert doc_json.exists()
        
        with open(doc_json, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert data["doc_id"] == doc_id
        assert data["title"] == title
        assert len(data["versions"]) == 1
        v1_id = data["current_version_id"]
        v1_content = data["versions"][0]["content"]
        assert v1_content == "初始版本内容\n第二行"
        
        # === 步骤 2: 第一次更新 ===
        result = self._run_cli(
            "save", doc_id,
            "-a", "修改者A",
            "-c", "初始版本内容\n第二行被修改\n新增第三行",
            "-m", "修改第二行，新增第三行"
        )
        assert "新版本保存成功" in result.stdout
        
        with open(doc_json, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert len(data["versions"]) == 2
        v2_id = data["current_version_id"]
        assert v2_id != v1_id
        
        # === 步骤 3: 第二次更新 ===
        result = self._run_cli(
            "save", doc_id,
            "-a", "修改者B",
            "-c", "完全不同的内容\n只有一行了",
            "-m", "重大修改"
        )
        assert "新版本保存成功" in result.stdout
        
        with open(doc_json, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert len(data["versions"]) == 3
        v3_id = data["current_version_id"]
        assert v3_id != v2_id
        assert v3_id != v1_id
        
        # === 步骤 4: 查看历史，验证版本数为 3 ===
        result = self._run_cli("history", doc_id)
        assert "版本数: 3" in result.stdout
        
        # 检查历史输出中包含 3 个版本（使用更精确的模式，排除"父版本"）
        lines = result.stdout.split("\n")
        version_count = sum(1 for line in lines if "版本:" in line and "父版本:" not in line)
        assert version_count == 3
        
        # === 步骤 5: 回滚到 v1 ===
        result = self._run_cli(
            "rollback", doc_id, v1_id,
            "-a", "管理员",
            "-m", "回滚到初始版本"
        )
        assert "回滚成功" in result.stdout
        
        # === 步骤 6: 关键验证：历史版本数量应该是 4，而不是减少 ===
        with open(doc_json, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        assert len(data["versions"]) == 4, "回滚后版本数应该增加，而不是减少！"
        
        v4_id = data["current_version_id"]
        assert v4_id != v1_id, "新版本 ID 应该不同于 v1"
        assert v4_id != v2_id, "新版本 ID 应该不同于 v2"
        assert v4_id != v3_id, "新版本 ID 应该不同于 v3"
        
        current_version = None
        for v in data["versions"]:
            if v["version_id"] == v4_id:
                current_version = v
                break
        
        assert current_version is not None
        assert current_version["content"] == v1_content, "新版本内容应该与 v1 相同"
        assert current_version["author"] == "管理员", "新版本作者应该是执行回滚的人"
        assert "回滚" in current_version["message"]
        
        # 验证所有历史版本都还在
        version_ids = [v["version_id"] for v in data["versions"]]
        assert v1_id in version_ids, "v1 应该还在历史中"
        assert v2_id in version_ids, "v2 应该还在历史中"
        assert v3_id in version_ids, "v3 应该还在历史中"
        assert v4_id in version_ids, "v4 (回滚版本) 应该在历史中"
        
        # === 步骤 7: 再次查看命令行历史输出 ===
        result = self._run_cli("history", doc_id)
        assert "版本数: 4" in result.stdout, "命令行应该显示 4 个版本"
        
        lines = result.stdout.split("\n")
        version_count = sum(1 for line in lines if "版本:" in line and "父版本:" not in line)
        assert version_count == 4, "输出中应该有 4 个版本条目"

    def test_list_and_show(self):
        """测试 list 和 show 命令"""
        
        # 创建两个文档
        self._run_cli("create", "doc1", "文档一", "-a", "作者1", "-c", "内容1")
        self._run_cli("create", "doc2", "文档二", "-a", "作者2", "-c", "内容2")
        
        # 测试 list
        result = self._run_cli("list")
        assert "doc1" in result.stdout
        assert "doc2" in result.stdout
        assert "文档一" in result.stdout
        assert "文档二" in result.stdout
        
        # 测试 show 当前版本
        result = self._run_cli("show", "doc1")
        assert "doc1" in result.stdout
        assert "内容1" in result.stdout

    def test_diff_command(self):
        """测试 diff 命令"""
        
        # 创建并更新文档
        self._run_cli("create", "diff-doc", "Diff测试", "-a", "作者", "-c", "第一行\n第二行")
        self._run_cli("save", "diff-doc", "-a", "修改者", "-c", "第一行\n修改过的行\n新增行")
        
        # 测试 diff
        result = self._run_cli("diff", "diff-doc")
        assert "-第二行" in result.stdout or "-第二行" in result.stderr
        assert "+修改过的行" in result.stdout or "+修改过的行" in result.stderr

    def test_error_cases(self):
        """测试错误场景"""
        
        # 创建已存在的文档
        self._run_cli("create", "err-doc", "标题", "-a", "作者", "-c", "内容")
        result = self._run_cli(
            "create", "err-doc", "另一个标题", "-a", "作者2", "-c", "内容2",
            expect_success=False
        )
        assert result.returncode != 0
        assert "已存在" in result.stdout or "已存在" in result.stderr
        
        # 保存相同内容
        result = self._run_cli(
            "save", "err-doc", "-a", "作者", "-c", "内容",
            expect_success=False
        )
        assert result.returncode != 0
        assert "未发生变化" in result.stdout or "未发生变化" in result.stderr
        
        # 回滚到当前版本
        with open(Path(self.test_dir) / "documents" / "err-doc.json", "r", encoding="utf-8") as f:
            data = json.load(f)
        current_id = data["current_version_id"]
        
        result = self._run_cli(
            "rollback", "err-doc", current_id, "-a", "作者",
            expect_success=False
        )
        assert result.returncode != 0
        assert "已处于目标版本" in result.stdout or "已处于目标版本" in result.stderr

    def test_environment_variable_works(self):
        """验证环境变量确实控制了数据目录"""
        
        # 在环境变量指定的目录创建文档
        self._run_cli("create", "env-test", "环境变量测试", "-a", "作者", "-c", "内容")
        
        # 验证文件在测试目录
        test_file = Path(self.test_dir) / "documents" / "env-test.json"
        assert test_file.exists()
        
        # 验证不在默认项目目录
        default_data_dir = project_root / "data" / "documents"
        if default_data_dir.exists():
            default_file = default_data_dir / "env-test.json"
            assert not default_file.exists(), "文件不应该出现在默认数据目录"
