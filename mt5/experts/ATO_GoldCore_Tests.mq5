//+------------------------------------------------------------------+
//| ATO_GoldCore_Tests — unit tests of AtoGoldCore.mqh, run inside    |
//| the Strategy Tester. No order function. Writes the result to      |
//| ATO\gold_core_tests.txt (Terminal/Common/Files).                  |
//+------------------------------------------------------------------+
#property copyright "AI Trader Optimizer — simulation only"
#property version   "0.100"
#include "AtoGoldCore.mqh"

int g_pass = 0, g_fail = 0, g_out = INVALID_HANDLE;

void Check(const string name, const bool ok)
  {
   if(ok)
      g_pass++;
   else
      g_fail++;
   FileWriteString(g_out, (ok ? "PASS " : "FAIL ") + name + "\n");
  }

bool Has(const string text, const string what) { return(StringFind(text, what) >= 0); }

void Defaults(AtoLimits &l, AtoState &s)
  {
   l.maxPositions = 1;
   l.maxTradesPerDay = 2;
   l.maxTotalLots = 1.0;
   l.maxDailyLossPct = 1.0;
   l.maxDrawdownPct = 10.0;
   l.maxSpreadPoints = 100;
   s.dayStartEquity = 10000;
   s.peakEquity = 10000;
   s.tradesToday = 0;
   s.openPositions = 0;
   s.openLots = 0;
   s.anyLosing = false;
   s.pauseUntil = 0;
   s.halted = false;
   s.haltReason = "";
  }

int OnInit()
  {
   if(!MQLInfoInteger(MQL_TESTER))
      return(INIT_FAILED);
   g_out = FileOpen("ATO\\gold_core_tests.txt", FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(g_out == INVALID_HANDLE)
      return(INIT_FAILED);
   datetime now = D'2024.06.03 12:00';

   // trend: closed bar and slope must agree; bad data means no trend
   Check("trend up", AtoTrend(2010, 2000, 1999) == 1);
   Check("trend down", AtoTrend(1990, 2000, 2001) == -1);
   Check("above a falling EMA = no trend", AtoTrend(2010, 2000, 2001) == 0);
   Check("below a rising EMA = no trend", AtoTrend(1990, 2000, 1999) == 0);
   Check("missing data = no trend", AtoTrend(0, 2000, 1999) == 0 && AtoTrend(2010, 0, 1999) == 0);
   // breakout: only with the trend, strictly beyond the prior channel
   Check("buy breakout with uptrend", AtoBreakout(2021, 2020, 1990, 1) == 1);
   Check("sell breakout with downtrend", AtoBreakout(1989, 2020, 1990, -1) == -1);
   Check("touching the channel is not a breakout", AtoBreakout(2020, 2020, 1990, 1) == 0 && AtoBreakout(1990, 2020, 1990, -1) == 0);
   Check("breakout against the trend is ignored", AtoBreakout(2021, 2020, 1990, -1) == 0 && AtoBreakout(1989, 2020, 1990, 1) == 0);
   Check("no trend, no trade", AtoBreakout(2021, 2020, 1990, 0) == 0);
   // size: 10 000 x 0.25 % = 25 ; 600 lost per lot at the stop -> 0.0416 lot -> rounded DOWN to 0.04
   Check("lots rounded down", MathAbs(AtoLots(10000, 0.25, 600, 0, 0.01, 100, 0.01, 1.0) - 0.04) < 1e-9);
   Check("commission reduces the size", AtoLots(10000, 0.25, 600, 100, 0.01, 100, 0.01, 1.0) < 0.04 + 1e-9 && MathAbs(AtoLots(10000, 0.25, 600, 100, 0.01, 100, 0.01, 1.0) - 0.03) < 1e-9);
   Check("below the minimum lot = refused, never rounded up", AtoLots(100, 0.25, 600, 0, 0.01, 100, 0.01, 1.0) == 0.0);
   Check("hard cap on lots", MathAbs(AtoLots(10000000, 0.25, 600, 0, 0.01, 100, 0.01, 1.0) - 1.0) < 1e-9);
   Check("smaller equity, smaller size (no martingale)", AtoLots(8000, 0.25, 600, 0, 0.01, 100, 0.01, 1.0) < AtoLots(10000, 0.25, 600, 0, 0.01, 100, 0.01, 1.0));
   Check("invalid inputs give no size", AtoLots(0, 0.25, 600, 0, 0.01, 100, 0.01, 1) == 0.0 && AtoLots(10000, 0.25, 0, 0, 0.01, 100, 0.01, 1) == 0.0 && AtoLots(10000, 0, 600, 0, 0.01, 100, 0.01, 1) == 0.0);

   AtoLimits l;
   AtoState s;
   Defaults(l, s);
   Check("entry allowed by default", AtoEntryBlocks(l, s, 10000, 0.04, 25, 20, now) == "");
   s.openPositions = 1;
   Check("max positions", Has(AtoEntryBlocks(l, s, 10000, 0.04, 25, 20, now), "MAX_POSITIONS"));
   Defaults(l, s);
   s.anyLosing = true;
   l.maxPositions = 3;
   Check("never adds to a losing position, even when allowed more positions", Has(AtoEntryBlocks(l, s, 10000, 0.04, 25, 20, now), "NO_ADDING_TO_LOSERS"));
   Defaults(l, s);
   s.tradesToday = 2;
   Check("max trades per day", Has(AtoEntryBlocks(l, s, 10000, 0.04, 25, 20, now), "MAX_TRADES_PER_DAY"));
   Defaults(l, s);
   s.pauseUntil = now + 3600;
   Check("loss streak pause active", Has(AtoEntryBlocks(l, s, 10000, 0.04, 25, 20, now), "LOSS_STREAK_PAUSE"));
   s.pauseUntil = now - 1;
   Check("loss streak pause over", AtoEntryBlocks(l, s, 10000, 0.04, 25, 20, now) == "");
   Defaults(l, s);
   Check("spread too wide", Has(AtoEntryBlocks(l, s, 10000, 0.04, 25, 101, now), "SPREAD_TOO_WIDE"));
   Check("size below the minimum", Has(AtoEntryBlocks(l, s, 10000, 0, 0, 20, now), "SIZE_BELOW_MIN_LOT"));
   s.openLots = 0.98;
   Check("max total lots", Has(AtoEntryBlocks(l, s, 10000, 0.04, 25, 20, now), "MAX_TOTAL_LOTS"));
   Defaults(l, s);
   // daily limit = 100 on 10 000: floating losses count
   Check("daily limit on EQUITY", Has(AtoEntryBlocks(l, s, 9900, 0.04, 25, 20, now), "DAILY_LOSS_LIMIT"));
   Check("daily budget includes the planned risk", Has(AtoEntryBlocks(l, s, 9910, 0.04, 25, 20, now), "DAILY_LOSS_BUDGET"));
   Check("within the daily budget", !Has(AtoEntryBlocks(l, s, 9930, 0.04, 25, 20, now), "DAILY_LOSS"));
   // drawdown floor = 9 000 on a 10 000 peak
   s.dayStartEquity = 9000;
   Check("drawdown limit", Has(AtoEntryBlocks(l, s, 9000, 0.04, 25, 20, now), "MAX_DRAWDOWN"));
   Check("drawdown budget includes the planned risk", Has(AtoEntryBlocks(l, s, 9010, 0.04, 25, 20, now), "DRAWDOWN_BUDGET"));
   Defaults(l, s);
   s.halted = true;
   s.haltReason = "EMERGENCY_STOP";
   Check("a halt blocks every entry", Has(AtoEntryBlocks(l, s, 10000, 0.04, 25, 20, now), "EMERGENCY_STOP"));
   // hard stops, on equity
   Defaults(l, s);
   Check("no hard stop in normal conditions", AtoHardStop(l, s, 9950) == "");
   Check("daily hard stop on floating loss", AtoHardStop(l, s, 9900) == "DAILY_LOSS_LIMIT");
   s.dayStartEquity = 9050;
   Check("drawdown hard stop has priority", AtoHardStop(l, s, 9000) == "MAX_DRAWDOWN");
   Check("no equity", AtoHardStop(l, s, 0) == "NO_EQUITY");
   Check("drawdown value", MathAbs(AtoDrawdownPct(10000, 9000) - 10.0) < 1e-9);

   FileWriteString(g_out, StringFormat("RESULT pass=%d fail=%d\n", g_pass, g_fail));
   FileClose(g_out);
   PrintFormat("ATO_GoldCore_Tests : %d réussis, %d échoués", g_pass, g_fail);
   return(INIT_SUCCEEDED);
  }

void OnTick() {}
