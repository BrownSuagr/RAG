# 知识库样例（general）

将此处文件复制到运行时目录后索引：

```bash
cp -r samples/knowledge/general/* data/knowledge/general/
python scripts/milvus_reindex.py --all-sources
```

Windows PowerShell：

```powershell
Copy-Item samples\knowledge\general\* data\knowledge\general\ -Recurse -Force
```