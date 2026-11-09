//+------------------------------------------------------------------+
//| AtoPilotCore.mqh — pure rules added by ATO Gold Pilot: contract   |
//| check, retry check, run state, and the state kept across a        |
//| restart. No order, no file, no market access here:                |
//| ATO_PilotCore_Tests checks every function.                        |
//+------------------------------------------------------------------+
#ifndef ATO_PILOT_CORE_MQH
#define ATO_PILOT_CORE_MQH

struct AtoSaved
  {
   double            peakEquity;
   double            dayStartEquity;
   int               dayKey;
   int               tradesToday;
   long              pauseUntil;
   int               consecLosses;
   bool              dayStopped;
   bool              halted;
   string            haltReason;
  };

//--- Reasons this symbol or account is refused, ";"-separated. Empty = allowed. A prefix "XAU" is not enough: lots and money depend on all this.
string AtoContractBlock(const string symbol, const double contractSize, const string profitCcy, const string accountCcy, const bool hedging)
  {
   string out = "";
   if(symbol != "XAUUSD")
      out += "SYMBOL_NOT_XAUUSD;";
   if(MathAbs(contractSize - 100.0) > 1e-9)
      out += "CONTRACT_NOT_100_OZ;";
   if(profitCcy != "USD")
      out += "PROFIT_CURRENCY_NOT_USD;";
   if(accountCcy != "USD")
      out += "ACCOUNT_CURRENCY_NOT_USD;";
   if(!hedging)
      out += "ACCOUNT_NOT_HEDGING;";
   return(out);
  }

//--- After a refused price, a new attempt must still satisfy what the first one was checked against.
bool AtoRetryAllowed(const double spreadPoints, const double maxSpreadPoints, const double marginFree, const double marginNeeded)
  {
   return(spreadPoints <= maxSpreadPoints && marginNeeded > 0.0 && marginFree >= marginNeeded * 1.5);
  }

//--- Which alert a change of the terminal's link gives. Empty = no change.
string AtoLinkEvent(const bool wasConnected, const bool connected)
  {
   if(wasConnected == connected)
      return("");
   return(connected ? "RECONNECTED" : "DISCONNECTED");
  }

//--- A refused close that cannot succeed soon waits; any other is retried quickly. One request per tick would flood the server and the journal.
int AtoCloseRetrySeconds(const uint retcode, const int waitSeconds)
  {
   if(retcode == TRADE_RETCODE_MARKET_CLOSED || retcode == TRADE_RETCODE_TRADE_DISABLED || retcode == TRADE_RETCODE_SERVER_DISABLES_AT
      || retcode == TRADE_RETCODE_CLIENT_DISABLES_AT || retcode == TRADE_RETCODE_CONNECTION)
      return(waitSeconds);
   return(1);
  }

//--- What the panel and the status file show. The order matters: the most binding state wins.
string AtoRunState(const bool halted, const bool dayStopped, const datetime pauseUntil, const datetime now)
  {
   if(halted)
      return("ARRET");
   if(dayStopped)
      return("ARRET_JOUR");
   if(now < pauseUntil)
      return("PAUSE");
   return("ACTIF");
  }

string AtoStateEncode(const AtoSaved &s)
  {
   string reason = s.haltReason;
   StringReplace(reason, ";", ",");
   StringReplace(reason, "=", ":");
   return(StringFormat("v=1;peak=%.2f;day_start=%.2f;day_key=%d;trades=%d;pause=%I64d;losses=%d;day_stopped=%d;halted=%d;reason=%s",
                       s.peakEquity, s.dayStartEquity, s.dayKey, s.tradesToday, s.pauseUntil, s.consecLosses, s.dayStopped ? 1 : 0, s.halted ? 1 : 0, reason));
  }

//--- Every field must be present and sane. False means the state is unknown: the robot must not start as if nothing had happened.
bool AtoStateDecode(const string text, AtoSaved &s)
  {
   string parts[];
   int n = StringSplit(text, ';', parts);
   if(n != 10 || parts[0] != "v=1")
      return(false);
   string keys[9] = {"peak", "day_start", "day_key", "trades", "pause", "losses", "day_stopped", "halted", "reason"};
   string values[9];
   for(int i = 0; i < 9; i++)
     {
      string kv[];
      if(StringSplit(parts[i + 1], '=', kv) != 2 || kv[0] != keys[i])
         return(false);
      values[i] = kv[1];
     }
   s.peakEquity = StringToDouble(values[0]);
   s.dayStartEquity = StringToDouble(values[1]);
   s.dayKey = (int)StringToInteger(values[2]);
   s.tradesToday = (int)StringToInteger(values[3]);
   s.pauseUntil = StringToInteger(values[4]);
   s.consecLosses = (int)StringToInteger(values[5]);
   s.dayStopped = values[6] == "1";
   s.halted = values[7] == "1";
   s.haltReason = values[8];
   if(s.peakEquity <= 0.0 || s.dayStartEquity <= 0.0 || s.tradesToday < 0 || s.consecLosses < 0)
      return(false);
   if((values[6] != "0" && values[6] != "1") || (values[7] != "0" && values[7] != "1"))
      return(false);
   return(true);
  }

#endif
