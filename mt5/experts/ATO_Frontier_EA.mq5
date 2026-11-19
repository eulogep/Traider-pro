//+------------------------------------------------------------------+
//| ATO_Frontier_EA.mq5 — robot générique multi-actifs, mission      |
//| Frontier. STRATEGY TESTER SEULEMENT : il refuse de démarrer sur  |
//| un compte, et chaque ordre est derrière un second verrou.        |
//|                                                                  |
//| Chaîne (spécification testée : quant/.../frontier/execution.py) :|
//|  signal -> doublon ? -> cotation fraîche -> MOTEUR DE RISQUE     |
//|  -> état écrit AVANT l'envoi -> ordre -> confirmation            |
//|  -> stop vérifié chez le courtier -> réconciliation -> journal   |
//|                                                                  |
//| La stratégie fournie (Donchian) est une RÉFÉRENCE TECHNIQUE :    |
//| son avantage n'est pas démontré (EXP-0007 rejetée).              |
//+------------------------------------------------------------------+
#property strict
#property version   "0.200"
#property description "ATO Frontier 0.2.0 - robot generique, testeur seulement. Aucune rentabilite demontree."

#include <Trade/Trade.mqh>
#include "AtoFrontierRisk.mqh"

input string          InpSymbols            = "XAUUSD";      // instruments, séparés par des virgules
input ENUM_TIMEFRAMES InpTimeframe          = PERIOD_H1;
input int             InpDonchian           = 20;            // stratégie de référence
input int             InpAtrPeriod          = 14;
input double          InpStopAtr            = 2.0;
input double          InpRiskPerTrade       = 0.005;
input double          InpMaxDailyLoss       = 0.02;
input double          InpMaxDrawdown        = 0.10;
input double          InpMaxGrossExposure   = 6.0;
input double          InpMaxMarginUse       = 0.5;
input int             InpMaxPositions       = 3;
input int             InpMaxQuoteAgeSec     = 10;
input int             InpMaxConsecLosses    = 4;
input double          InpMaxSpreadPoints    = 60.0;
input double          InpMaxTotalLots       = 1.0;           // plafond des lots ouverts, tous instruments
input int             InpMaxOrdersPerDay    = 6;             // ordres envoyés par jour serveur
input int             InpMaxSignalAgeSec    = 300;           // un signal évalué plus tard que cela après l'ouverture de sa barre est refusé
input long            InpMagic              = 26111201;
input string          InpExpectedCurrency   = "USD";
input string          InpStateFile          = "ATO\\frontier_state.txt";
input string          InpJournal            = "ATO\\frontier_journal.csv";
input string          InpHaltFile           = "ATO\\FRONTIER_HALT";    // sa présence déclenche l'arrêt d'urgence

CTrade    g_trade;
FrLimits  g_lim;
FrAccount g_acct;
string    g_haltReason = "";
string    g_syms[];
datetime  g_lastBar[];
int       g_atr[];
string    g_ids[];        // signaux connus
string    g_status[];     // pending | filled | refused | rejected | not_executed
ulong     g_tickets[];    // positions suivies
int       g_journal = INVALID_HANDLE;
bool      g_ready = false;

//+------------------------------------------------------------------+
int OnInit()
  {
   if(!MQLInfoInteger(MQL_TESTER))
     {
      Print("ATO Frontier : hors du Strategy Tester, demarrage refuse. Aucun ordre ne sera envoye.");
      return(INIT_FAILED);
     }
   if(!Setup())
      return(INIT_FAILED);
   // le minuteur couvre le passage de minuit et l'arrêt d'urgence sans cotation ; dans le testeur, une seconde simulée
   // par événement ralentit tout sans rien changer (sans cotation, l'équité ne bouge pas) : 60 s y suffisent
   EventSetTimer(MQLInfoInteger(MQL_TESTER) ? 60 : 1);
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   if(g_ready)
      SaveState();
   if(g_journal != INVALID_HANDLE)
      FileClose(g_journal);
  }

void OnTick()  { Step(true); }
void OnTimer() { Step(false); }

//+------------------------------------------------------------------+
void Journal(const string event, const string id, const string symbol, const int side, const double lots, const double price, const double stop, const string detail)
  {
   if(g_journal == INVALID_HANDLE)
      return;
   FileSeek(g_journal, 0, SEEK_END);
   FileWrite(g_journal, TimeToString(TimeCurrent(), TIME_DATE | TIME_SECONDS), event, id, symbol, IntegerToString(side), DoubleToString(lots, 2),
             DoubleToString(price, 5), DoubleToString(stop, 5), detail);
   FileFlush(g_journal);
  }

int FindId(const string id)
  {
   for(int i = ArraySize(g_ids) - 1; i >= 0; i--)
      if(g_ids[i] == id)
         return(i);
   return(-1);
  }

void Remember(const string id, const string status)
  {
   int i = FindId(id);
   if(i < 0)
     {
      i = ArraySize(g_ids);
      ArrayResize(g_ids, i + 1);
      ArrayResize(g_status, i + 1);
      g_ids[i] = id;
     }
   g_status[i] = status;
  }

void Halt(const string reason)
  {
   if(!g_acct.halted)
     {
      g_acct.halted = true;
      g_haltReason = reason;
      Journal("halt", "", "", 0, 0, 0, 0, reason);
     }
   SaveState();
  }

//--- état : écrit dans un fichier temporaire puis déplacé, pour ne jamais laisser un demi-fichier
void SaveState()
  {
   string temp = InpStateFile + ".tmp";
   int h = FileOpen(temp, FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(h == INVALID_HANDLE)
      return;
   FileWrite(h, "peak=" + DoubleToString(g_acct.peak, 2));
   FileWrite(h, "day=" + IntegerToString(g_acct.day));
   FileWrite(h, "day_start=" + DoubleToString(g_acct.dayStart, 2));
   FileWrite(h, "halted=" + (g_acct.halted ? "1" : "0"));
   FileWrite(h, "halt_reason=" + g_haltReason);
   FileWrite(h, "paused_day=" + IntegerToString(g_acct.pausedDay));
   FileWrite(h, "losses=" + IntegerToString(g_acct.consecutiveLosses));
   FileWrite(h, "orders=" + IntegerToString(g_acct.ordersToday));
   int from = MathMax(0, ArraySize(g_ids) - 500);
   for(int i = from; i < ArraySize(g_ids); i++)
      FileWrite(h, "signal=" + g_ids[i] + "|" + g_status[i]);
   FileClose(h);
   FileMove(temp, FILE_COMMON, InpStateFile, FILE_COMMON | FILE_REWRITE);
  }

bool LoadState()
  {
   if(!FileIsExist(InpStateFile, FILE_COMMON))
      return(true);
   int h = FileOpen(InpStateFile, FILE_READ | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(h == INVALID_HANDLE)
      return(false);
   bool seen = false;
   long savedDay = -1;
   double savedDayStart = 0.0;
   int savedOrders = 0;
   while(!FileIsEnding(h))
     {
      string line = FileReadString(h);
      int eq = StringFind(line, "=");
      if(eq <= 0)
         continue;
      string key = StringSubstr(line, 0, eq), val = StringSubstr(line, eq + 1);
      if(key == "peak")       { g_acct.peak = MathMax(g_acct.peak, StringToDouble(val)); seen = true; }
      if(key == "day")        savedDay = StringToInteger(val);
      if(key == "day_start")  savedDayStart = StringToDouble(val);
      if(key == "halted")     g_acct.halted = (val == "1");
      if(key == "halt_reason") g_haltReason = val;
      if(key == "paused_day") g_acct.pausedDay = StringToInteger(val);
      if(key == "losses")     g_acct.consecutiveLosses = (int)StringToInteger(val);
      if(key == "orders")     savedOrders = (int)StringToInteger(val);
      if(key == "signal")
        {
         int bar = StringFind(val, "|");
         if(bar > 0)
            Remember(StringSubstr(val, 0, bar), StringSubstr(val, bar + 1));
        }
     }
   FileClose(h);
   if(savedDay == g_acct.day && savedDayStart > 0.0)
     {
      g_acct.dayStart = savedDayStart;   // même journée : la limite journalière continue de courir depuis son vrai départ
      g_acct.ordersToday = savedOrders;  // un redémarrage ne donne pas un nouveau quota d'ordres
     }
   return(seen);   // un fichier présent mais illisible refuse le démarrage : on ne repart jamais d'un état vierge par erreur
  }

bool Setup()
  {
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE) == ACCOUNT_TRADE_MODE_REAL)
     {
      Print("ATO Frontier : compte reel, refuse par construction.");
      return(false);
     }
   if(AccountInfoString(ACCOUNT_CURRENCY) != InpExpectedCurrency)
     {
      Print("ATO Frontier : devise du compte inattendue.");
      return(false);
     }
   g_lim.riskPerTrade = InpRiskPerTrade;
   g_lim.maxDailyLoss = InpMaxDailyLoss;
   g_lim.maxDrawdown = InpMaxDrawdown;
   g_lim.maxGrossExposure = InpMaxGrossExposure;
   g_lim.maxMarginUse = InpMaxMarginUse;
   g_lim.maxPositions = InpMaxPositions;
   g_lim.maxPerSymbol = 1;
   g_lim.maxQuoteAgeSec = InpMaxQuoteAgeSec;
   g_lim.maxConsecutiveLosses = InpMaxConsecLosses;
   g_lim.maxSpreadPoints = InpMaxSpreadPoints;
   g_lim.maxTotalLots = InpMaxTotalLots;
   g_lim.maxOrdersPerDay = InpMaxOrdersPerDay;
   if(InpRiskPerTrade <= 0.0 || InpRiskPerTrade > 0.02 || InpMaxDrawdown <= 0.0 || InpMaxDailyLoss <= 0.0 || InpMaxTotalLots <= 0.0 || InpMaxOrdersPerDay < 1)
     {
      Print("ATO Frontier : limites de risque invalides (risque par trade au plus 2 %).");
      return(false);
     }
   int n = StringSplit(InpSymbols, ',', g_syms);
   if(n <= 0)
      return(false);
   ArrayResize(g_lastBar, n);
   ArrayResize(g_atr, n);
   for(int i = 0; i < n; i++)
     {
      StringTrimLeft(g_syms[i]);
      StringTrimRight(g_syms[i]);
      if(!SymbolSelect(g_syms[i], true) || SymbolInfoDouble(g_syms[i], SYMBOL_VOLUME_STEP) <= 0.0)
        {
         Print("ATO Frontier : instrument indisponible : ", g_syms[i]);
         return(false);
        }
      g_lastBar[i] = 0;
      g_atr[i] = iATR(g_syms[i], InpTimeframe, InpAtrPeriod);
      if(g_atr[i] == INVALID_HANDLE)
         return(false);
     }
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   g_acct.equity = equity;
   g_acct.peak = equity;
   g_acct.dayStart = equity;
   g_acct.day = (long)TimeCurrent() / 86400;
   g_acct.halted = false;
   g_acct.pausedDay = -1;
   g_acct.consecutiveLosses = 0;
   g_acct.ordersToday = 0;
   bool fresh = !FileIsExist(InpStateFile, FILE_COMMON);
   if(!LoadState())
     {
      Print("ATO Frontier : etat sauve illisible, demarrage refuse. Le fichier est conserve.");
      return(false);
     }
   g_journal = FileOpen(InpJournal, FILE_READ | FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_COMMON, ';');
   if(g_journal == INVALID_HANDLE)
      return(false);
   if(FileSize(g_journal) == 0)
      FileWrite(g_journal, "time", "event", "id", "symbol", "side", "lots", "price", "stop", "detail");
   g_trade.SetExpertMagicNumber(InpMagic);
   g_ready = true;
   Journal(fresh ? "start" : "resume", "", "", 0, 0, equity, 0, "signaux connus : " + IntegerToString(ArraySize(g_ids)));
   Reconcile();
   SaveState();
   return(true);
  }

//+------------------------------------------------------------------+
//| Les deux seules fonctions qui parlent au courtier                |
//+------------------------------------------------------------------+
bool OpenPosition(const string sym, const int side, const double lots, const double stop, const string id, uint &rc, double &filled, double &price)
  {
   if(!MQLInfoInteger(MQL_TESTER))
      return(false);
   bool sent = (side > 0 ? g_trade.Buy(lots, sym, 0.0, stop, 0.0, id) : g_trade.Sell(lots, sym, 0.0, stop, 0.0, id));
   rc = g_trade.ResultRetcode();
   filled = g_trade.ResultVolume();
   price = g_trade.ResultPrice();
   return(sent);
  }

bool ClosePosition(const ulong ticket, const string reason)
  {
   if(!MQLInfoInteger(MQL_TESTER))
      return(false);
   bool ok = g_trade.PositionClose(ticket);
   Journal(ok ? "closed" : "close_failed", "", "", 0, 0, g_trade.ResultPrice(), 0, reason + " ticket " + IntegerToString((long)ticket));
   return(ok);   // un échec est repris à la cotation suivante : une clôture n'est jamais abandonnée
  }

void Flatten(const string reason)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket > 0 && PositionGetInteger(POSITION_MAGIC) == InpMagic)
         ClosePosition(ticket, reason);
     }
  }

//--- le compte est la vérité : le robot n'invente jamais une position et ne touche pas à celles des autres
void Reconcile()
  {
   ulong live[];
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0)
         continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic)
        {
         Halt("position inconnue sur le compte");
         continue;
        }
      string id = PositionGetString(POSITION_COMMENT);
      int k = FindId(id);
      if(k < 0)
        {
         Halt("position du robot sans signal connu");
         continue;
        }
      if(g_status[k] == "pending")
        {
         g_status[k] = "filled";   // la réponse à l'ordre avait été perdue
         Journal("adopted", id, PositionGetString(POSITION_SYMBOL), 0, PositionGetDouble(POSITION_VOLUME), PositionGetDouble(POSITION_PRICE_OPEN), PositionGetDouble(POSITION_SL), "");
        }
      if(PositionGetDouble(POSITION_SL) <= 0.0)
        {
         Journal("stop_missing", id, PositionGetString(POSITION_SYMBOL), 0, 0, 0, 0, "");
         ClosePosition(ticket, "stop absent chez le courtier");
         continue;
        }
      int n = ArraySize(live);
      ArrayResize(live, n + 1);
      live[n] = ticket;
     }
   for(int i = 0; i < ArraySize(g_ids); i++)
      if(g_status[i] == "pending")
        {
         bool found = false;
         for(int j = PositionsTotal() - 1; j >= 0 && !found; j--)
            if(PositionGetTicket(j) > 0 && PositionGetString(POSITION_COMMENT) == g_ids[i])
               found = true;
         if(!found)
           {
            g_status[i] = "not_executed";   // jamais renvoyé : le signal est périmé
            Journal("not_executed", g_ids[i], "", 0, 0, 0, 0, "");
           }
        }
   for(int i = 0; i < ArraySize(g_tickets); i++)
     {
      bool alive = false;
      for(int j = 0; j < ArraySize(live) && !alive; j++)
         alive = (live[j] == g_tickets[i]);
      if(alive)
         continue;
      double pnl = 0.0;
      if(HistorySelectByPosition(g_tickets[i]))
         for(int d = HistoryDealsTotal() - 1; d >= 0; d--)
           {
            ulong deal = HistoryDealGetTicket(d);
            pnl += HistoryDealGetDouble(deal, DEAL_PROFIT) + HistoryDealGetDouble(deal, DEAL_SWAP) + HistoryDealGetDouble(deal, DEAL_COMMISSION);
           }
      FrRecordClose(g_lim, g_acct, pnl);
      Journal("position_gone", "", "", 0, 0, 0, 0, "ticket " + IntegerToString((long)g_tickets[i]) + " resultat " + DoubleToString(pnl, 2));
     }
   ArrayResize(g_tickets, ArraySize(live));
   for(int i = 0; i < ArraySize(live); i++)
      g_tickets[i] = live[i];
  }

//--- risque ouvert et exposition des positions du robot ; -1 si une position n'a pas de stop
void Exposure(const string sym, int &count, int &onSymbol, double &openRisk, double &gross, double &openLots)
  {
   openLots = 0.0;
   count = 0;
   onSymbol = 0;
   openRisk = 0.0;
   gross = 0.0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      if(PositionGetTicket(i) == 0 || PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;
      string s = PositionGetString(POSITION_SYMBOL);
      double vol = PositionGetDouble(POSITION_VOLUME), open = PositionGetDouble(POSITION_PRICE_OPEN), sl = PositionGetDouble(POSITION_SL), atStop = 0.0;
      ENUM_ORDER_TYPE type = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? ORDER_TYPE_BUY : ORDER_TYPE_SELL);
      count++;
      openLots += vol;
      if(s == sym)
         onSymbol++;
      gross += vol * SymbolInfoDouble(s, SYMBOL_TRADE_CONTRACT_SIZE) * open;
      if(sl <= 0.0 || !OrderCalcProfit(type, s, vol, open, sl, atStop))
         openRisk = -1.0;
      else
         if(openRisk >= 0.0)
            openRisk += MathMax(0.0, -atStop);
     }
  }

//+------------------------------------------------------------------+
void Submit(const string id, const string sym, const int side, const double stop)
  {
   if(FindId(id) >= 0)
     {
      Journal("signal", id, sym, side, 0, 0, stop, "duplicate");
      return;
     }
   if(!TerminalInfoInteger(TERMINAL_CONNECTED))
     {
      Journal("signal", id, sym, side, 0, 0, stop, "no_connection");   // rien n'est envoyé ni retenu
      return;
     }
   for(int attempt = 1; attempt <= 2; attempt++)
     {
      MqlTick tick;
      if(!SymbolInfoTick(sym, tick))
        {
         Journal("signal", id, sym, side, 0, 0, stop, "no_quote");   // rien n'est envoyé ni retenu
         return;
        }
      double entry = (side > 0 ? tick.ask : tick.bid), atStop = 0.0, marginPerLot = 0.0, lots = 0.0, risk = 0.0, openRisk = 0.0, gross = 0.0;
      ENUM_ORDER_TYPE type = (side > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL);
      int count = 0, onSymbol = 0;
      double openLots = 0.0;
      Exposure(sym, count, onSymbol, openRisk, gross, openLots);
      double lossPerLot = (OrderCalcProfit(type, sym, 1.0, entry, stop, atStop) ? -atStop : -1.0);
      if(!OrderCalcMargin(type, sym, 1.0, entry, marginPerLot))
         marginPerLot = -1.0;
      double point = SymbolInfoDouble(sym, SYMBOL_POINT);
      string no = (marginPerLot < 0.0 ? "marge incalculable; " : "");
      if(!TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) || !AccountInfoInteger(ACCOUNT_TRADE_ALLOWED) || !AccountInfoInteger(ACCOUNT_TRADE_EXPERT))
         no += "trading non autorise sur ce terminal ou ce compte; ";
      no += FrCheck(g_lim, g_acct, side, stop, tick.bid, tick.ask, tick.time, TimeCurrent(), point,
                    SymbolInfoInteger(sym, SYMBOL_TRADE_STOPS_LEVEL) * point, lossPerLot,
                    SymbolInfoDouble(sym, SYMBOL_VOLUME_MIN), SymbolInfoDouble(sym, SYMBOL_VOLUME_STEP), SymbolInfoDouble(sym, SYMBOL_VOLUME_MAX),
                    count, onSymbol, openRisk, gross, SymbolInfoDouble(sym, SYMBOL_TRADE_CONTRACT_SIZE) * entry,
                    AccountInfoDouble(ACCOUNT_MARGIN), marginPerLot, openLots, lots, risk);
      if(no != "")
        {
         Remember(id, "refused");
         SaveState();
         Journal("signal", id, sym, side, 0, entry, stop, "refused: " + no);
         return;
        }
      Remember(id, "pending");
      g_acct.ordersToday++;   // compté avant l'envoi : une réponse perdue compte aussi
      SaveState();   // écrit AVANT l'envoi : après une panne, le signal est connu et ne repart pas
      uint rc = 0;
      double filled = 0.0, price = 0.0;
      bool sent = OpenPosition(sym, side, lots, stop, id, rc, filled, price);
      if(sent && (rc == TRADE_RETCODE_DONE || rc == TRADE_RETCODE_DONE_PARTIAL))
        {
         Remember(id, "filled");
         SaveState();
         Journal("signal", id, sym, side, filled, price, stop, (filled + 1e-9 < lots ? "partial" : "filled") + " risque " + DoubleToString(risk, 2));
         Reconcile();
         return;
        }
      if(rc == TRADE_RETCODE_TIMEOUT || rc == TRADE_RETCODE_CONNECTION)
        {
         Journal("signal", id, sym, side, lots, 0, stop, "unknown: reponse perdue, rien n'est renvoye");
         return;   // reste « pending » : la prochaine réconciliation tranche
        }
      if((rc == TRADE_RETCODE_REQUOTE || rc == TRADE_RETCODE_PRICE_CHANGED || rc == TRADE_RETCODE_PRICE_OFF) && attempt < 2)
        {
         Journal("retry", id, sym, side, lots, 0, stop, IntegerToString((int)rc));
         continue;
        }
      Remember(id, "rejected");
      SaveState();
      Journal("signal", id, sym, side, lots, 0, stop, "rejected: " + IntegerToString((int)rc));
      return;
     }
  }

//--- stratégie de référence : cassure du plus haut ou du plus bas des InpDonchian barres closes précédentes
void Signal(const int i)
  {
   string sym = g_syms[i];
   double atr[1];
   if(Bars(sym, InpTimeframe) < InpDonchian + 3 || CopyBuffer(g_atr[i], 0, 1, 1, atr) != 1 || atr[0] <= 0.0)
      return;
   double close = iClose(sym, InpTimeframe, 1);
   double hi = iHigh(sym, InpTimeframe, iHighest(sym, InpTimeframe, MODE_HIGH, InpDonchian, 2));
   double lo = iLow(sym, InpTimeframe, iLowest(sym, InpTimeframe, MODE_LOW, InpDonchian, 2));
   int side = (close > hi ? 1 : (close < lo ? -1 : 0));
   if(side == 0)
      return;
   string id = "D:" + sym + ":" + IntegerToString((long)iTime(sym, InpTimeframe, 1));   // unique et stable pour un même signal
   if(TimeCurrent() - iTime(sym, InpTimeframe, 0) > InpMaxSignalAgeSec)
     {
      Remember(id, "refused");
      Journal("signal", id, sym, side, 0, 0, 0, "refused: signal trop ancien");   // première cotation de la barre arrivée trop tard
      return;
     }
   Submit(id, sym, side, NormalizeDouble(close - side * InpStopAtr * atr[0], (int)SymbolInfoInteger(sym, SYMBOL_DIGITS)));
  }

void Step(const bool fromTick)
  {
   if(!g_ready)
      return;
   datetime now = TimeCurrent();
   if((long)now / 86400 < g_acct.day)
     {
      Halt("horloge revenue en arriere");
      return;
     }
   if(FileIsExist(InpHaltFile, FILE_COMMON) && !g_acct.halted)
      Halt("arret d'urgence demande");
   Reconcile();
   // la journée commence à la PREMIÈRE COTATION du jour serveur, jamais sur le minuteur : le testeur ne déclenche pas
   // le minuteur marché fermé, un terminal réel si ; la règle est ainsi la même partout (écart trouvé le 2026-11-19)
   if(!fromTick && (long)now / 86400 != g_acct.day)
     {
      if(g_acct.halted)
         Flatten(g_haltReason);
      return;
     }
   string reason = "";
   bool flatten = FrMark(g_lim, g_acct, AccountInfoDouble(ACCOUNT_EQUITY), now, reason);
   if(reason != "")
     {
      g_haltReason = reason;   // FrMark a déjà posé l'arrêt : on en garde la raison
      Journal("halt", "", "", 0, 0, 0, 0, reason);
      SaveState();
     }
   if(flatten || g_acct.halted)
      Flatten(g_acct.halted ? g_haltReason : "limite de perte journaliere");
   for(int i = 0; i < ArraySize(g_syms); i++)
     {
      datetime bar = iTime(g_syms[i], InpTimeframe, 0);
      if(bar == 0 || bar == g_lastBar[i])
         continue;
      bool first = (g_lastBar[i] == 0);
      g_lastBar[i] = bar;
      if(!first)   // aucune décision sur la barre en cours au démarrage : on attend une barre close
         Signal(i);
     }
  }
//+------------------------------------------------------------------+
