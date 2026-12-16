//+------------------------------------------------------------------+
//| ATO_ORB_Classic — PROTOTYPE, Strategy Tester ONLY (EXP-0017).      |
//| Opening-range breakout, same rules as the Python ORB Lab           |
//| (quant/src/ai_trader_optimizer/orb_lab/strategy.py): one entry at  |
//| most per session, a stop on every order, nothing ever added to a   |
//| position, forced exit at the end of the session.                   |
//| Its family was REJECTED on 2020-2024 gold: this file exists to     |
//| check the simulator, not to be traded.                             |
//+------------------------------------------------------------------+
#property copyright "AI Trader Optimizer — simulation only"
#property version   "1.00"
#include <Trade\Trade.mqh>

enum ENUM_ORB_SESSION { ORB_TOKYO = 0, ORB_LONDON = 1, ORB_COMEX = 2, ORB_US = 3 };

input ENUM_ORB_SESSION InpSession  = ORB_US;
input int    InpRangeMin     = 15;     // opening range, minutes
input bool   InpCandleOnly   = false;  // trade only in the direction of the opening range
input double InpStopAtr      = 0.0;    // 0 = opposite edge of the range, otherwise fraction of the daily ATR(14)
input double InpTargetR      = 2.0;    // 0 = no target
input double InpRiskPct      = 0.5;    // percent of equity lost at the stop
input double InpMaxDailyPct  = 2.0;    // no entry after this loss in the day
input double InpMaxDdPct     = 10.0;   // halt for good after this drawdown
input double InpMaxSpread    = 1.0;    // price units: above it, no entry
input string InpFile         = "ATO\\orb_classic"; // files in Terminal/Common/Files

const int LAST_ENTRY = 60, ATR_DAYS = 14, MAX_DELAY = 300;
const double FLOOR_ATR = 0.05;

CTrade   g_trade;
int      g_log = INVALID_HANDLE;
datetime g_last = 0, g_label = 0, g_open_utc = 0, g_expiry_utc = 0;
double   g_day_hi = 0, g_day_lo = 0, g_day_close = 0, g_prev_close = 0, g_tr[], g_hi = 0, g_lo = 0, g_first = 0, g_final = 0;
double   g_peak = 0, g_day_equity = 0;
int      g_days = 0, g_count = 0;
bool     g_done = false, g_halted = false, g_live = false;

int SundayOf(const int year, const int mon, const int nth)   // day of month of the nth Sunday; nth = 0: the last one
  {
   MqlDateTime d; ZeroMemory(d);
   d.year = year; d.mon = mon; d.day = 1;
   TimeToStruct(StructToTime(d), d);
   int first = 1 + (7 - d.day_of_week) % 7;
   return(nth > 0 ? first + 7 * (nth - 1) : first + 28 <= 31 ? first + 28 : first + 21);   // March and October have 31 days
  }
datetime At(const int year, const int mon, const int day, const int hour)
  {
   MqlDateTime d; ZeroMemory(d);
   d.year = year; d.mon = mon; d.day = day; d.hour = hour;
   return(StructToTime(d));
  }
bool EuSummer(const datetime utc)
  {
   MqlDateTime d; TimeToStruct(utc, d);
   return(utc >= At(d.year, 3, SundayOf(d.year, 3, 0), 1) && utc < At(d.year, 10, SundayOf(d.year, 10, 0), 1));
  }
bool UsSummer(const datetime utc)
  {
   MqlDateTime d; TimeToStruct(utc, d);
   return(utc >= At(d.year, 3, SundayOf(d.year, 3, 2), 7) && utc < At(d.year, 11, SundayOf(d.year, 11, 1), 6));
  }
datetime ServerToUtc(const datetime t) { return(EuSummer(t - 3 * 3600) ? t - 3 * 3600 : t - 2 * 3600); }   // MetaQuotes-Demo: Europe/Athens
datetime NewYork(const datetime utc) { return(utc - (UsSummer(utc) ? 4 : 5) * 3600); }
datetime Label(const datetime utc) { datetime s = NewYork(utc) + 6 * 3600; return(s - s % 86400); }

void SessionOf(const datetime label, datetime &open_utc, int &hold)
  {
   if(InpSession == ORB_TOKYO)  { open_utc = label; hold = 360; return; }                                      // 09:00 Tokyo = 00:00 UTC
   if(InpSession == ORB_LONDON) { open_utc = label + (EuSummer(label + 8 * 3600) ? 7 : 8) * 3600; hold = 510; return; }
   int minute = InpSession == ORB_COMEX ? 500 : 570;
   hold = InpSession == ORB_COMEX ? 310 : 390;
   open_utc = label + minute * 60 + (UsSummer(label + 12 * 3600) ? 4 : 5) * 3600;
  }

int OnInit()
  {
   if(!MQLInfoInteger(MQL_TESTER))
     {
      Print("ATO_ORB_Classic : réservé au Strategy Tester, démarrage refusé.");
      return(INIT_FAILED);
     }
   if(InpRangeMin < 5 || InpRiskPct <= 0 || InpRiskPct > 1.0 || InpStopAtr < 0 || InpTargetR < 0)
      return(INIT_PARAMETERS_INCORRECT);
   ArrayResize(g_tr, ATR_DAYS);
   ArrayInitialize(g_tr, 0.0);
   g_trade.SetDeviationInPoints(1000);
   g_trade.SetTypeFillingBySymbol(_Symbol);
   g_peak = g_day_equity = AccountInfoDouble(ACCOUNT_EQUITY);
   g_log = FileOpen(InpFile + "_decisions.csv", FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(g_log == INVALID_HANDLE)
      return(INIT_FAILED);
   FileWriteString(g_log, "decision_server,side,close,stop_distance,range_high,range_low,atr,lots,outcome\n");
   MqlRates past[];                                        // daily ranges known before the first tested day
   int n = CopyRates(_Symbol, PERIOD_M1, TimeCurrent() - 45 * 86400, TimeCurrent() - 60, past);
   for(int k = 0; k < n; k++) Feed(past[k]);
   g_done = true;                                          // the day already started is not traded
   g_live = true;
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   if(g_log != INVALID_HANDLE) FileClose(g_log);
   if(!MQLInfoInteger(MQL_TESTER)) return;
   int f = FileOpen(InpFile + "_trades.csv", FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(f == INVALID_HANDLE || !HistorySelect(0, TimeCurrent() + 86400)) return;
   FileWriteString(f, "position,time,entry,type,lots,price,profit,swap,commission,reason\n");
   for(int k = 0; k < HistoryDealsTotal(); k++)
     {
      ulong d = HistoryDealGetTicket(k);
      if(HistoryDealGetString(d, DEAL_SYMBOL) != _Symbol) continue;
      FileWriteString(f, StringFormat("%I64d,%s,%d,%d,%.2f,%.2f,%.2f,%.2f,%.2f,%d\n", HistoryDealGetInteger(d, DEAL_POSITION_ID),
                      TimeToString((datetime)HistoryDealGetInteger(d, DEAL_TIME), TIME_DATE | TIME_SECONDS), HistoryDealGetInteger(d, DEAL_ENTRY),
                      HistoryDealGetInteger(d, DEAL_TYPE), HistoryDealGetDouble(d, DEAL_VOLUME), HistoryDealGetDouble(d, DEAL_PRICE),
                      HistoryDealGetDouble(d, DEAL_PROFIT), HistoryDealGetDouble(d, DEAL_SWAP), HistoryDealGetDouble(d, DEAL_COMMISSION), HistoryDealGetInteger(d, DEAL_REASON)));
     }
   FileClose(f);
  }

void OnTick()
  {
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   g_peak = MathMax(g_peak, equity);
   if(g_peak > 0 && (g_peak - equity) / g_peak * 100 >= InpMaxDdPct) g_halted = true;
   if(PositionSelect(_Symbol) && (ServerToUtc(TimeCurrent()) >= g_expiry_utc || g_halted || PositionGetDouble(POSITION_SL) <= 0)) Close();
   MqlRates r[];
   if(CopyRates(_Symbol, PERIOD_M1, 0, 2, r) != 2 || r[0].time == g_last)
      return;
   g_last = r[0].time;                                     // r[0] has just closed, r[1] opens now
   Feed(r[0]);
  }

double Atr()
  {
   if(g_days < ATR_DAYS) return(0.0);
   double s = 0;
   for(int k = 0; k < ATR_DAYS; k++) s += g_tr[k] / ATR_DAYS;
   return(s);
  }

void Feed(const MqlRates &b)
  {
   datetime utc = ServerToUtc(b.time), label = Label(utc);
   if(label != g_label)
     {
      if(g_label != 0)
        {
         double tr = g_day_hi - g_day_lo;
         if(g_prev_close > 0) tr = MathMax(tr, MathMax(MathAbs(g_day_hi - g_prev_close), MathAbs(g_day_lo - g_prev_close)));
         g_tr[g_days % ATR_DAYS] = tr;
         g_days++;
         g_prev_close = g_day_close;
        }
      int hold = 0;
      g_label = label; g_day_hi = b.high; g_day_lo = b.low; g_count = 0; g_done = false;
      SessionOf(label, g_open_utc, hold);
      if(!PositionSelect(_Symbol)) g_expiry_utc = g_open_utc + hold * 60;
      g_day_equity = AccountInfoDouble(ACCOUNT_EQUITY);
     }
   g_day_hi = MathMax(g_day_hi, b.high); g_day_lo = MathMin(g_day_lo, b.low); g_day_close = b.close;
   int m = (int)((utc - g_open_utc) / 60);
   if(utc < g_open_utc || g_done) return;
   if(m < InpRangeMin)
     {
      if(g_count == 0) { g_hi = b.high; g_lo = b.low; g_first = b.open; }
      g_hi = MathMax(g_hi, b.high); g_lo = MathMin(g_lo, b.low); g_final = b.close; g_count++;
      return;
     }
   double atr = Atr();
   if(g_count < 0.5 * InpRangeMin || !(g_hi > g_lo) || atr <= 0 || utc >= g_expiry_utc - LAST_ENTRY * 60) { g_done = true; return; }
   int only = InpCandleOnly ? (g_final > g_first ? 1 : g_final < g_first ? -1 : 0) : 2;
   bool up = b.high > g_hi && (only == 2 || only == 1), down = b.low < g_lo && (only == 2 || only == -1);
   if(only == 0 || (up && down)) { g_done = true; return; }
   if(!up && !down) return;
   g_done = true;
   int side = up ? 1 : -1;
   double distance = InpStopAtr > 0 ? InpStopAtr * atr : side > 0 ? b.close - g_lo : g_hi - b.close;
   distance = MathMax(distance, FLOOR_ATR * atr);
   if(g_live) Open(b, side, distance, atr);
  }

void Write(const MqlRates &b, const int side, const double distance, const double atr, const double lots, const string outcome)
  {
   FileWriteString(g_log, StringFormat("%s,%d,%.2f,%.4f,%.2f,%.2f,%.4f,%.2f,%s\n", TimeToString(b.time + 60, TIME_DATE | TIME_SECONDS), side, b.close, distance, g_hi, g_lo, atr, lots, outcome));
  }

void Open(const MqlRates &b, const int side, const double distance, const double atr)
  {
   if(!MQLInfoInteger(MQL_TESTER)) return;                 // second lock, before any order
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID), equity = AccountInfoDouble(ACCOUNT_EQUITY);
   double entry = side > 0 ? ask : bid, sl = NormalizeDouble(entry - side * distance, _Digits), tp = InpTargetR > 0 ? NormalizeDouble(entry + side * InpTargetR * distance, _Digits) : 0.0;
   string why = "";
   if(g_halted) why = "DRAWDOWN_HALT";
   else if(PositionsTotal() > 0) why = "POSITION_OPEN";
   else if((g_day_equity - equity) / g_day_equity * 100 >= InpMaxDailyPct) why = "DAILY_LOSS_LIMIT";
   else if(TimeCurrent() - (b.time + 60) > MAX_DELAY) why = "MARKET_CLOSED";
   else if(ask <= 0 || bid <= 0 || ask - bid > InpMaxSpread) why = "SPREAD";
   else if(distance <= SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point) why = "STOP_TOO_CLOSE";
   double tick = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE), value = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS);
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), lots = 0;
   if(tick <= 0 || value <= 0 || step <= 0) why = "SYMBOL_DATA";
   else lots = MathMin(MathFloor(equity * InpRiskPct / 100 / (distance / tick * value) / step + 1e-9) * step, SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX));
   if(why == "" && lots < SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN)) why = "LOT_BELOW_MINIMUM";   // never rounded up
   double margin = 0;
   if(why == "" && (!OrderCalcMargin(side > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, lots, entry, margin) || margin > 0.5 * equity)) why = "MARGIN";
   if(why == "")
     {
      bool ok = side > 0 ? g_trade.Buy(lots, _Symbol, ask, sl, tp, "ORB") : g_trade.Sell(lots, _Symbol, bid, sl, tp, "ORB");
      why = ok && g_trade.ResultRetcode() == TRADE_RETCODE_DONE ? "ORDER" : "REJECTED_" + IntegerToString(g_trade.ResultRetcode());
     }
   Write(b, side, distance, atr, lots, why);
  }

void Close()
  {
   if(!MQLInfoInteger(MQL_TESTER)) return;
   g_trade.PositionClose(_Symbol);
  }
