from datetime import datetime
from typing import Optional

import pandas as pd

from quant_system.utils.models import Signal


class SMACrossStrategy:
    """示例策略：短均线与长均线交叉 + RSI过滤。"""

    def __init__(self, symbol: str):
        self.symbol = symbol

    def generate_signal(self, df: pd.DataFrame) -> Optional[Signal]:
        """生成交易信号。

        规则说明：
        - 金叉 + RSI<70 => BUY
        - 死叉 + RSI>30 => SELL
        - 其余返回 None
        """
        if len(df) < 25:
            # 数据不足时不交易，避免指标未稳定
            return None

        latest = df.iloc[-1]
        prev = df.iloc[-2]

        golden_cross = prev["sma_fast"] <= prev["sma_slow"] and latest["sma_fast"] > latest["sma_slow"]
        dead_cross = prev["sma_fast"] >= prev["sma_slow"] and latest["sma_fast"] < latest["sma_slow"]

        if golden_cross and latest["rsi14"] < 70:
            return Signal(self.symbol, "BUY", float(latest["close"]), 1000, "sma_cross", datetime.now())

        if dead_cross and latest["rsi14"] > 30:
            return Signal(self.symbol, "SELL", float(latest["close"]), 1000, "sma_cross", datetime.now())

        return None
