//+------------------------------------------------------------------+
//| ATO_Thybor_MakeTestSymbol.mq5 — SCRIPT de l'environnement MT5     |
//| isolé du projet seulement. Crée le symbole personnalisé           |
//| XAUUSD.TB : toutes les propriétés de XAUUSD (or, USD, 100 onces)  |
//| et ses barres M1 d'une période, sous un nom AVEC SUFFIXE, pour    |
//| tester la reconnaissance de l'édition Thybor. Aucune fonction     |
//| d'ordre. Inutile chez Thybor.                                     |
//+------------------------------------------------------------------+
#property strict
#property script_show_inputs false

void Report(const string text)
  {
   int h = FileOpen("ATO\\thybor_symbol_result.txt", FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(h != INVALID_HANDLE) { FileWrite(h, text); FileClose(h); }
   Print("ATO Thybor : ", text);
  }

void OnStart()
  {
   const string origin = "XAUUSD", name = "XAUUSD.TB";
   datetime from = D'2024.01.01 00:00', to = D'2024.04.01 00:00';
   bool custom = false;
   if(SymbolExist(name, custom))
     {
      if(!custom) { Report("ECHEC un symbole non personnalise porte ce nom"); return; }
      SymbolSelect(name, false);
      CustomSymbolDelete(name);
     }
   if(!CustomSymbolCreate(name, "ATO_Thybor", origin)) { Report("ECHEC creation " + IntegerToString(GetLastError())); Sleep(1000); TerminalClose(0); return; }
   MqlRates rates[];
   int n = 0;
   for(int k = 0; k < 90 && n <= 0; k++)         // the history of the origin may still be downloading
     {
      n = CopyRates(origin, PERIOD_M1, from, to, rates);
      if(n <= 0)
         Sleep(2000);
     }
   if(n <= 0) { Report("ECHEC barres M1 " + IntegerToString(GetLastError())); Sleep(1000); TerminalClose(0); return; }
   int done = CustomRatesUpdate(name, rates);
   SymbolSelect(name, true);
   Report(StringFormat("OK %s base=%s profit=%s contrat=%.0f mode=%d barres=%d/%d premiere=%s derniere=%s", name,
                       SymbolInfoString(name, SYMBOL_CURRENCY_BASE), SymbolInfoString(name, SYMBOL_CURRENCY_PROFIT),
                       SymbolInfoDouble(name, SYMBOL_TRADE_CONTRACT_SIZE), (int)SymbolInfoInteger(name, SYMBOL_TRADE_CALC_MODE),
                       done, n, TimeToString(rates[0].time), TimeToString(rates[n - 1].time)));
   Sleep(3000);
   TerminalClose(0);
  }
