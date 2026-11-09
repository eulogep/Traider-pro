//+------------------------------------------------------------------+
//| ATO Gold EA v0.1 — our own Expert Advisor, written from scratch.  |
//| Reference strategy: Donchian breakout filtered by a higher-       |
//| timeframe EMA trend, ATR stop and target (spec: mt5/ATO_GOLD_EA.md)|
//| A hypothesis to test: no profit is assumed.                       |
//|                                                                   |
//| STRATEGY TESTER ONLY in this version: it refuses to start         |
//| anywhere else and re-checks before every order. Running on a demo |
//| account needs the owner's explicit decision (DEMO_PROCEDURE.md).  |
//+------------------------------------------------------------------+
#property copyright "AI Trader Optimizer — simulation only"
#property version   "0.110"
#property description "Cassure de Donchian H1 dans le sens de la tendance H4. Strategy Tester uniquement."
#include <Trade\Trade.mqh>
#include "AtoGoldCore.mqh"

#define ATO_VERSION "0.1.1"

input group "Signal (fixé a priori, non optimisé)"
input ENUM_TIMEFRAMES InpSignalTF      = PERIOD_H1;  // Unité des signaux
input ENUM_TIMEFRAMES InpTrendTF       = PERIOD_H4;  // Unité de la tendance
input int    InpDonchianBars           = 20;         // Canal : bougies précédentes
input int    InpEmaPeriod              = 50;         // EMA de tendance
input int    InpAtrPeriod              = 14;         // ATR
input double InpSlAtr                  = 2.0;        // Stop en ATR
input double InpTpAtr                  = 3.0;        // Objectif en ATR
input group "Risque"
input double InpRiskPct                = 0.5;        // Risque par trade, % de l'équité
input double InpCommissionPerLot       = 0.0;        // Commission aller-retour par lot
input double InpMaxTotalLots           = 1.0;        // Exposition ouverte maximale, lots
input int    InpMaxPositions           = 1;          // Positions simultanées maximum
input int    InpMaxTradesPerDay        = 2;          // Nouvelles positions par jour
input double InpMaxDailyLossPct        = 1.0;        // Perte journalière maximale, % (équité)
input double InpMaxDrawdownPct         = 10.0;       // Drawdown maximal depuis le pic, % (équité) : arrêt définitif
input int    InpMaxConsecLosses        = 4;          // Pertes consécutives avant pause
input int    InpLossPauseHours         = 48;         // Durée de la pause, heures
input group "Exécution"
input int    InpMaxSpreadPoints        = 100;        // Spread maximal à l'entrée, points
input int    InpDeviationPoints        = 50;         // Écart de prix accepté, points
input int    InpMaxHoldHours           = 72;         // Sortie sur durée, heures
input int    InpFridayNoEntryHour      = 20;         // Vendredi : plus d'entrée à partir de (heure serveur)
input int    InpFridayCloseHour        = 22;         // Vendredi : clôture à partir de (heure serveur)
input int    InpMaxExecErrors          = 5;          // Erreurs d'exécution consécutives avant arrêt
input int    InpCloseRetrySeconds      = 60;         // Marché fermé : attente avant de retenter une clôture refusée
input group "Arrêt d'urgence et journal"
input string InpEmergencyAt            = "";         // Arrêt d'urgence programmé (AAAA.MM.JJ HH:MM), pour le tester
input string InpEmergencyFile          = "ATO\\EMERGENCY_STOP"; // Présence de ce fichier commun = arrêt d'urgence
input string InpJournal                = "ATO\\gold_ea_journal.csv"; // Journal des décisions (fichiers communs)
input long   InpMagic                  = 20261108;   // Identifiant des positions du robot
input group "Injection de panne (preuve des protections dans le testeur, 0 = aucune)"
input int    InpDiagFault              = 0;          // 1 sans budget de risque, 2 stops invalides, 3 position sans stop

CTrade    g_trade;
AtoLimits g_lim;
AtoState  g_st;
int       g_file = INVALID_HANDLE, g_ma = INVALID_HANDLE, g_atr = INVALID_HANDLE;
datetime  g_lastBar = 0, g_lastMinute = 0, g_emergencyAt = 0, g_closeRetryAt = 0;
int       g_dayKey = -1, g_consecLosses = 0, g_execErrors = 0;
long      g_entered = 0, g_closed = 0, g_rejected = 0, g_errors = 0;
bool      g_dayStopped = false;
double    g_openRisk = 0.0;

//--- One line per decision. Columns are read by mt5/check_gold_run.py: keep them stable.
void Log(const string event, const int dir, const string reason, const double lots, const double price, const double sl,
         const double tp, const double spreadPts, const double risk, const double atr, const int trend, const string detail)
  {
   if(g_file == INVALID_HANDLE)
      return;
   string safeDetail = detail;
   StringReplace(safeDetail, ",", ";");   // a broker message must not shift the CSV columns
   FileWriteString(g_file, StringFormat("%s,%s,%s,%s,%.2f,%.2f,%.2f,%.2f,%.0f,%.2f,%.2f,%.2f,%.2f,%d,%s\n",
                   TimeToString(TimeCurrent(), TIME_DATE | TIME_SECONDS), event, dir > 0 ? "BUY" : (dir < 0 ? "SELL" : ""), reason, lots,
                   price, sl, tp, spreadPts, risk, AccountInfoDouble(ACCOUNT_EQUITY), AccountInfoDouble(ACCOUNT_BALANCE), atr, trend, safeDetail));
   FileFlush(g_file);
  }

void LogEvent(const string event, const string reason, const string detail = "")
  {
   Log(event, 0, reason, 0, 0, 0, 0, 0, 0, 0, 0, detail);
  }

int OnInit()
  {
   if(!MQLInfoInteger(MQL_TESTER))
     {
      Print("ATO Gold EA : réservé au Strategy Tester dans cette version, démarrage refusé.");
      return(INIT_FAILED);
     }
   if(StringFind(_Symbol, "XAU") != 0)
     {
      Print("ATO Gold EA : conçu pour XAUUSD, symbole refusé : ", _Symbol);
      return(INIT_FAILED);
     }
   if(InpRiskPct <= 0.0 || InpRiskPct > 2.0 || InpMaxPositions < 1 || InpMaxPositions > 3 || InpMaxDrawdownPct <= 0.0 || InpMaxDrawdownPct > 50.0
      || InpMaxDailyLossPct <= 0.0 || InpSlAtr <= 0.0 || InpTpAtr <= 0.0 || InpDonchianBars < 2 || InpMaxTotalLots <= 0.0)
     {
      Print("ATO Gold EA : paramètres hors limites.");
      return(INIT_PARAMETERS_INCORRECT);
     }
   g_ma = iMA(_Symbol, InpTrendTF, InpEmaPeriod, 0, MODE_EMA, PRICE_CLOSE);
   g_atr = iATR(_Symbol, InpSignalTF, InpAtrPeriod);
   if(g_ma == INVALID_HANDLE || g_atr == INVALID_HANDLE)
      return(INIT_FAILED);
   g_lim.maxPositions = InpMaxPositions;
   g_lim.maxTradesPerDay = InpMaxTradesPerDay;
   g_lim.maxTotalLots = InpMaxTotalLots;
   g_lim.maxDailyLossPct = InpMaxDailyLossPct;
   g_lim.maxDrawdownPct = InpMaxDrawdownPct;
   g_lim.maxSpreadPoints = InpMaxSpreadPoints;
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   g_st.dayStartEquity = equity;
   g_st.peakEquity = equity;
   g_st.tradesToday = 0;
   g_st.openPositions = 0;
   g_st.openLots = 0.0;
   g_st.anyLosing = false;
   g_st.pauseUntil = 0;
   g_st.halted = false;
   g_st.haltReason = "";
   g_emergencyAt = InpEmergencyAt == "" ? 0 : StringToTime(InpEmergencyAt);
   g_trade.SetExpertMagicNumber(InpMagic);
   g_trade.SetDeviationInPoints(InpDeviationPoints);
   g_trade.SetTypeFillingBySymbol(_Symbol);
   g_trade.SetAsyncMode(false);
   g_trade.LogLevel(LOG_LEVEL_ERRORS);
   g_file = FileOpen(InpJournal, FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(g_file == INVALID_HANDLE)
     {
      Print("ATO Gold EA : journal impossible à ouvrir, démarrage refusé.");
      return(INIT_FAILED);
     }
   FileWriteString(g_file, "time_server,event,direction,reason,lots,price,sl,tp,spread_pts,risk_usd,equity,balance,atr,trend,detail\n");
   LogEvent("START", ATO_VERSION, StringFormat("risk_pct=%.4f;max_positions=%d;max_trades_day=%d;max_total_lots=%.2f;max_daily_loss_pct=%.3f;max_drawdown_pct=%.3f;max_consec_losses=%d;donchian=%d;ema=%d;atr=%d;sl_atr=%.2f;tp_atr=%.2f;diag_fault=%d",
            InpRiskPct, InpMaxPositions, InpMaxTradesPerDay, InpMaxTotalLots, InpMaxDailyLossPct, InpMaxDrawdownPct, InpMaxConsecLosses, InpDonchianBars,
            InpEmaPeriod, InpAtrPeriod, InpSlAtr, InpTpAtr, InpDiagFault));
   return(INIT_SUCCEEDED);
  }

//--- Refreshes OUR positions and what they can still lose down to their stop. False when that cannot be computed.
bool ReadPositions()
  {
   bool known = true;
   g_st.openPositions = 0;
   g_st.openLots = 0.0;
   g_st.anyLosing = false;
   g_openRisk = 0.0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0 || PositionGetInteger(POSITION_MAGIC) != InpMagic || PositionGetString(POSITION_SYMBOL) != _Symbol)
         continue;
      double volume = PositionGetDouble(POSITION_VOLUME), profit = PositionGetDouble(POSITION_PROFIT), sl = PositionGetDouble(POSITION_SL), atStop = 0.0;
      g_st.openPositions++;
      g_st.openLots += volume;
      if(profit + PositionGetDouble(POSITION_SWAP) < 0.0)
         g_st.anyLosing = true;
      ENUM_ORDER_TYPE type = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
      if(sl > 0.0 && OrderCalcProfit(type, _Symbol, volume, PositionGetDouble(POSITION_PRICE_OPEN), sl, atStop))
         g_openRisk += MathMax(0.0, profit - atStop);
      else
         known = false;
     }
   return(known);
  }

bool ClosePosition(const ulong ticket, const string why)
  {
   if(!MQLInfoInteger(MQL_TESTER))
      return(false);
   if(TimeCurrent() < g_closeRetryAt)
      return(false);   // a refused close waits: one request per tick would flood the server, and the position keeps its stop meanwhile
   LogEvent("EXIT_REQUEST", why, StringFormat("ticket=%I64u", ticket));
   if(g_trade.PositionClose(ticket))
     {
      uint rc = g_trade.ResultRetcode();
      if(rc == TRADE_RETCODE_DONE || rc == TRADE_RETCODE_DONE_PARTIAL)
        {
         g_closeRetryAt = 0;
         return(true);
        }
     }
   uint refused = g_trade.ResultRetcode();
   g_errors++;
   g_closeRetryAt = TimeCurrent() + (refused == TRADE_RETCODE_MARKET_CLOSED ? InpCloseRetrySeconds : 1);
   LogEvent("EXEC_ERROR", "CLOSE_FAILED", StringFormat("retcode=%u", refused));
   return(false);
  }

void CloseAll(const string why)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket != 0 && PositionGetInteger(POSITION_MAGIC) == InpMagic && PositionGetString(POSITION_SYMBOL) == _Symbol)
         ClosePosition(ticket, why);
     }
  }

void Halt(const string why)
  {
   if(g_st.halted)
      return;
   g_st.halted = true;
   g_st.haltReason = why;
   LogEvent("HALT", why);
  }

//--- Time exit, weekend exit, and a position without stop is closed at once (fail closed).
void ManagePositions(const datetime now)
  {
   MqlDateTime d;
   TimeToStruct(now, d);
   bool weekend = d.day_of_week == 5 && d.hour >= InpFridayCloseHour;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0 || PositionGetInteger(POSITION_MAGIC) != InpMagic || PositionGetString(POSITION_SYMBOL) != _Symbol)
         continue;
      if(PositionGetDouble(POSITION_SL) <= 0.0)
         ClosePosition(ticket, "SL_MISSING");
      else
         if(weekend)
            ClosePosition(ticket, "WEEKEND_EXIT");
         else
            if(now - (datetime)PositionGetInteger(POSITION_TIME) >= InpMaxHoldHours * 3600)
               ClosePosition(ticket, "TIME_EXIT");
     }
  }

double NormalizePrice(const double price)
  {
   double tick = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   return(NormalizeDouble(tick > 0.0 ? MathRound(price / tick) * tick : price, _Digits));
  }

//--- The only place that opens a position. Second lock, then bounded retries on price-related refusals only.
bool OpenPosition(const int dir, const double lots, const double slDist, const double tpDist, const double risk, const double atr, const int trend)
  {
   if(!MQLInfoInteger(MQL_TESTER))
      return(false);
   for(int attempt = 1; attempt <= 3; attempt++)
     {
      MqlTick t;
      if(!SymbolInfoTick(_Symbol, t))
         return(false);
      double entry = dir > 0 ? t.ask : t.bid;
      double sl = NormalizePrice(entry - dir * slDist), tp = NormalizePrice(entry + dir * tpDist);
      if(InpDiagFault == 2)
         sl = NormalizePrice(entry + dir * slDist);   // injected fault: stop on the wrong side, the order must be refused
      if(InpDiagFault == 3)
         sl = 0.0;                                    // injected fault: no stop, ManagePositions must close at once
      bool sent = dir > 0 ? g_trade.Buy(lots, _Symbol, entry, sl, tp, "ATO-GOLD " + ATO_VERSION)
                  : g_trade.Sell(lots, _Symbol, entry, sl, tp, "ATO-GOLD " + ATO_VERSION);
      uint rc = g_trade.ResultRetcode();
      if(sent && (rc == TRADE_RETCODE_DONE || rc == TRADE_RETCODE_DONE_PARTIAL))
        {
         g_entered++;
         g_st.tradesToday++;
         g_execErrors = 0;
         Log("ENTERED", dir, "", lots, g_trade.ResultPrice(), sl, tp, (t.ask - t.bid) / _Point, risk, atr, trend, StringFormat("attempt=%d", attempt));
         return(true);
        }
      g_errors++;
      Log("EXEC_ERROR", dir, IntegerToString(rc), lots, entry, sl, tp, (t.ask - t.bid) / _Point, risk, atr, trend, g_trade.ResultRetcodeDescription());
      if(rc != TRADE_RETCODE_REQUOTE && rc != TRADE_RETCODE_PRICE_CHANGED && rc != TRADE_RETCODE_PRICE_OFF)
         break;   // anything else (no money, market closed, unknown outcome…) is never blindly retried
     }
   g_execErrors++;
   if(g_execErrors >= InpMaxExecErrors)
      Halt("EXEC_ERRORS");
   return(false);
  }

void EvaluateSignal(const datetime now)
  {
   datetime bar = iTime(_Symbol, InpSignalTF, 0);
   if(bar == 0 || bar == g_lastBar)
      return;
   g_lastBar = bar;   // first tick of a new bar: the signal uses CLOSED bars only

   double ema[2], atrBuf[1], highs[], lows[];
   int n = InpDonchianBars;
   if(CopyBuffer(g_ma, 0, 1, 2, ema) != 2 || CopyBuffer(g_atr, 0, 1, 1, atrBuf) != 1
      || CopyHigh(_Symbol, InpSignalTF, 2, n, highs) != n || CopyLow(_Symbol, InpSignalTF, 2, n, lows) != n)
      return;          // warm-up or missing data: no decision (fail closed)
   int trend = AtoTrend(iClose(_Symbol, InpTrendTF, 1), ema[1], ema[0]);
   int dir = AtoBreakout(iClose(_Symbol, InpSignalTF, 1), highs[ArrayMaximum(highs)], lows[ArrayMinimum(lows)], trend);
   if(dir == 0)
      return;

   double atr = atrBuf[0], slDist = atr * InpSlAtr, tpDist = atr * InpTpAtr;
   MqlTick t;
   if(atr <= 0.0 || !SymbolInfoTick(_Symbol, t))
      return;
   double entry = dir > 0 ? t.ask : t.bid, spreadPts = (t.ask - t.bid) / _Point, pnl = 0.0;
   ENUM_ORDER_TYPE type = dir > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   double equity = AccountInfoDouble(ACCOUNT_EQUITY), lots = 0.0, risk = 0.0;
   string blocks = "";
   if(OrderCalcProfit(type, _Symbol, 1.0, entry, entry - dir * slDist, pnl) && pnl < 0.0)
     {
      lots = AtoLots(equity, InpRiskPct, -pnl, InpCommissionPerLot, SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN),
                     SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX), SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), InpMaxTotalLots);
      risk = lots * (-pnl + InpCommissionPerLot);
     }
   else
      blocks += "LOSS_NOT_COMPUTABLE;";
   if(!ReadPositions())
      blocks += "OPEN_RISK_UNKNOWN;";
   // the budgets cover what is still at risk on open positions plus the new trade
   double budgetRisk = risk <= 0.0 ? 0.0 : (InpDiagFault == 1 ? 0.01 : risk + g_openRisk);
   blocks += AtoEntryBlocks(g_lim, g_st, equity, lots, budgetRisk, spreadPts, now);

   MqlDateTime d;
   TimeToStruct(now, d);
   if(d.day_of_week == 6 || d.day_of_week == 0 || (d.day_of_week == 5 && d.hour >= InpFridayNoEntryHour))
      blocks += "BEFORE_WEEKEND;";
   if(now - iTime(_Symbol, InpSignalTF, 1) > 2 * PeriodSeconds(InpSignalTF))
      blocks += "STALE_SIGNAL_BAR;";   // gap: weekend reopening or hole in the data
   if(SymbolInfoInteger(_Symbol, SYMBOL_TRADE_MODE) != SYMBOL_TRADE_MODE_FULL)
      blocks += "SYMBOL_NOT_TRADABLE;";
   double level = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   if(slDist <= level || tpDist <= level || slDist <= t.ask - t.bid)
      blocks += "STOP_TOO_CLOSE;";
   double margin = 0.0;
   if(lots > 0.0 && (!OrderCalcMargin(type, _Symbol, lots, entry, margin) || AccountInfoDouble(ACCOUNT_MARGIN_FREE) < margin * 1.5))
      blocks += "MARGIN_INSUFFICIENT;";

   if(blocks != "")
     {
      g_rejected++;
      Log("REJECTED", dir, blocks, lots, entry, 0, 0, spreadPts, risk, atr, trend, "");
      return;
     }
   OpenPosition(dir, lots, slDist, tpDist, risk, atr, trend);
  }

void OnTick()
  {
   datetime now = TimeCurrent();
   MqlDateTime d;
   TimeToStruct(now, d);
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   int key = d.year * 1000 + d.day_of_year;
   if(key != g_dayKey)   // new server day
     {
      g_dayKey = key;
      g_st.dayStartEquity = equity;
      g_st.tradesToday = 0;
      g_dayStopped = false;
     }
   g_st.peakEquity = MathMax(g_st.peakEquity, equity);

   datetime minute = now - now % 60;
   if(minute != g_lastMinute)
     {
      g_lastMinute = minute;
      if(!g_st.halted && ((g_emergencyAt > 0 && now >= g_emergencyAt) || FileIsExist(InpEmergencyFile, FILE_COMMON)))
         Halt("EMERGENCY_STOP");
     }
   string stop = AtoHardStop(g_lim, g_st, equity);
   if(stop == "MAX_DRAWDOWN" || stop == "NO_EQUITY")
      Halt(stop);
   else
      if(stop == "DAILY_LOSS_LIMIT" && !g_dayStopped)
        {
         g_dayStopped = true;
         LogEvent("PROTECTION", stop, StringFormat("day_start_equity=%.2f", g_st.dayStartEquity));
        }
   if(g_st.halted)
     {
      CloseAll(g_st.haltReason);   // repeated until flat: a refused close is retried, see ClosePosition
      return;
     }
   if(g_dayStopped)
     {
      CloseAll("DAILY_LOSS_LIMIT");   // latched until the next server day, even if equity recovers
      return;
     }
   ManagePositions(now);
   EvaluateSignal(now);
  }

//--- Every closing deal, whoever closed it (stop, target, robot, broker stop-out), and the loss-streak pause.
void OnTradeTransaction(const MqlTradeTransaction &trans, const MqlTradeRequest &request, const MqlTradeResult &result)
  {
   if(trans.type != TRADE_TRANSACTION_DEAL_ADD || !HistoryDealSelect(trans.deal) || HistoryDealGetInteger(trans.deal, DEAL_MAGIC) != InpMagic)
      return;
   ENUM_DEAL_ENTRY entry = (ENUM_DEAL_ENTRY)HistoryDealGetInteger(trans.deal, DEAL_ENTRY);
   if(entry != DEAL_ENTRY_OUT && entry != DEAL_ENTRY_INOUT && entry != DEAL_ENTRY_OUT_BY)
      return;
   double net = HistoryDealGetDouble(trans.deal, DEAL_PROFIT) + HistoryDealGetDouble(trans.deal, DEAL_SWAP) + HistoryDealGetDouble(trans.deal, DEAL_COMMISSION);
   g_closed++;
   string why = EnumToString((ENUM_DEAL_REASON)HistoryDealGetInteger(trans.deal, DEAL_REASON));
   Log("CLOSED", 0, why, HistoryDealGetDouble(trans.deal, DEAL_VOLUME), HistoryDealGetDouble(trans.deal, DEAL_PRICE), 0, 0, 0, 0, 0, 0, StringFormat("net=%.2f", net));
   if(net < 0.0)
      g_consecLosses++;
   else
      if(net > 0.0)
         g_consecLosses = 0;
   if(g_consecLosses >= InpMaxConsecLosses)
     {
      g_consecLosses = 0;
      g_st.pauseUntil = TimeCurrent() + InpLossPauseHours * 3600;
      LogEvent("PROTECTION", "LOSS_STREAK_PAUSE", "until=" + TimeToString(g_st.pauseUntil));
     }
  }

void OnDeinit(const int reason)
  {
   LogEvent("END", IntegerToString(reason), StringFormat("entered=%I64d;closed=%I64d;rejected=%I64d;errors=%I64d;halted=%s",
            g_entered, g_closed, g_rejected, g_errors, g_st.halted ? g_st.haltReason : "no"));
   if(g_file != INVALID_HANDLE)
      FileClose(g_file);
   if(g_ma != INVALID_HANDLE)
      IndicatorRelease(g_ma);
   if(g_atr != INVALID_HANDLE)
      IndicatorRelease(g_atr);
  }
