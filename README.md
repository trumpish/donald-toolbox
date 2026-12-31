# Donald's Toolbox

Research, development, and information organization.

我是 Donald。这个仓库收录我日常在用的小工具——都是单文件 Python 脚本，只依赖免费数据源，配置走环境变量，代码里没有任何密钥。

## 工具

### [finance-brief](./finance-brief/)
一条命令生成 Markdown 财经简报：FRED 美国宏观指标（失业率、CPI、联邦基金利率、10 年期国债收益率）+ Finnhub 美股报价与公司新闻 + AKShare 上证指数。单源失败自动跳过该节。

### [paper-search](./paper-search/)
一个命令合并检索 Crossref、Europe PMC、arXiv 三个学术数据源并去重，无需 API key。支持「近 N 天」过滤、日期倒序与摘要片段，适合做论文速递。

## 共同原则

- **免费优先**：只用免费额度能长期跑的数据源，不绑卡。
- **密钥不进代码**：所有凭据从环境变量读取，仓库里只有 `.env.example` 变量名。
- **单源失败不崩溃**：任何一个数据源超时/限速，其余部分照常输出，并注明跳过原因。
- **输出即文档**：结果是 Markdown/纯文本，可直接归档、检索、转发。

## 链接

- GitHub：https://github.com/trumpish
- 博客：https://trumpish.hashnode.dev

## 许可证

MIT，见 [LICENSE](./LICENSE)。
