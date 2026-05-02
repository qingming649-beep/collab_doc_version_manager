import argparse
import os
import sys
import tempfile
from datetime import datetime
from typing import Optional

from src.core.version_manager import VersionManager
from src.core.diff_utils import DiffUtils
from src.models.document import DocumentNotFoundError


def format_datetime(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def cmd_create(args):
    manager = VersionManager()
    
    if manager.document_exists(args.doc_id):
        print(f"错误: 文档 '{args.doc_id}' 已存在")
        sys.exit(1)
    
    content = ""
    if args.content:
        content = args.content
    elif args.file:
        with open(args.file, "r", encoding="utf-8") as f:
            content = f.read()
    elif args.edit:
        content = edit_with_editor("")
    
    try:
        document = manager.create_document(
            doc_id=args.doc_id,
            title=args.title,
            author=args.author,
            content=content,
            message=args.message or "创建文档",
        )
        print(f"文档创建成功!")
        print(f"  ID: {document.doc_id}")
        print(f"  标题: {document.title}")
        print(f"  作者: {args.author}")
        print(f"  当前版本: {document.current_version_id[:8]}")
    except Exception as e:
        print(f"创建文档失败: {e}")
        sys.exit(1)


def cmd_list(args):
    manager = VersionManager()
    documents = manager.list_documents()
    
    if not documents:
        print("暂无文档")
        return
    
    print(f"共有 {len(documents)} 个文档:")
    print("-" * 80)
    for doc in documents:
        current_version = doc.current_version
        print(f"ID: {doc.doc_id}")
        print(f"  标题: {doc.title}")
        print(f"  版本数: {len(doc.versions)}")
        print(f"  当前版本: {doc.current_version_id[:8] if doc.current_version_id else 'N/A'}")
        if current_version:
            print(f"  最新作者: {current_version.author}")
            print(f"  最近更新: {format_datetime(doc.updated_at)}")
        print("-" * 80)


def cmd_show(args):
    manager = VersionManager()
    
    try:
        if args.version_id:
            version = manager.get_version(args.doc_id, args.version_id)
            if version is None:
                print(f"错误: 版本 '{args.version_id}' 不存在")
                sys.exit(1)
            print(f"文档: {args.doc_id}")
            print(f"版本: {version.version_id[:8]}")
            print(f"作者: {version.author}")
            print(f"时间: {format_datetime(version.created_at)}")
            print(f"备注: {version.message}")
            print("-" * 80)
            print(version.content if version.content else "(空)")
        else:
            document = manager.get_document(args.doc_id)
            current_version = document.current_version
            print(f"文档: {document.doc_id}")
            print(f"标题: {document.title}")
            print(f"版本总数: {len(document.versions)}")
            if current_version:
                print(f"当前版本: {current_version.version_id[:8]}")
                print(f"作者: {current_version.author}")
                print(f"更新时间: {format_datetime(current_version.created_at)}")
                print(f"备注: {current_version.message}")
            print("-" * 80)
            print(document.current_content if document.current_content else "(空)")
    except DocumentNotFoundError as e:
        print(f"错误: {e}")
        sys.exit(1)


def cmd_save(args):
    manager = VersionManager()
    
    try:
        if not manager.document_exists(args.doc_id):
            print(f"错误: 文档 '{args.doc_id}' 不存在")
            sys.exit(1)
        
        current_version = manager.get_current_version(args.doc_id)
        current_content = current_version.content if current_version else ""
        
        content = ""
        if args.content:
            content = args.content
        elif args.file:
            with open(args.file, "r", encoding="utf-8") as f:
                content = f.read()
        elif args.edit:
            content = edit_with_editor(current_content)
        else:
            print("请使用 -c/--content, -f/--file, 或 -e/--edit 提供内容")
            sys.exit(1)
        
        new_version = manager.save_version(
            doc_id=args.doc_id,
            content=content,
            author=args.author,
            message=args.message or "保存新版本",
        )
        print(f"新版本保存成功!")
        print(f"  版本ID: {new_version.version_id[:8]}")
        print(f"  作者: {new_version.author}")
        print(f"  备注: {new_version.message}")
        
        if current_version:
            old_content = current_version.content
            added, removed, changed = DiffUtils.get_change_summary(old_content, content)
            if added > 0 or removed > 0 or changed > 0:
                print(f"  变更: +{added} 行, -{removed} 行")
        
    except DocumentNotFoundError as e:
        print(f"错误: {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"错误: {e}")
        sys.exit(1)


def cmd_history(args):
    manager = VersionManager()
    
    try:
        history = manager.get_history(args.doc_id)
        document = manager.get_document(args.doc_id)
        
        print(f"文档: {document.doc_id}")
        print(f"标题: {document.title}")
        print(f"版本数: {len(history)}")
        print("-" * 80)
        
        for i, version in enumerate(history, 1):
            is_current = version.version_id == document.current_version_id
            marker = " * " if is_current else "   "
            print(f"{marker}[{i}] 版本: {version.version_id[:8]}")
            print(f"      作者: {version.author}")
            print(f"      时间: {format_datetime(version.created_at)}")
            if version.message:
                print(f"      备注: {version.message}")
            if version.parent_id:
                print(f"      父版本: {version.parent_id[:8]}")
        
        print("-" * 80)
        print("* 表示当前版本")
        
    except DocumentNotFoundError as e:
        print(f"错误: {e}")
        sys.exit(1)


def cmd_diff(args):
    manager = VersionManager()
    diff_utils = DiffUtils()
    
    try:
        document = manager.get_document(args.doc_id)
        
        old_version = None
        new_version = None
        
        if args.old_version:
            old_version = manager.get_version(args.doc_id, args.old_version)
            if old_version is None:
                print(f"错误: 旧版本 '{args.old_version}' 不存在")
                sys.exit(1)
        else:
            if len(document.versions) < 2:
                print("错误: 文档至少需要两个版本才能比较")
                sys.exit(1)
            sorted_versions = sorted(document.versions, key=lambda v: v.created_at)
            old_version = sorted_versions[-2]
        
        if args.new_version:
            new_version = manager.get_version(args.doc_id, args.new_version)
            if new_version is None:
                print(f"错误: 新版本 '{args.new_version}' 不存在")
                sys.exit(1)
        else:
            new_version = document.current_version
        
        old_content = old_version.content if old_version else ""
        new_content = new_version.content if new_version else ""
        
        if not args.quiet:
            if old_version and new_version:
                print(f"比较版本 {old_version.version_id[:8]} -> {new_version.version_id[:8]}")
                print(f"  {old_version.author} ({format_datetime(old_version.created_at)})")
                print(f"  -> {new_version.author} ({format_datetime(new_version.created_at)})")
                print("-" * 80)
        
        format_type = args.format or "unified"
        diff_result = DiffUtils.compare_versions(
            old_version, new_version, format_type=format_type, context_lines=args.context or 3
        )
        
        if diff_result:
            print(diff_result)
        else:
            print("两个版本内容相同")
        
        if not args.quiet:
            added, removed, changed = DiffUtils.get_change_summary(old_content, new_content)
            print("-" * 80)
            print(f"变更统计: +{added} 行, -{removed} 行, ~{changed} 处修改")
            
    except DocumentNotFoundError as e:
        print(f"错误: {e}")
        sys.exit(1)


def cmd_rollback(args):
    manager = VersionManager()
    
    try:
        document = manager.get_document(args.doc_id)
        
        target_version_id = args.version_id
        if target_version_id and len(target_version_id) < 10:
            for v in document.versions:
                if v.version_id.startswith(target_version_id):
                    target_version_id = v.version_id
                    break
        
        if not document.get_version(target_version_id):
            print(f"错误: 版本 '{args.version_id}' 不存在")
            sys.exit(1)
        
        if document.current_version_id == target_version_id:
            print("错误: 当前已处于目标版本")
            sys.exit(1)
        
        new_version = manager.rollback_to_version(
            doc_id=args.doc_id,
            version_id=target_version_id,
            author=args.author,
            message=args.message or "",
        )
        
        print(f"回滚成功!")
        print(f"  新生成版本: {new_version.version_id[:8]}")
        print(f"  作者: {new_version.author}")
        print(f"  备注: {new_version.message}")
        
    except DocumentNotFoundError as e:
        print(f"错误: {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"错误: {e}")
        sys.exit(1)


def edit_with_editor(initial_content: str) -> str:
    editor = os.environ.get("EDITOR", "notepad" if sys.platform == "win32" else "vim")
    
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write(initial_content)
        temp_path = f.name
    
    try:
        os.system(f"{editor} {temp_path}")
        with open(temp_path, "r", encoding="utf-8") as f:
            return f.read()
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def main():
    parser = argparse.ArgumentParser(
        prog="doc-version",
        description="多人协作文档版本管理器 - 命令行工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    
    subparsers = parser.add_subparsers(title="可用命令", dest="command")
    
    create_parser = subparsers.add_parser("create", help="创建新文档")
    create_parser.add_argument("doc_id", help="文档唯一标识")
    create_parser.add_argument("title", help="文档标题")
    create_parser.add_argument("-a", "--author", required=True, help="作者名称")
    create_parser.add_argument("-c", "--content", help="文档内容")
    create_parser.add_argument("-f", "--file", help="从文件读取内容")
    create_parser.add_argument("-e", "--edit", action="store_true", help="使用编辑器编辑内容")
    create_parser.add_argument("-m", "--message", help="版本备注")
    create_parser.set_defaults(func=cmd_create)
    
    list_parser = subparsers.add_parser("list", help="列出所有文档")
    list_parser.set_defaults(func=cmd_list)
    
    show_parser = subparsers.add_parser("show", help="显示文档内容")
    show_parser.add_argument("doc_id", help="文档ID")
    show_parser.add_argument("-v", "--version-id", help="指定版本ID (默认显示当前版本)")
    show_parser.set_defaults(func=cmd_show)
    
    save_parser = subparsers.add_parser("save", help="保存新版本")
    save_parser.add_argument("doc_id", help="文档ID")
    save_parser.add_argument("-a", "--author", required=True, help="作者名称")
    save_parser.add_argument("-c", "--content", help="新内容")
    save_parser.add_argument("-f", "--file", help="从文件读取新内容")
    save_parser.add_argument("-e", "--edit", action="store_true", help="使用编辑器编辑内容")
    save_parser.add_argument("-m", "--message", help="版本备注")
    save_parser.set_defaults(func=cmd_save)
    
    history_parser = subparsers.add_parser("history", help="查看版本历史")
    history_parser.add_argument("doc_id", help="文档ID")
    history_parser.set_defaults(func=cmd_history)
    
    diff_parser = subparsers.add_parser("diff", help="比较版本差异")
    diff_parser.add_argument("doc_id", help="文档ID")
    diff_parser.add_argument("-o", "--old-version", help="旧版本ID (默认倒数第二个版本)")
    diff_parser.add_argument("-n", "--new-version", help="新版本ID (默认当前版本)")
    diff_parser.add_argument("-f", "--format", choices=["unified", "ndiff", "side-by-side", "html"], default="unified", help="输出格式")
    diff_parser.add_argument("-c", "--context", type=int, default=3, help="上下文行数")
    diff_parser.add_argument("-q", "--quiet", action="store_true", help="简洁输出")
    diff_parser.set_defaults(func=cmd_diff)
    
    rollback_parser = subparsers.add_parser("rollback", help="回滚到指定版本")
    rollback_parser.add_argument("doc_id", help="文档ID")
    rollback_parser.add_argument("version_id", help="要回滚到的版本ID")
    rollback_parser.add_argument("-a", "--author", required=True, help="操作者名称")
    rollback_parser.add_argument("-m", "--message", help="版本备注")
    rollback_parser.set_defaults(func=cmd_rollback)
    
    args = parser.parse_args()
    
    if args.command is None:
        parser.print_help()
        sys.exit(0)
    
    args.func(args)


if __name__ == "__main__":
    main()
