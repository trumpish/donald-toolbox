# finance-brief

一份命令生成的 Markdown 财经简报：美国宏观指标、美股报价与公司新闻、A股指数，全部来自免费数据源。

## 数据源

| 板块 | 来源 | 说明 |
| --- | --- | --- |
| 美国失业率、CPI、联邦基金利率、10 年期国债收益率 | [FRED](https://fred.stlouisfed.org/) | 美联储圣路易斯分行官方数据，免费 API key |
| SPY / QQQ / AAPL / NVDA 报价、AAPL / NVDA 公司新闻标题 | [Finnhub](https://finnhub.io/) | 免费档 60 次/分钟 |
| 上证指数 | [AKShare](https://akshare.akfamily.xyz/) | 开源 Python 库，无需 key（可选依赖） |

设计原则：单源失败只跳过该节、不整份崩溃；没有 key 的板块自动跳过并注明。

## 安装

需要 Python 3.9+。核心功能只用标准库；A股板块需要 AKShare（可选）：

```bash
pip install akshare   # 可选，不装则跳过 A股板块
```

## 配置（环境变量）

| 变量 | 必填 | 说明 |
| --- | --- | --- |
| `FRED_API_KEY` | 否 | 在 https://fred.stlouisfed.org/docs/api/api_key.html 免费申请；不填则跳过宏观板块 |
| `FINNHUB_API_KEY` | 否 | 在 https://finnhub.io/register 免费注册获取；不填则跳过美股与新闻板块 |
| `BRIEF_TIMEZONE` | 否 | 行情时间戳时区，默认 `Asia/Shanghai` |

复制 `.env.example` 为 `.env` 填入自己的 key 后，用你习惯的方式加载环境变量（脚本本身只读环境变量，不读 `.env` 文件）。**不要把真实 key 提交进任何仓库。**

## 用法

```bash
FRED_API_KEY=你的key FINNHUB_API_KEY=你的key python3 brief.py
python3 brief.py --out brief.md   # 写入文件
```

输出为 Markdown，可直接贴进笔记、博客或定时任务的汇报里。

## 说明

仅为公开数据汇总，不构成投资建议。周末/假日行情为最近一个交易日收盘价；宏观数据为各序列最新一期并附前值与日期。
