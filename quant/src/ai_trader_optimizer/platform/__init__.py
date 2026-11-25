"""ATO platform layer: what any new strategy reuses instead of rebuilding it.

- `intake`  : resource (PDF, transcript, rules, configuration, history, hypothesis) -> specification draft,
              ambiguities, questions, code skeleton, pre-registration draft. No rule decided, no result produced.
- `signals` : strategy-agnostic `TradeSignal` / `SignalEvent`, published through the existing Telegram publisher and
              receiver adapters (canonical formatter, FX Mate) into a SIMULATED channel only.
- `history` : import of an exported trade history (no credential), anonymisation, comparison with a reproduction.

The simulators (`frontier.sim`, `armand.simulator`), the risk engines (`frontier.risk`, `risk`), the journals
(`frontier.execution.AuditJournal`) and the library (`trading-research-library/tools/library.py`) stay where they are:
this package only connects them. Financial validation is never produced here.
"""
