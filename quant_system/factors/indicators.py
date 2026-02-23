import pandas as pd


def sma(series: pd.Series, window: int) -> pd.Series:
    return series.rolling(window).mean()


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    diff = close.diff()
    gain = diff.clip(lower=0).rolling(period).mean()
    loss = (-diff.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, 1e-9)
    return 100 - (100 / (1 + rs))


def attach_indicators(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["sma_fast"] = sma(out["close"], 5)
    out["sma_slow"] = sma(out["close"], 20)
    out["rsi14"] = rsi(out["close"], 14)
    return out
