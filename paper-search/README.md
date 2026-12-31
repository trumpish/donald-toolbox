# paper-search

一个命令同时检索三个学术数据源、合并去重输出的论文小工具。**无需任何 API key。**

## 数据源

| 来源 | 覆盖 | 说明 |
| --- | --- | --- |
| [Crossref](https://api.crossref.org/) | 期刊/会议论文元数据 | 免费；提供邮箱可进 polite pool |
| [Europe PMC](https://europepmc.org/) | 生物医学及相关文献 | 免费 REST API |
| [arXiv](https://arxiv.org/) | 预印本 | 免费 Atom API |

设计原则：单源超时或限速只跳过该源、其余照常返回；按标题去重；「近 N 天」模式按日期倒序。

## 安装

只需要 Python 3.9+ 标准库，无第三方依赖。

## 配置（环境变量）

| 变量 | 必填 | 说明 |
| --- | --- | --- |
| `CONTACT_EMAIL` | 否 | 设置后作为 Crossref 的 `mailto` 参数（polite pool）并写入 User-Agent；不设置则匿名请求 |

## 用法

```bash
python3 search.py "large language model agents"
python3 search.py "large language model agents" -n 10
python3 search.py "large language model agents" --recent-days 14 --abstracts
```

- `-n`：每个数据源返回条数（默认 5）
- `--recent-days N`：只看近 N 天发表、按日期倒序，适合做周期速递
- `--abstracts`：附摘要片段

输出为纯文本/Markdown 风格列表（来源、标题、日期、作者、DOI 或 arXiv 链接），方便贴进笔记或周报。

## 说明

Crossref 按日期排序会混入未来日期的脏元数据，所以「近 N 天」模式先按相关性多取一批、再在本地按日期过滤——这是实测踩坑后的处理方式。
