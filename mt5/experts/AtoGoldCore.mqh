//+------------------------------------------------------------------+
//| AtoGoldCore.mqh — pure decision rules of ATO Gold EA.             |
//| No order, no file, no market access here: every function only     |
//| computes from its arguments, so ATO_GoldCore_Tests can check them.|
//+------------------------------------------------------------------+
#ifndef ATO_GOLD_CORE_MQH
#define ATO_GOLD_CORE_MQH

struct AtoLimits
  {
   int               maxPositions;
   int               maxTradesPerDay;
   double            maxTotalLots;
   double            maxDailyLossPct;
   double            maxDrawdownPct;
   double            maxSpreadPoints;
  };

struct AtoState
  {
   double            dayStartEquity;
   double            peakEquity;
   int               tradesToday;
   int               openPositions;
   double            openLots;
   bool              anyLosing;
   datetime          pauseUntil;
   bool              halted;
   string            haltReason;
  };

//--- +1 up, -1 down, 0 no trend. Closed higher-timeframe bar only; invalid data = no trend (fail closed).
int AtoTrend(const double htfClose, const double emaNow, const double emaPrev)
  {
   if(htfClose <= 0.0 || emaNow <= 0.0 || emaPrev <= 0.0)
      return(0);
   if(htfClose > emaNow && emaNow > emaPrev)
      return(1);
   if(htfClose < emaNow && emaNow < emaPrev)
      return(-1);
   return(0);
  }

//--- +1 BUY, -1 SELL, 0 nothing: close beyond the channel of the PRIOR bars, in the direction of the trend only.
int AtoBreakout(const double close, const double priorHigh, const double priorLow, const int trend)
  {
   if(close <= 0.0 || priorHigh <= 0.0 || priorLow <= 0.0 || priorHigh < priorLow)
      return(0);
   if(trend > 0 && close > priorHigh)
      return(1);
   if(trend < 0 && close < priorLow)
      return(-1);
   return(0);
  }

//--- Lots such that the loss at the stop stays within riskPct of equity. Rounded DOWN; below the minimum = 0 (refused,
//--- never rounded up). It depends on current equity only: past losses cannot increase the size (no martingale).
double AtoLots(const double equity, const double riskPct, const double lossPerLotAtStop, const double commissionPerLot,
               const double volMin, const double volMax, const double volStep, const double hardMaxLots)
  {
   double perLot = lossPerLotAtStop + commissionPerLot;
   if(equity <= 0.0 || riskPct <= 0.0 || perLot <= 0.0 || volStep <= 0.0)
      return(0.0);
   double lots = MathFloor(equity * riskPct / 100.0 / perLot / volStep + 1e-9) * volStep;
   lots = MathMin(lots, MathMin(volMax, hardMaxLots));
   lots = MathFloor(lots / volStep + 1e-9) * volStep;
   if(lots + 1e-9 < volMin)
      return(0.0);
   return(NormalizeDouble(lots, 8));
  }

double AtoDrawdownPct(const double peak, const double equity)
  {
   if(peak <= 0.0)
      return(100.0);
   return(100.0 * (peak - equity) / peak);
  }

//--- Limit that must close positions NOW, checked on every tick against EQUITY (floating losses included).
string AtoHardStop(const AtoLimits &lim, const AtoState &st, const double equity)
  {
   if(equity <= 0.0)
      return("NO_EQUITY");
   if(AtoDrawdownPct(st.peakEquity, equity) >= lim.maxDrawdownPct)
      return("MAX_DRAWDOWN");
   if(st.dayStartEquity - equity >= st.dayStartEquity * lim.maxDailyLossPct / 100.0)
      return("DAILY_LOSS_LIMIT");
   return("");
  }

//--- Every reason refusing a new entry, ";"-separated. Empty = allowed. All limits are checked, so the journal says why.
string AtoEntryBlocks(const AtoLimits &lim, const AtoState &st, const double equity, const double lots,
                      const double plannedRisk, const double spreadPoints, const datetime now)
  {
   string out = "";
   if(st.halted)
      out += st.haltReason + ";";
   if(equity <= 0.0)
      out += "NO_EQUITY;";
   if(st.openPositions >= lim.maxPositions)
      out += "MAX_POSITIONS;";
   if(st.anyLosing)
      out += "NO_ADDING_TO_LOSERS;";
   if(st.tradesToday >= lim.maxTradesPerDay)
      out += "MAX_TRADES_PER_DAY;";
   if(now < st.pauseUntil)
      out += "LOSS_STREAK_PAUSE;";
   if(spreadPoints > lim.maxSpreadPoints)
      out += "SPREAD_TOO_WIDE;";
   if(lots <= 0.0 || plannedRisk <= 0.0)
      out += "SIZE_BELOW_MIN_LOT;";
   else
     {
      if(st.openLots + lots > lim.maxTotalLots + 1e-9)
         out += "MAX_TOTAL_LOTS;";
      double dayLimit = st.dayStartEquity * lim.maxDailyLossPct / 100.0;
      double dayLoss = st.dayStartEquity - equity;
      if(dayLoss >= dayLimit)
         out += "DAILY_LOSS_LIMIT;";
      else
         if(dayLoss + plannedRisk > dayLimit + 1e-9)
            out += "DAILY_LOSS_BUDGET;";
      double floorEquity = st.peakEquity * (1.0 - lim.maxDrawdownPct / 100.0);
      if(equity <= floorEquity)
         out += "MAX_DRAWDOWN;";
      else
         if(equity - plannedRisk < floorEquity - 1e-9)
            out += "DRAWDOWN_BUDGET;";
     }
   return(out);
  }

#endif
