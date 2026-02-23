# EasyXT-Quant System（个人可维护的 A 股短线量化架构）

> 目标：在 EasyXT 基础上，构建“单机可运行、模块化、强风控、可回测”的私募级工程化骨架。

## 1. 系统架构图（总体）

```text
┌─────────────────────────────────────────────────────────────┐
│                        Monitor Layer                        │
│   logging / metrics / alert / health-check / audit-trace   │
└─────────────────────────────────────────────────────────────┘
                              ▲
                              │
┌────────────┐   ┌──────────────┐   ┌──────────────┐   ┌───────────────┐
│ Data Layer │→→│ Factor Engine │→→│ Strategy Eng. │→→│  Signal Bus    │
│(csv/ak/qmt)│   │(TA/Alpha因子)│   │(多策略组合)   │   │标准Signal对象  │
└────────────┘   └──────────────┘   └──────────────┘   └───────┬───────┘
                                                                │
                                                        ┌───────▼───────┐
                                                        │  Risk Control  │
                                                        │ 仓位/滑点/异常价 │
                                                        │ 日亏/KillSwitch │
                                                        └───────┬───────┘
                                                                │
                                                        ┌───────▼───────┐
                                                        │ Execution Eng. │
                                                        │ 下单/撤单/重试  │
                                                        └───────┬───────┘
                                                                │
                                                        ┌───────▼───────┐
                                                        │  Broker Adapter │
                                                        │ QMT/miniQMT/Sim │
                                                        └───────────────┘

         ┌─────────────────────────────────────────────────────┐
         │                   Backtest Layer                    │
         │  与实盘复用 Signal/Risk/Execution 接口（仿真撮合）   │
         └─────────────────────────────────────────────────────┘
```

## 2. 模块关系图

```text
data -> factors -> strategy -> utils.models.Signal
                               ↓
                             risk
                               ↓
                           execution
                               ↓
                            broker
                               ↓
                            monitor

backtest 复用 factors / strategy / risk，保证研究-交易一致性。
```

## 3. 交易执行流程图

```text
[系统启动]
    ↓
[拉取行情/加载K线]
    ↓
[更新指标]
    ↓
[策略生成Signal]
    ↓
[风控审核]
   ├─拒绝→[记录原因/告警]
   └─通过→[Execution下单]
              ↓
          [Broker回报]
              ↓
         [日志与状态更新]
              ↓
          [下一轮调度]
```

## 4. 目录结构与职责

```text
quant_system/
├── config/      # 运行参数与风控参数
├── data/        # 数据接入（CSV/AKShare/QMT扩展）
├── factors/     # 指标与因子计算
├── strategy/    # 策略逻辑，只产出Signal
├── risk/        # 风控引擎，统一交易闸门
├── execution/   # 信号转订单、幂等与重试
├── broker/      # 券商适配层（QMT/miniQMT/模拟）
├── backtest/    # 回测框架与性能评估
├── monitor/     # 日志/告警/健康检查
└── utils/       # 通用数据模型与工具
```

## 5. Signal 模型（重构关键）

```python
class Signal:
    symbol
    action
    price
    volume
    strategy_name
```

该仓库已实现 dataclass 版本并纳入主流程。

## 6. 风控设计（必选项）
- 最大仓位控制（组合总仓）
- 单股仓位限制
- 滑点控制（买一卖一价差）
- 异常价格过滤（偏离昨收）
- 日亏损限制
- Kill Switch（紧急停机）

## 7. 快速开始

### 7.1 安装
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 7.2 运行示例（本地可跑）
```bash
python -m quant_system.main
```

### 7.3 示例输出说明
- 输出 `无交易信号`：代表当前样本在最后一根K线没有触发均线交叉，这是**正常行为**。
- 输出 `信号被风控拒绝`：代表策略有信号，但被仓位/滑点/日亏等规则拦截。
- 输出 `订单提交成功`：表示已经通过风控并进入执行层（当前示例使用模拟券商）。

### 7.4 一步步调试教程（更详细）

#### Step 1：准备数据
`quant_system/main.py` 会自动生成 `quant_system/data/demo_ohlcv.csv`。

你也可以替换为自己的CSV，字段至少包含：
- `datetime`
- `symbol`
- `open/high/low/close`
- `volume`

#### Step 2：检查指标是否正确
在 `quant_system/factors/indicators.py` 中默认计算：
- `sma_fast(5)`
- `sma_slow(20)`
- `rsi14`

建议先打印最后3行验证：
```python
print(factored.tail(3)[["close", "sma_fast", "sma_slow", "rsi14"]])
```

#### Step 3：验证策略信号
`SMACrossStrategy.generate_signal()` 只做一件事：输出 `Signal` 或 `None`。

关键检查点：
- `golden_cross/dead_cross` 是否触发
- `rsi` 过滤是否过严

#### Step 4：验证风控拒单原因
`RiskEngine.validate()` 返回 `(bool, reason)`。

建议先故意触发规则，确认可解释性：
- 把 `max_single_position_ratio` 改小（如 `0.01`）
- 把 `max_daily_loss_ratio` 改小并设置负 `daily_pnl`
- 打开 `kill_switch=True`

#### Step 5：执行层与券商层替换
- 当前 `SimBroker` 只打印下单，不会触发真实交易。
- 实盘时，新增 `QMTBroker`，只替换 broker 层即可，不改策略和风控代码。

#### Step 6：回测一致性校验
`run_vector_backtest()` 使用同一份指标数据进行向量回测。

实操建议：
1. 固定同一策略参数跑回测；
2. 用同一参数跑仿真；
3. 比较信号时间和方向一致性。

### 7.5 常见问题（FAQ）
1. **为什么没有下单？**
   - 可能无信号，或被风控拒绝；先看日志原因。
2. **如何改成分钟级交易？**
   - 把 CSV 改为分钟K，策略与风控无需大改。
3. **本地运行，账号泄露要担心吗？**
   - 若完全本地且不外传，风险较低；但建议仍使用 `.env`，避免未来迁移/协作时误泄露。

## 8. QMT / miniQMT 对接方案
1. 在 `broker/` 新建 `qmt_broker.py`，实现 `place_order/cancel_order/query_position`。
2. 把 `ExecutionEngine` 的 `SimBroker` 替换为 `QMTBroker`。
3. 将账户、路径、session 配置迁移到环境变量（不入库）。
4. 先跑仿真（同一策略 + 同一Signal），再切实盘。

## 9. 回测与实盘一致性
- 策略层只生成 `Signal`，不直接下单。
- 回测层复用策略与风控规则，降低“回测有效、实盘失效”问题。

## 10. 多策略 / 多账户 / AI 扩展路线
- 多策略组合：引入 `portfolio_allocator`，对 Signal 做资金分配。
- 多账户：execution 增加 account router。
- 多市场：symbol 规范化（SH/SZ/HK/US）。
- AI 策略：在 factors 增加特征工程与在线推理接口。
- 机器学习：新增 `ml/` 模块，输出仍统一成 Signal。

## 11. EasyXT 升级与 Fork 维护机制

```bash
# 1) 首次配置
git remote add upstream https://github.com/quant-king299/EasyXT.git

# 2) 同步上游
git fetch upstream
git checkout main
git merge upstream/main

# 3) 功能开发（建议）
git checkout -b feat/quant-system-risk-gateway
# coding...
git commit -m "feat: add signal-risk-execution architecture"

# 4) 若冲突
# - 保留 upstream 原能力
# - 通过 adapter/patch 注入本地改动

# 5) 维护 patch
git format-patch upstream/main --stdout > easyxt_quant.patch
```

建议：尽量通过新增模块和适配层改造，避免大面积修改上游核心文件，降低后续冲突。

## 12. 风险提示
- 量化交易存在市场风险、滑点风险、系统风险。
- 本项目示例仅供研究，不构成投资建议。
- 实盘前必须完成：
  1) 回测
  2) 仿真
  3) 小资金灰度
  4) 风控演练（含 Kill Switch）

## 13. 当前方案的缺点（已知限制）
- 示例策略单一：仅均线+RSI，未覆盖更复杂的A股短线微结构特征。
- 风控未接入订单簿深度：当前滑点模型为简化版本。
- 回测撮合较简化：未包含涨跌停、部分成交、撤单队列优先级等。
- 监控较轻量：尚未接入 Prometheus/Grafana、企业微信/钉钉告警。
- 生产级容错不足：未实现完整断线重连、订单幂等键、异常恢复编排。

> 以上限制是为了保持“单人可维护”的复杂度上限。建议先保证稳定与风控，再逐步增强。

## 14. 深入教程（新增）
- 实盘最小可用教程（MVP）：`docs/live_trading_mvp_tutorial.md`
- 从策略开发到回测再到交易教程：`docs/strategy_backtest_trade_tutorial.md`
