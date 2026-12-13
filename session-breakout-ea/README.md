# Session Breakout EA (MetaTrader 5)

Range-breakout Expert Advisor: builds the high/low of a time window (default 08:00–10:00 server time) and opens at most one Buy and one Sell per day on the breakout, with a stop loss on every trade.

- Code: `MQL5/Experts/SessionBreakoutEA.mq5`. Compile in MetaEditor 5 with F7.
- How to sell it: **[SELLING_GUIDE.md](SELLING_GUIDE.md)**
- Buyer manual: `listing/SessionBreakoutEA_User_Guide.pdf`
- Tests: `tools/sim/run_tests.sh` (strict C++ compile check plus a simulator with a strict broker, on synthetic data; it is not a substitute for the MT5 Strategy Tester)
