# 多人协作文档版本管理器

一个支持版本控制、历史回溯、差异比较的文档管理系统。当前版本为本地命令行版，数据使用 JSON 存储。

## 功能特性

- ✅ **创建文档** - 支持多种方式输入内容
- ✅ **保存版本** - 每次修改自动创建新版本，记录作者和备注
- ✅ **版本历史** - 查看完整的变更历史和版本树
- ✅ **差异比较** - 支持 unified/ndiff/html 多种 diff 格式
- ✅ **版本回滚** - 回滚时创建新版本而非删除历史，保留完整审计轨迹
- 🔮 **未来扩展** - Web 界面、多人协作冲突处理、实时编辑

## 项目结构

```
collab_doc_version_manager/
├── main.py                    # 命令行入口
├── README.md                  # 本文档
├── data/                      # 数据存储目录（自动创建）
│   └── documents/             # JSON 格式的文档数据
│       ├── doc1.json
│       └── doc2.json
├── src/
│   ├── __init__.py
│   ├── models/
│   │   ├── __init__.py
│   │   └── document.py        # 数据模型: Document, Version
│   ├── store/
│   │   ├── __init__.py
│   │   └── document_store.py  # JSON 持久化层
│   ├── core/
│   │   ├── __init__.py
│   │   ├── version_manager.py # 版本管理核心逻辑
│   │   └── diff_utils.py      # 差异比较（基于 Python 标准库 difflib）
│   └── cli/
│       ├── __init__.py
│       └── cli.py             # 命令行解析
└── tests/
    ├── __init__.py
    └── test_version_manager.py # 单元测试
```

## 数据存储位置

默认情况下，数据存储在**项目根目录**下的 `data/documents/` 文件夹中：

- 项目根目录：包含 `main.py` 的目录
- 数据目录：`<项目根目录>/data/documents/`
- 每个文档存储为一个独立的 JSON 文件：`<doc_id>.json`

路径定位优先级：
1. 从 `src/store/document_store.py` 向上查找 3 层（即项目根目录）
2. 检查当前工作目录是否有 `main.py`
3. 遍历文件路径的所有父目录查找 `main.py`
4. 回退到当前工作目录下的 `data` 文件夹

### 自定义数据目录

可以在代码中通过 `DocumentStore(data_dir="/path/to/custom")` 自定义存储位置。

## 安装与运行

### 环境要求

- Python 3.9+
- 无需额外依赖（使用 Python 标准库）

### 快速开始

```bash
# 进入项目目录
cd collab_doc_version_manager

# 查看帮助
python main.py --help
```

## 命令详解

### 创建文档

```bash
# 方式1：直接指定内容
python main.py create mydoc "我的文档" -a "张三" -c "文档初始内容" -m "创建文档"

# 方式2：从文件读取
python main.py create mydoc "我的文档" -a "张三" -f /path/to/content.txt

# 方式3：打开编辑器编辑（支持 EDITOR 环境变量）
python main.py create mydoc "我的文档" -a "张三" -e
```

参数说明：
- `doc_id`：文档唯一标识，后续操作都需要此 ID
- `title`：文档标题
- `-a/--author`：作者名称（必填）
- `-c/--content`：文档内容
- `-f/--file`：从文件读取内容
- `-e/--edit`：使用系统编辑器编辑
- `-m/--message`：版本备注

### 列出所有文档

```bash
python main.py list
```

显示文档 ID、标题、版本数、当前版本、最新作者、最近更新时间。

### 查看文档内容

```bash
# 查看当前版本
python main.py show mydoc

# 查看指定历史版本
python main.py show mydoc -v abc123def
```

### 保存新版本

```bash
# 方式1：直接指定内容
python main.py save mydoc -a "李四" -c "修改后的内容" -m "修复了拼写错误"

# 方式2：从文件读取
python main.py save mydoc -a "李四" -f new_version.txt

# 方式3：在当前内容基础上编辑
python main.py save mydoc -a "李四" -e
```

> 注意：如果内容未发生变化，会报错提示无需保存新版本。

### 查看版本历史

```bash
python main.py history mydoc
```

输出示例：
```
文档: mydoc
标题: 我的文档
版本数: 3
--------------------------------------------------------------------------------
 * [1] 版本: f232a3ad
      作者: 管理员
      时间: 2026-05-02 11:22:18
      备注: 回滚到初始版本
      父版本: 1c65737b
   [2] 版本: 1c65737b
      作者: 李四
      时间: 2026-05-02 11:21:39
      备注: 李四修改了文档
      父版本: 18877c10
   [3] 版本: 18877c10
      作者: 张三
      时间: 2026-05-02 11:20:40
      备注: 初始版本
--------------------------------------------------------------------------------
* 表示当前版本
```

### 比较版本差异

```bash
# 比较最近两个版本
python main.py diff mydoc

# 比较指定的两个版本
python main.py diff mydoc -o abc123 -n def456

# 指定输出格式
python main.py diff mydoc -f ndiff    # 逐行对比
python main.py diff mydoc -f unified  # unified 格式（默认）
python main.py diff mydoc -f html     # HTML 格式，适合 Web 展示

# 简洁输出
python main.py diff mydoc -q
```

unified 格式输出示例：
```
比较版本 18877c10 -> 1c65737b
  张三 (2026-05-02 11:20:40)
  -> 李四 (2026-05-02 11:21:39)
--------------------------------------------------------------------------------
--- 版本 18877c10 (张三)
+++ 版本 1c65737b (李四)
@@ -1,2 +1,3 @@
 这是第一版内容。
-包含两行。
+修改了第二行。
+新增第三行。
--------------------------------------------------------------------------------
变更统计: +0 行, -0 行, ~1 处修改
```

### 回滚到指定版本

```bash
# 回滚到指定版本（会创建一个新版本，历史记录不会丢失）
python main.py rollback mydoc abc123def -a "管理员" -m "回滚到稳定版本"
```

> 重要设计：回滚操作**不会删除**任何历史版本，而是创建一个内容与目标版本相同的新版本。这样可以：
> 1. 保留完整的操作审计轨迹
> 2. 支持"回滚回滚"的操作
> 3. 多人协作时不会丢失他人的修改

## 运行测试

项目包含两种测试：
- **单元测试** (`test_version_manager.py`)：直接调用 Python API
- **集成测试** (`test_cli_flow.py`)：通过 subprocess 调用 `main.py` 模拟真实用户操作

### 安装测试依赖

```bash
pip install pytest
```

### 运行测试

```bash
# 运行所有测试
pytest tests/ -v

# 只运行单元测试
pytest tests/test_version_manager.py -v

# 只运行 CLI 流程测试
pytest tests/test_cli_flow.py -v

# 生成覆盖率报告（需要安装 pytest-cov）
pytest tests/ --cov=src --cov-report=term-missing
```

### 测试覆盖的场景

#### 1. 单元测试 (`test_version_manager.py`)

| 测试类 | 覆盖内容 |
|--------|----------|
| `TestDocumentStore` | 默认路径正确性、自定义目录、保存/加载、异常处理、列表、删除 |
| `TestVersionManager` | 创建文档、保存版本、版本历史、**回滚验证**、列表删除 |
| `TestDiffUtils` | unified/ndiff/HTML 格式、变更统计、版本比较 |

#### 2. CLI 集成测试 (`test_cli_flow.py`)

核心测试场景：**完整用户流程验证**

```
创建文档 → 更新两次 → 查看历史(3个版本) → 回滚 → 再次查看历史(4个版本)
```

**关键验证点**：
- ✅ 回滚后版本数 **增加**（从 3 → 4），而不是减少
- ✅ 所有历史版本都保留（v1, v2, v3 都在）
- ✅ 新版本有独立的 version_id，内容与目标版本相同
- ✅ 新版本有自己的作者和备注信息
- ✅ 环境变量 `DOC_VERSION_DATA_DIR` 正确控制数据目录

其他覆盖场景：
- `test_list_and_show`：验证 list 和 show 命令
- `test_diff_command`：验证 diff 命令输出
- `test_error_cases`：错误场景（重复 ID、相同内容、回滚当前版本）
- `test_environment_variable_works`：验证环境变量隔离性

### 关于回滚的重要设计

测试中特别验证了版本管理的核心设计：

```
v1 (初始) --保存--> v2 --保存--> v3 (当前)
                                  |
                               回滚到 v1
                                  ↓
v1, v2, v3, v4(内容=v1)  ←  新增 v4，历史全部保留
```

**为什么这样设计？**
1. **审计友好**：永远知道谁在什么时候做了什么操作
2. **可恢复**：可以"回滚回滚"，没有操作是真正不可逆的
3. **协作友好**：多人编辑时不会因为某人回滚而丢失他人修改

## JSON 数据格式示例

每个文档存储为一个 JSON 文件，包含完整的版本历史：

```json
{
  "doc_id": "test-doc",
  "title": "测试文档",
  "current_version_id": "f232a3ad",
  "versions": [
    {
      "version_id": "18877c10",
      "content": "这是第一版内容。\n包含两行。",
      "author": "张三",
      "created_at": "2026-05-02T11:20:40.323436",
      "parent_id": null,
      "message": "初始版本"
    },
    {
      "version_id": "1c65737b",
      "content": "这是第一版内容。\n修改了第二行。\n新增第三行。",
      "author": "李四",
      "created_at": "2026-05-02T11:21:39.517510",
      "parent_id": "18877c10",
      "message": "李四修改了文档"
    },
    {
      "version_id": "f232a3ad",
      "content": "这是第一版内容。\n包含两行。",
      "author": "管理员",
      "created_at": "2026-05-02T11:22:18.448818",
      "parent_id": "1c65737b",
      "message": "回滚到初始版本"
    }
  ],
  "created_at": "2026-05-02T11:20:40.323436",
  "updated_at": "2026-05-02T11:22:18.448818"
}
```

### 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `version_id` | string | 版本唯一标识（SHA256 前 8 位） |
| `content` | string | 文档内容 |
| `author` | string | 作者/修改者 |
| `created_at` | string | ISO 格式时间戳 |
| `parent_id` | string/null | 父版本 ID，用于构建版本树 |
| `message` | string | 版本备注/提交信息 |

## 未来扩展规划

### 1. Web 界面

```
src/
└── web/
    ├── app.py          # Flask/FastAPI 应用
    ├── templates/      # HTML 模板
    │   ├── index.html
    │   ├── document.html
    │   ├── diff.html
    │   └── history.html
    └── static/         # CSS/JS 静态资源
```

API 设计示例：
- `GET /api/documents` - 文档列表
- `POST /api/documents` - 创建文档
- `GET /api/documents/<doc_id>` - 获取文档
- `PUT /api/documents/<doc_id>` - 保存新版本
- `GET /api/documents/<doc_id>/history` - 版本历史
- `GET /api/documents/<doc_id>/diff?v1=xxx&v2=xxx` - 版本比较
- `POST /api/documents/<doc_id>/rollback` - 回滚版本

### 2. 多人编辑冲突处理

当前 `Version` 类已有 `parent_id` 字段，天然支持版本图结构：

```
v1 -- v2 -- v3 (当前)
        \
         v2-bob (Bob 的并行修改)
```

冲突检测与合并策略：
- 乐观锁：保存时检查父版本是否仍是当前版本
- 自动合并：基于 difflib 的三路合并
- 手动解决：冲突标记 + Web 界面解决

### 3. 用户与权限

- 用户认证（密码/Token/OAuth）
- 文档级权限（读/写/管理）
- 操作日志审计

### 4. 数据库后端

当前使用 JSON 文件存储，可扩展支持：
- SQLite（单文件，适合桌面版）
- PostgreSQL/MySQL（服务端多人协作）

## 许可证

MIT License
