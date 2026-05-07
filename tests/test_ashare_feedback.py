import json
import unittest

from ashare_feedback import build_quote_url, normalize_symbol, parse_tencent_quotes, quotes_to_json


class AShareFeedbackTest(unittest.TestCase):
    def test_normalize_symbol_variants(self):
        self.assertEqual(normalize_symbol("600519"), "sh600519")
        self.assertEqual(normalize_symbol("600519.SH"), "sh600519")
        self.assertEqual(normalize_symbol("SH600519"), "sh600519")
        self.assertEqual(normalize_symbol("000001.SZ"), "sz000001")
        self.assertEqual(normalize_symbol("sz000001"), "sz000001")

    def test_build_quote_url(self):
        self.assertEqual(build_quote_url(["600519", "000001.SZ"]), "https://qt.gtimg.cn/q=sh600519,sz000001")

    def test_parse_tencent_quotes(self):
        raw = (
            'v_sh600519="1~贵州茅台~600519~1688.00~1668.00~1670.00~12345~0~0~1687.90~10~'
            '1687.80~20~1687.70~30~1687.60~40~1687.50~50~1688.10~11~1688.20~22~1688.30~33~'
            '1688.40~44~1688.50~55~0~20260507103045~20.00~1.1990~1699.00~1660.00~1688.00/12345/2083836000~'
            '12345~208383.60~0.12~28.50~0~1699.00~1660.00~2.34~28000.00~28000.00~1.50~1834.80~1501.20";'
        )

        quotes = parse_tencent_quotes(raw)

        self.assertEqual(len(quotes), 1)
        quote = quotes[0]
        self.assertEqual(quote.symbol, "600519")
        self.assertEqual(quote.market_symbol, "sh600519")
        self.assertEqual(quote.name, "贵州茅台")
        self.assertEqual(quote.last_price, 1688.00)
        self.assertEqual(quote.price_change, 20.0)
        self.assertEqual(quote.percent_change, 1.199)
        self.assertEqual(quote.quote_time, "2026-05-07 10:30:45")
        self.assertEqual(quote.amount_yuan, 2083836000.0)

    def test_quotes_to_json(self):
        quotes = parse_tencent_quotes(
            'v_sz000001="51~平安银行~000001~10.00~9.50~9.60~100~0~0~9.99~1~0~0~0~0~0~0~0~0~0~10.01~1~0~0~0~0~0~0~0~0~0~20260507103045~0.50~5.2632~10.10~9.40~10.00/100/100000~100~10.00~0.01~5.00~0~10.10~9.40~0.10~1000.00~1000.00~1.00~11.00~9.00";'
        )
        payload = json.loads(quotes_to_json(quotes))
        self.assertEqual(payload["quotes"][0]["symbol"], "000001")
        self.assertIn("generated_at", payload)


if __name__ == "__main__":
    unittest.main()
