"""可运行主流程示例：strategy -> signal -> risk -> execution。"""
from pathlib import Path

from quant_system.backtest.simple_backtest import run_vector_backtest
from quant_system.broker.sim_broker import SimBroker
from quant_system.config.settings import RiskConfig, RuntimeConfig
from quant_system.data.data_feed import CSVDataFeed, build_demo_data
from quant_system.execution.execution_engine import ExecutionEngine
from quant_system.factors.indicators import attach_indicators
from quant_system.monitor.logger import get_logger
from quant_system.risk.risk_engine import PortfolioState, RiskEngine
from quant_system.strategy.momentum_strategy import SMACrossStrategy


def bootstrap_demo_csv(csv_path: str) -> None:
    """生成演示行情文件，便于在无外部数据源时本地快速验证。"""
    path = Path(csv_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    build_demo_data().to_csv(path, index=False)


def run_once(symbol: str = "000001.SZ") -> None:
    """执行一轮策略计算和交易决策。

    关键边界：
    1) 策略仅产出 Signal，不直接下单；
    2) 所有交易必须先过 RiskEngine；
    3) ExecutionEngine 是唯一订单出口。
    """
    logger = get_logger()

    # 运行期配置：实盘时可改为环境变量读取
    runtime = RuntimeConfig()
    risk_engine = RiskEngine(RiskConfig())

    # 当前为模拟券商，替换成 QMTBroker 后可接实盘
    broker = SimBroker()
    execution = ExecutionEngine(broker, runtime)

    csv_path = "quant_system/data/demo_ohlcv.csv"
    bootstrap_demo_csv(csv_path)
    feed = CSVDataFeed(csv_path)

    # 1) 数据层 -> 2) 因子层
    hist = feed.history(symbol)
    factored = attach_indicators(hist)

    # 3) 策略层：只产出 Signal
    strategy = SMACrossStrategy(symbol)
    signal = strategy.generate_signal(factored)

    if not signal:
        logger.info("无交易信号")
        return

    # 模拟组合状态：实盘时应来自账户实时查询
    snapshot = feed.latest_snapshot(symbol)
    state = PortfolioState(
        equity=runtime.initial_cash,
        cash=runtime.initial_cash,
        daily_pnl=-1000,
        positions={symbol: 0},
        position_value={symbol: 0.0},
    )

    # 4) 风控层：未通过则拒单
    ok, reason = risk_engine.validate(signal, snapshot, state)
    if not ok:
        logger.warning("信号被风控拒绝: %s", reason)
        return

    # 5) 执行层：唯一订单出口
    oid = execution.execute(signal, reason)
    logger.info("订单提交成功: %s", oid)

    # 6) 回测层（演示）：与策略指标复用，验证研究-交易一致性
    result = run_vector_backtest(factored.dropna().reset_index(drop=True))
    logger.info(
        "回测结果 annual=%.2f%% max_dd=%.2f%% sharpe=%.2f",
        result.annual_return * 100,
        result.max_drawdown * 100,
        result.sharpe,
    )


if __name__ == "__main__":
    run_once()
