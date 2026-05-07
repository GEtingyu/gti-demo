# A 股及时数据反馈工具

本仓库提供一个零第三方依赖的 Python 命令行脚本，用于快速获取中国 A 股行情参数并以 JSON 输出，便于接入看板、定时任务或其他自动化流程。

## 功能

- 支持常见代码格式：`600519`、`600519.SH`、`SH600519`、`000001.SZ`、`sz000001`。
- 自动识别沪市与深市代码前缀。
- 输出最新价、昨收、开盘、最高、最低、成交量、成交额、买一、卖一、换手率、市盈率、涨跌额、涨跌幅、行情时间等参数。
- 支持 `--watch` 周期刷新，适合做“及时反馈”。
- 仅使用 Python 标准库，方便部署。

## 使用方法

```bash
python ashare_feedback.py 600519 000001.SZ sh000001 --pretty
```

周期刷新：

```bash
python ashare_feedback.py --watch 5 600519 000001
```

示例输出结构：

```json
{
  "generated_at": "2026-05-07T00:00:00Z",
  "quotes": [
    {
      "symbol": "600519",
      "market_symbol": "sh600519",
      "name": "贵州茅台",
      "last_price": 0.0,
      "previous_close": 0.0,
      "open_price": 0.0,
      "high": 0.0,
      "low": 0.0,
      "volume_lots": 0,
      "amount_yuan": 0.0,
      "bid_price": 0.0,
      "ask_price": 0.0,
      "turnover_rate_percent": 0.0,
      "pe_ratio": 0.0,
      "price_change": 0.0,
      "percent_change": 0.0,
      "quote_time": "2026-05-07 09:30:00",
      "source": "Tencent qt.gtimg.cn"
    }
  ]
}
```

> 注意：公共行情接口可能存在延迟、限流或字段调整；生产环境建议增加缓存、重试、监控告警，并遵守数据源使用条款。
