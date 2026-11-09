//+------------------------------------------------------------------+
//| ATO Gold Pilot — the operating version of ATO Gold EA: same       |
//| strategy and trades as v0.1.1 (Donchian H1, EMA H4, ATR), plus    |
//| panel, status file, equity log, order journal, restart state.     |
//| Spec: mt5/PILOT_PROCEDURE.md. NO profit is assumed or shown.      |
//|                                                                   |
//| DEMO VARIANT (mt5/demo/): runs in the tester or on a               |
//| MetaQuotes-Demo account with a human approval valid for one day.  |
//| It refuses every other account. See mt5/DEMO_PROCEDURE.md.        |
//+------------------------------------------------------------------+
#property copyright "AI Trader Optimizer — simulation only"
#property version   "0.310"
#property description "Techniquement fonctionnel, rentabilité NON démontrée. Testeur ou compte MetaQuotes-Demo validé, jamais un compte réel."
#include <Trade\Trade.mqh>
#include "AtoGoldCore.mqh"
#include "AtoPilotCore.mqh"

#define ATO_VERSION "0.3.1"
#define ATO_STATUS  "Techniquement fonctionnel. Rentabilite NON demontree : perdant en simulation sur 2023 et 2024."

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
input double InpMaxTotalLots           = 0.10;       // Exposition ouverte maximale, lots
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
input int    InpNoEntryHour            = 23;         // Heure serveur sans exécution observée : aucune entrée tentée
input int    InpMaxTickAgeSeconds      = 30;         // Cotation plus ancienne : aucune entrée
input int    InpNoTickAlertSeconds     = 300;        // Sans cotation depuis : alerte au journal, au panneau et au fichier d'état
input group "Arrêt d'urgence et journal"
input string InpEmergencyAt            = "";         // Arrêt d'urgence programmé (AAAA.MM.JJ HH:MM), pour le tester
input string InpEmergencyFile          = "ATO\\EMERGENCY_STOP"; // Présence de ce fichier commun = arrêt d'urgence
input string InpJournal                = "ATO\\gold_pilot_journal.csv"; // Journal des décisions et des ordres (fichiers communs)
input string InpStateFile              = "ATO\\gold_pilot_state.txt";   // État conservé au redémarrage
input string InpStatusFile             = "ATO\\gold_pilot_status.json"; // État courant lisible par le tableau de suivi
input string InpEquityFile             = "ATO\\gold_pilot_equity.csv";  // Courbe de capital
input int    InpTimerSeconds           = 5;          // Fréquence du minuteur : arrêt d'urgence et alerte, même sans cotation
input int    InpStatusSeconds          = 60;         // Fréquence du fichier d'état et du panneau
input int    InpEquityMinutes          = 60;         // Fréquence de la courbe de capital
input bool   InpResumeState            = true;       // Reprendre l'état sauvegardé au démarrage
input string InpScreenshot             = "";         // Capture du graphique en fin de test visuel (preuve du panneau)
input long   InpMagic                  = 20261110;   // Identifiant des positions du robot
input group "Injection de panne (preuve des protections dans le testeur, 0 = aucune)"
input int    InpDiagFault              = 0;          // 1 sans budget de risque, 2 stops invalides, 3 position sans stop, 4 liaison coupée le 15 du mois
input group "Validation humaine (compte démo)"
input string InpHumanApproval          = "";         // VALIDE-DEMO-<version>-<AAAA.MM.JJ du jour, heure serveur>

CTrade    g_trade;
AtoLimits g_lim;
AtoState  g_st;
int       g_file = INVALID_HANDLE, g_ma = INVALID_HANDLE, g_atr = INVALID_HANDLE, g_equity = INVALID_HANDLE;
datetime  g_lastBar = 0, g_lastMinute = 0, g_emergencyAt = 0, g_closeRetryAt = 0, g_lastTick = 0, g_lastStatus = 0, g_lastEquity = 0;
string    g_lastError = "", g_lastBlock = "";
bool      g_noTickAlerted = false, g_connected = true, g_statusDirty = false, g_ready = false;
double    g_startEquity = 0.0;
long      g_posIds[8];
double    g_posNet[8];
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

//--- Closing is always allowed on an account that we may trade at all; a real account is refused, whatever the settings.
bool AccountAllowed()
  {
   if(MQLInfoInteger(MQL_TESTER))
      return(true);
   return(AccountInfoInteger(ACCOUNT_TRADE_MODE) == ACCOUNT_TRADE_MODE_DEMO && AccountInfoString(ACCOUNT_SERVER) == "MetaQuotes-Demo");
  }

//--- What makes this robot the tested one, on the allowed account. Anything else is another robot: it never starts.
string DemoStartBlock()
  {
   if(MQLInfoInteger(MQL_TESTER))
      return("");
   if(!AccountAllowed())
      return("NOT_THE_DEMO_ACCOUNT");
   if(InpDiagFault != 0)
      return("DIAG_FAULT_FORBIDDEN");
   if(!InpResumeState)
      return("RESUME_STATE_REQUIRED");
   if(InpRiskPct > 0.5 || InpMaxDailyLossPct > 1.0 || InpMaxDrawdownPct > 10.0 || InpMaxPositions > 1 || InpMaxTotalLots > 0.10 || InpMaxTradesPerDay > 2
      || InpMaxConsecLosses > 4 || InpMaxSpreadPoints > 100 || InpDeviationPoints > 50 || InpMaxHoldHours > 72)
      return("LIMITS_ABOVE_DEMO_CEILING");
   if(InpSignalTF != PERIOD_H1 || InpTrendTF != PERIOD_H4 || InpDonchianBars != 20 || InpEmaPeriod != 50 || InpAtrPeriod != 14 || InpSlAtr != 2.0 || InpTpAtr != 3.0)
      return("STRATEGY_NOT_THE_TESTED_ONE");
   if(InpEmergencyAt != "" || InpEmergencyFile != "ATO\\EMERGENCY_STOP" || InpStateFile != "ATO\\gold_pilot_state.txt" || InpJournal != "ATO\\gold_pilot_journal.csv")
      return("FILES_NOT_THE_DEFAULT_ONES");
   return("");
  }

//--- Opening also needs today's human approval and Algo Trading.
string DemoGateBlock()
  {
   string start = DemoStartBlock();
   if(start != "" || MQLInfoInteger(MQL_TESTER))
      return(start);
   if(InpHumanApproval != "VALIDE-DEMO-" + ATO_VERSION + "-" + TimeToString(TimeCurrent(), TIME_DATE))
      return("HUMAN_APPROVAL_MISSING_OR_EXPIRED");
   if(!TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) || !MQLInfoInteger(MQL_TRADE_ALLOWED))
      return("ALGO_TRADING_OFF");
   return("");
  }

int OnInit()
  {
   // a position of ours still open must keep its time and weekend exits, even once the approval has expired: no new entry without it
   string gate = DemoStartBlock();
   if(gate == "" && CountPositions() == 0)
      gate = DemoGateBlock();
   if(gate != "")
     {
      Print("ATO Gold Pilot : démarrage refusé : ", gate);
      return(INIT_FAILED);
     }
   string contract = AtoContractBlock(_Symbol, SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE), SymbolInfoString(_Symbol, SYMBOL_CURRENCY_PROFIT),
                                      AccountInfoString(ACCOUNT_CURRENCY), AccountInfoInteger(ACCOUNT_MARGIN_MODE) == ACCOUNT_MARGIN_MODE_RETAIL_HEDGING);
   if(contract != "")
     {
      Print("ATO Gold Pilot : contrat ou compte refusé : ", contract);
      return(INIT_FAILED);
     }
   if(InpRiskPct <= 0.0 || InpRiskPct > 2.0 || InpMaxPositions < 1 || InpMaxPositions > 3 || InpMaxDrawdownPct <= 0.0 || InpMaxDrawdownPct > 50.0
      || InpMaxDailyLossPct <= 0.0 || InpSlAtr <= 0.0 || InpTpAtr <= 0.0 || InpDonchianBars < 2 || InpMaxTotalLots <= 0.0)
     {
      Print("ATO Gold Pilot : paramètres hors limites.");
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
   g_startEquity = equity;
   ArrayInitialize(g_posIds, 0);
   ArrayInitialize(g_posNet, 0.0);
   bool resumed = false;
   if(InpResumeState && !LoadState(resumed))
     {
      Print("ATO Gold Pilot : état sauvegardé illisible, démarrage refusé : à relire par un humain.");
      return(INIT_FAILED);
     }
   // a restart continues the journal: decisions already taken are never erased
   g_file = FileOpen(InpJournal, FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(g_file == INVALID_HANDLE)
     {
      Print("ATO Gold Pilot : journal impossible à ouvrir, démarrage refusé.");
      return(INIT_FAILED);
     }
   FileSeek(g_file, 0, SEEK_END);
   if(FileTell(g_file) == 0)
      FileWriteString(g_file, "time_server,event,direction,reason,lots,price,sl,tp,spread_pts,risk_usd,equity,balance,atr,trend,detail\n");
   g_equity = FileOpen(InpEquityFile, FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(g_equity == INVALID_HANDLE)
     {
      Print("ATO Gold Pilot : courbe de capital impossible à ouvrir, démarrage refusé.");
      return(INIT_FAILED);
     }
   FileSeek(g_equity, 0, SEEK_END);
   if(FileTell(g_equity) == 0)
      FileWriteString(g_equity, "time_server,balance,equity,margin,open_positions,open_lots,day_pnl,drawdown_pct,run_state\n");
   LogEvent("START", ATO_VERSION, StringFormat("risk_pct=%.4f;max_positions=%d;max_trades_day=%d;max_total_lots=%.2f;max_daily_loss_pct=%.3f;max_drawdown_pct=%.3f;max_consec_losses=%d;donchian=%d;ema=%d;atr=%d;sl_atr=%.2f;tp_atr=%.2f;diag_fault=%d;tester=%d;server=%s",
            InpRiskPct, InpMaxPositions, InpMaxTradesPerDay, InpMaxTotalLots, InpMaxDailyLossPct, InpMaxDrawdownPct, InpMaxConsecLosses, InpDonchianBars,
            InpEmaPeriod, InpAtrPeriod, InpSlAtr, InpTpAtr, InpDiagFault, MQLInfoInteger(MQL_TESTER), AccountInfoString(ACCOUNT_SERVER)));
   string entryBlock = DemoGateBlock();
   if(entryBlock != "")
      LogEvent("ALERT", "MANAGE_ONLY", entryBlock);
   if(resumed)
      LogEvent("RESUME", g_st.halted ? g_st.haltReason : "ETAT_REPRIS", StringFormat("peak=%.2f;day_start=%.2f;trades_today=%d;losses=%d;halted=%d;open_positions=%d",
               g_st.peakEquity, g_st.dayStartEquity, g_st.tradesToday, g_consecLosses, g_st.halted ? 1 : 0, CountPositions()));
   EventSetTimer(InpTimerSeconds);   // the emergency stop and the panel must not depend on the arrival of a tick
   g_ready = true;
   return(INIT_SUCCEEDED);
  }

int CountPositions()
  {
   int n = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket != 0 && PositionGetInteger(POSITION_MAGIC) == InpMagic && PositionGetString(POSITION_SYMBOL) == _Symbol)
         n++;
     }
   return(n);
  }

//--- Written beside then moved over: a crash during the write cannot leave half a state.
void SaveState()
  {
   AtoSaved s;
   s.peakEquity = g_st.peakEquity;
   s.dayStartEquity = g_st.dayStartEquity;
   s.dayKey = g_dayKey;
   s.tradesToday = g_st.tradesToday;
   s.pauseUntil = (long)g_st.pauseUntil;
   s.consecLosses = g_consecLosses;
   s.dayStopped = g_dayStopped;
   s.halted = g_st.halted;
   s.haltReason = g_st.haltReason;
   string temp = InpStateFile + ".tmp";
   int h = FileOpen(temp, FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(h == INVALID_HANDLE)
      return;
   FileWriteString(h, AtoStateEncode(s));
   FileClose(h);
   FileMove(temp, FILE_COMMON, InpStateFile, FILE_COMMON | FILE_REWRITE);
  }

//--- False only when a state exists and cannot be read. No file: first start.
bool LoadState(bool &resumed)
  {
   resumed = false;
   if(!FileIsExist(InpStateFile, FILE_COMMON))
      return(true);
   int h = FileOpen(InpStateFile, FILE_READ | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(h == INVALID_HANDLE)
      return(false);
   string text = FileReadString(h);
   FileClose(h);
   AtoSaved s;
   if(!AtoStateDecode(text, s))
      return(false);
   g_st.peakEquity = MathMax(g_st.peakEquity, s.peakEquity);
   g_st.dayStartEquity = s.dayStartEquity;
   g_dayKey = s.dayKey;
   g_st.tradesToday = s.tradesToday;
   g_st.pauseUntil = (datetime)s.pauseUntil;
   g_consecLosses = s.consecLosses;
   g_dayStopped = s.dayStopped;
   g_st.halted = s.halted;
   g_st.haltReason = s.haltReason;   // only a human, by removing the state file after review, lifts a halt
   resumed = true;
   return(true);
  }

string JsonSafe(const string text)
  {
   string out = text;
   StringReplace(out, "\\", "/");
   StringReplace(out, "\"", "'");
   return(out);
  }

//--- The same facts for the panel, the status file and the equity log, so that the three cannot disagree.
void PublishStatus(const datetime now, const bool force)
  {
   double balance = AccountInfoDouble(ACCOUNT_BALANCE), equity = AccountInfoDouble(ACCOUNT_EQUITY), margin = AccountInfoDouble(ACCOUNT_MARGIN);
   double dd = AtoDrawdownPct(g_st.peakEquity, equity), dayPnl = equity - g_st.dayStartEquity;
   string state = AtoRunState(g_st.halted, g_dayStopped, g_st.pauseUntil, now);
   int open = 0;
   double lots = 0.0;
   string rows = "", json = "";
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0 || PositionGetInteger(POSITION_MAGIC) != InpMagic || PositionGetString(POSITION_SYMBOL) != _Symbol)
         continue;
      string side = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? "ACHAT" : "VENTE";
      double vol = PositionGetDouble(POSITION_VOLUME), sl = PositionGetDouble(POSITION_SL), tp = PositionGetDouble(POSITION_TP);
      double pnl = PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP), price = PositionGetDouble(POSITION_PRICE_OPEN);
      open++;
      lots += vol;
      rows += StringFormat("  #%I64u %s %.2f lot @ %.2f  SL %.2f  TP %.2f  P&L %.2f\n", ticket, side, vol, price, sl, tp, pnl);
      json += StringFormat("%s{\"ticket\":%I64u,\"side\":\"%s\",\"lots\":%.2f,\"open\":%.2f,\"sl\":%.2f,\"tp\":%.2f,\"pnl\":%.2f}", json == "" ? "" : ",", ticket, side, vol, price, sl, tp, pnl);
     }
   bool publish = force || g_statusDirty;
   g_statusDirty = false;
   string link = !g_connected ? "COUPEE : plus de cotation ni d'ordre, les stops restent chez le courtier" : (g_noTickAlerted ? "ALERTE : aucune cotation en seance" : "normale");
   if(g_equity != INVALID_HANDLE && (publish || now - g_lastEquity >= InpEquityMinutes * 60))
     {
      g_lastEquity = now;
      FileWriteString(g_equity, StringFormat("%s,%.2f,%.2f,%.2f,%d,%.2f,%.2f,%.3f,%s\n", TimeToString(now, TIME_DATE | TIME_SECONDS), balance, equity, margin, open, lots, dayPnl, dd, state));
      FileFlush(g_equity);
     }
   if(!publish && now - g_lastStatus < InpStatusSeconds)
      return;
   g_lastStatus = now;
   string mode = MQLInfoInteger(MQL_TESTER) ? "TESTEUR (simulation, aucun compte)" : "COMPTE DEMO " + AccountInfoString(ACCOUNT_SERVER);
   Comment(StringFormat("ATO Gold Pilot %s  |  %s\nSTATUT : %s\nEtat : %s%s\nLiaison : %s\nSolde %.2f  |  Equite %.2f  |  P&L depuis le lancement %.2f  |  P&L jour %.2f\nDrawdown %.2f %% (limite %.2f %%)  |  Marge %.2f  |  Lots %.2f / %.2f\nOrdres : %I64d entrees, %I64d clotures, %I64d refus, %I64d erreurs\nDernier refus : %s\nDerniere erreur : %s\nPositions (%d) :\n%s",
                        ATO_VERSION, mode, ATO_STATUS, state, g_st.halted ? " (" + g_st.haltReason + ")" : "", link, balance, equity, equity - g_startEquity, dayPnl, dd, InpMaxDrawdownPct, margin, lots, InpMaxTotalLots,
                        g_entered, g_closed, g_rejected, g_errors, g_lastBlock == "" ? "aucun" : g_lastBlock, g_lastError == "" ? "aucune" : g_lastError, open, rows == "" ? "  aucune\n" : rows));
   int h = FileOpen(InpStatusFile, FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(h == INVALID_HANDLE)
      return;
   FileWriteString(h, StringFormat("{\"version\":\"%s\",\"status\":\"%s\",\"mode\":\"%s\",\"run_state\":\"%s\",\"halt_reason\":\"%s\",\"time_server\":\"%s\",\"balance\":%.2f,\"equity\":%.2f,\"pnl_total\":%.2f,\"pnl_day\":%.2f,\"drawdown_pct\":%.3f,\"max_drawdown_pct\":%.3f,\"margin\":%.2f,\"open_lots\":%.2f,\"max_lots\":%.2f,\"entered\":%I64d,\"closed\":%I64d,\"rejected\":%I64d,\"errors\":%I64d,\"last_block\":\"%s\",\"last_error\":\"%s\",\"no_tick_alert\":%s,\"connected\":%s,\"positions\":[%s]}\n",
                   ATO_VERSION, ATO_STATUS, JsonSafe(mode), state, JsonSafe(g_st.haltReason), TimeToString(now, TIME_DATE | TIME_SECONDS), balance, equity, equity - g_startEquity, dayPnl, dd, InpMaxDrawdownPct, margin, lots, InpMaxTotalLots,
                   g_entered, g_closed, g_rejected, g_errors, JsonSafe(g_lastBlock), JsonSafe(g_lastError), g_noTickAlerted ? "true" : "false", g_connected ? "true" : "false", json));
   FileClose(h);
   SaveState();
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
   if(!AccountAllowed())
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
         LogEvent("EXIT_RESULT", why, StringFormat("ticket=%I64u;order=%I64u;deal=%I64u;retcode=%u;price=%.2f;volume=%.2f", ticket, g_trade.ResultOrder(), g_trade.ResultDeal(), rc, g_trade.ResultPrice(), g_trade.ResultVolume()));
         return(true);
        }
     }
   uint refused = g_trade.ResultRetcode();
   g_errors++;
   g_closeRetryAt = TimeCurrent() + AtoCloseRetrySeconds(refused, InpCloseRetrySeconds);
   g_lastError = StringFormat("%s clôture refusée, retcode %u", TimeToString(TimeCurrent(), TIME_DATE | TIME_MINUTES), refused);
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

//--- The journal's own time is the last tick's: without ticks it stands still, so what the timer detects carries its real time.
string DetectedAt()
  {
   return(TimeToString(TimeTradeServer(), TIME_DATE | TIME_SECONDS));
  }

void Halt(const string why)
  {
   if(g_st.halted)
      return;
   g_st.halted = true;
   g_st.haltReason = why;
   LogEvent("HALT", why, "detected=" + DetectedAt());
   SaveState();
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
   if(DemoGateBlock() != "")
      return(false);
   for(int attempt = 1; attempt <= 3; attempt++)
     {
      MqlTick t;
      if(!SymbolInfoTick(_Symbol, t))
         return(false);
      double entry = dir > 0 ? t.ask : t.bid;
      double marginNeeded = 0.0;
      // a new attempt is a new decision: what was checked before the first one must still hold
      if(attempt > 1 && (!OrderCalcMargin(dir > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, lots, entry, marginNeeded)
                         || !AtoRetryAllowed((t.ask - t.bid) / _Point, InpMaxSpreadPoints, AccountInfoDouble(ACCOUNT_MARGIN_FREE), marginNeeded)))
        {
         g_rejected++;
         Log("REJECTED", dir, "RETRY_CONDITIONS_LOST;", lots, entry, 0, 0, (t.ask - t.bid) / _Point, risk, atr, trend, StringFormat("attempt=%d", attempt));
         break;
        }
      double sl = NormalizePrice(entry - dir * slDist), tp = NormalizePrice(entry + dir * tpDist);
      if(InpDiagFault == 2)
         sl = NormalizePrice(entry + dir * slDist);   // injected fault: stop on the wrong side, the order must be refused
      if(InpDiagFault == 3)
         sl = 0.0;                                    // injected fault: no stop, ManagePositions must close at once
      Log("ORDER_INTENT", dir, "", lots, entry, sl, tp, (t.ask - t.bid) / _Point, risk, atr, trend, StringFormat("attempt=%d", attempt));
      bool sent = dir > 0 ? g_trade.Buy(lots, _Symbol, entry, sl, tp, "ATO-GOLD " + ATO_VERSION)
                  : g_trade.Sell(lots, _Symbol, entry, sl, tp, "ATO-GOLD " + ATO_VERSION);
      uint rc = g_trade.ResultRetcode();
      if(sent && (rc == TRADE_RETCODE_DONE || rc == TRADE_RETCODE_DONE_PARTIAL))
        {
         g_entered++;
         g_st.tradesToday++;
         g_execErrors = 0;
         Log("ENTERED", dir, "", lots, g_trade.ResultPrice(), sl, tp, (t.ask - t.bid) / _Point, risk, atr, trend, StringFormat("attempt=%d;order=%I64u;deal=%I64u;retcode=%u", attempt, g_trade.ResultOrder(), g_trade.ResultDeal(), rc));
         SaveState();
         return(true);
        }
      g_errors++;
      g_lastError = StringFormat("%s ordre refusé, retcode %u : %s", TimeToString(TimeCurrent(), TIME_DATE | TIME_MINUTES), rc, g_trade.ResultRetcodeDescription());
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
   bool firstBarSeen = g_lastBar == 0;
   g_lastBar = bar;   // first tick of a new bar: the signal uses CLOSED bars only
   if(firstBarSeen)
      return;         // started inside this bar, after a restart too: an old signal must not open a position at once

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
   if(d.hour == InpNoEntryHour)
      blocks += "NO_EXECUTION_HOUR;";   // observed on every run: an order sent now is refused by the server
   if(now - t.time > InpMaxTickAgeSeconds)
      blocks += "STALE_TICK;";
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

   string gate = DemoGateBlock();
   if(gate != "")
      blocks += gate + ";";
   if(blocks != "")
     {
      g_rejected++;
      g_lastBlock = StringFormat("%s %s", TimeToString(now, TIME_DATE | TIME_MINUTES), blocks);
      Log("REJECTED", dir, blocks, lots, entry, 0, 0, spreadPts, risk, atr, trend, "");
      return;
     }
   OpenPosition(dir, lots, slDist, tpDist, risk, atr, trend);
  }

//--- A closed market gives no ticks and is no incident: only the announced trading sessions count.
bool InTradeSession(const datetime now)
  {
   MqlDateTime d;
   TimeToStruct(now, d);
   int seconds = d.hour * 3600 + d.min * 60 + d.sec;
   datetime from, to;
   for(uint i = 0; SymbolInfoSessionTrade(_Symbol, (ENUM_DAY_OF_WEEK)d.day_of_week, i, from, to); i++)
     {
      int a = (int)(from % 86400), b = (int)(to - from) + a;
      if(seconds >= a && seconds < b)
         return(true);
     }
   return(false);
  }

//--- Without ticks the robot still reads the emergency file and tells that it is blind. It cannot close on a closed market: the stops stay.
void OnTimer()
  {
   datetime now = TimeTradeServer();   // TimeCurrent() stands still without ticks: the panel and the status file would freeze with it
   if(!g_st.halted && FileIsExist(InpEmergencyFile, FILE_COMMON))
     {
      Halt("EMERGENCY_STOP");
      CloseAll(g_st.haltReason);
     }
   MqlDateTime d;
   TimeToStruct(now, d);
   bool connected = InpDiagFault == 4 ? d.day != 15 : (MQLInfoInteger(MQL_TESTER) != 0 || TerminalInfoInteger(TERMINAL_CONNECTED) != 0);
   string linkEvent = AtoLinkEvent(g_connected, connected);
   if(linkEvent != "")
     {
      g_connected = connected;
      g_statusDirty = true;
      LogEvent("ALERT", linkEvent, StringFormat("detected=%s;last_tick=%s", DetectedAt(), TimeToString(g_lastTick, TIME_DATE | TIME_SECONDS)));
     }
   // the last tick must fall in a session too: quotes pause every night while the session table already says open, which is no incident. A real cut, at any hour, gives DISCONNECTED
   if(g_lastTick > 0 && !g_noTickAlerted && InTradeSession(now) && InTradeSession(g_lastTick) && now - g_lastTick > InpNoTickAlertSeconds)
     {
      g_noTickAlerted = true;
      g_statusDirty = true;
      LogEvent("ALERT", "NO_TICKS", StringFormat("detected=%s;last_tick=%s", DetectedAt(), TimeToString(g_lastTick, TIME_DATE | TIME_SECONDS)));
     }
   PublishStatus(now, false);
  }

void OnTick()
  {
   datetime now = TimeCurrent();
   g_lastTick = now;
   if(g_noTickAlerted)
     {
      g_noTickAlerted = false;
      g_statusDirty = true;
      LogEvent("ALERT", "TICKS_BACK", "");
     }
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
   PublishStatus(now, false);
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
   double net = HistoryDealGetDouble(trans.deal, DEAL_PROFIT) + HistoryDealGetDouble(trans.deal, DEAL_SWAP) + HistoryDealGetDouble(trans.deal, DEAL_COMMISSION);
   long positionId = HistoryDealGetInteger(trans.deal, DEAL_POSITION_ID);
   int slot = -1;
   for(int i = 0; i < ArraySize(g_posIds) && slot < 0; i++)
      if(g_posIds[i] == positionId)
         slot = i;
   for(int i = 0; i < ArraySize(g_posIds) && slot < 0; i++)
      if(g_posIds[i] == 0)
        {
         slot = i;
         g_posIds[i] = positionId;
         g_posNet[i] = 0.0;
        }
   if(slot >= 0)
      g_posNet[slot] += net;   // entry commission and every partial exit belong to the same trade
   if(entry != DEAL_ENTRY_OUT && entry != DEAL_ENTRY_INOUT && entry != DEAL_ENTRY_OUT_BY)
      return;
   g_closed++;
   string why = EnumToString((ENUM_DEAL_REASON)HistoryDealGetInteger(trans.deal, DEAL_REASON));
   Log("CLOSED", 0, why, HistoryDealGetDouble(trans.deal, DEAL_VOLUME), HistoryDealGetDouble(trans.deal, DEAL_PRICE), 0, 0, 0, 0, 0, 0, StringFormat("net=%.2f;deal=%I64u;position=%I64d", net, trans.deal, positionId));
   if(PositionSelectByTicket((ulong)positionId))
      return;   // a partial exit: the trade is judged when it is complete
   double tradeNet = slot >= 0 ? g_posNet[slot] : net;
   if(slot >= 0)
      g_posIds[slot] = 0;
   if(tradeNet < 0.0)
      g_consecLosses++;
   else
      if(tradeNet > 0.0)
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
   EventKillTimer();
   // MT5 calls this after a refused start too: such a run knows nothing, and writing here would replace the saved state and forget a halt
   if(g_ready)
     {
      PublishStatus(TimeCurrent(), true);
      SaveState();
      if(MQLInfoInteger(MQL_VISUAL_MODE) && InpScreenshot != "")
         ChartScreenShot(0, InpScreenshot, 1400, 800);
      Comment("");
      LogEvent("END", IntegerToString(reason), StringFormat("entered=%I64d;closed=%I64d;rejected=%I64d;errors=%I64d;halted=%s",
               g_entered, g_closed, g_rejected, g_errors, g_st.halted ? g_st.haltReason : "no"));
     }
   if(g_file != INVALID_HANDLE)
      FileClose(g_file);
   if(g_equity != INVALID_HANDLE)
      FileClose(g_equity);
   if(g_ma != INVALID_HANDLE)
      IndicatorRelease(g_ma);
   if(g_atr != INVALID_HANDLE)
      IndicatorRelease(g_atr);
  }
