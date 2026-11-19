//+------------------------------------------------------------------+
//| ATO_Frontier_ImportTicks.mq5 — SCRIPT d'import de données,       |
//| environnement MT5 isolé de la mission Frontier seulement.        |
//|                                                                  |
//| Crée un symbole PERSONNALISÉ (aucun courtier derrière) et y      |
//| charge les cotations écrites par mt5/frontier_tester.py dans le  |
//| dossier commun. Aucune fonction d'ordre, aucun compte : le       |
//| Strategy Tester peut ensuite tourner sur ce symbole hors ligne.  |
//+------------------------------------------------------------------+
#property strict
#property description "Import de cotations vers un symbole personnalise. Aucun ordre."

// fichiers binaires du dossier commun, écrits par mt5/frontier_tester.py (petit-boutiste, sans bourrage)
struct FrTick { long t_msc; double bid; double ask; };                                        // 24 octets
struct FrBar  { long t; double o; double h; double l; double c; long tickvol; long spread; };  // 56 octets

string SpecValue(const string text, const string key)
  {
   string lines[];
   int n = StringSplit(text, '\n', lines);
   for(int i = 0; i < n; i++)
     {
      int eq = StringFind(lines[i], "=");
      if(eq > 0 && StringSubstr(lines[i], 0, eq) == key)
        {
         string v = StringSubstr(lines[i], eq + 1);
         StringTrimRight(v);
         return(v);
        }
     }
   return("");
  }

void Report(const string text)
  {
   int h = FileOpen("ATO\\import_result.txt", FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(h != INVALID_HANDLE)
     {
      FileWrite(h, text);
      FileClose(h);
     }
   Print("ATO import : ", text);
  }

void Progress(const string step)
  {
   int h = FileOpen("ATO\\import_progress.txt", FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(h != INVALID_HANDLE)
     {
      FileWrite(h, step);
      FileClose(h);
     }
  }

void OnStart()
  {
   Progress("debut");
   int hs = FileOpen("ATO\\import_spec.txt", FILE_READ | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(hs == INVALID_HANDLE)
     {
      Report("ECHEC spec absente");
      return;
     }
   string spec = "";
   while(!FileIsEnding(hs))
      spec += FileReadString(hs) + "\n";
   FileClose(hs);
   string name = SpecValue(spec, "symbol");
   if(name == "" || StringFind(name, ".F") < 0)
     {
      Report("ECHEC nom de symbole invalide (suffixe .F obligatoire) : " + name);
      return;
     }
   bool custom = false;
   if(SymbolExist(name, custom))
     {
      if(!custom)
        {
         Report("ECHEC un symbole non personnalise porte ce nom");
         return;
        }
      SymbolSelect(name, false);
      if(!CustomSymbolDelete(name))
        {
         Report("ECHEC suppression de l'ancien symbole personnalise " + IntegerToString(GetLastError()));
         return;
        }
     }
   if(!CustomSymbolCreate(name, "ATO_Frontier"))
     {
      Report("ECHEC creation " + IntegerToString(GetLastError()));
      return;
     }
   int digits = (int)StringToInteger(SpecValue(spec, "digits"));
   string bad = "";
   if(!CustomSymbolSetInteger(name, SYMBOL_DIGITS, digits)) { bad += "SYMBOL_DIGITS:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetInteger(name, SYMBOL_SPREAD_FLOAT, 1)) { bad += "SYMBOL_SPREAD_FLOAT:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetInteger(name, SYMBOL_CHART_MODE, SYMBOL_CHART_MODE_BID)) { bad += "SYMBOL_CHART_MODE:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetInteger(name, SYMBOL_TRADE_CALC_MODE, SYMBOL_CALC_MODE_CFDLEVERAGE)) { bad += "SYMBOL_TRADE_CALC_MODE:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetInteger(name, SYMBOL_TRADE_MODE, SYMBOL_TRADE_MODE_FULL)) { bad += "SYMBOL_TRADE_MODE:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetInteger(name, SYMBOL_TRADE_EXEMODE, SYMBOL_TRADE_EXECUTION_MARKET)) { bad += "SYMBOL_TRADE_EXEMODE:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetInteger(name, SYMBOL_FILLING_MODE, SYMBOL_FILLING_FOK | SYMBOL_FILLING_IOC)) { bad += "SYMBOL_FILLING_MODE:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetInteger(name, SYMBOL_ORDER_MODE, 127)) { bad += "SYMBOL_ORDER_MODE:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetInteger(name, SYMBOL_TRADE_STOPS_LEVEL, StringToInteger(SpecValue(spec, "stops_level")))) { bad += "SYMBOL_TRADE_STOPS_LEVEL:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetInteger(name, SYMBOL_TRADE_FREEZE_LEVEL, 0)) { bad += "SYMBOL_TRADE_FREEZE_LEVEL:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetInteger(name, SYMBOL_SWAP_MODE, SYMBOL_SWAP_MODE_DISABLED)) { bad += "SYMBOL_SWAP_MODE:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetDouble(name, SYMBOL_POINT, StringToDouble(SpecValue(spec, "point")))) { bad += "SYMBOL_POINT:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetDouble(name, SYMBOL_TRADE_TICK_SIZE, StringToDouble(SpecValue(spec, "point")))) { bad += "SYMBOL_TRADE_TICK_SIZE:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetDouble(name, SYMBOL_TRADE_CONTRACT_SIZE, StringToDouble(SpecValue(spec, "contract_size")))) { bad += "SYMBOL_TRADE_CONTRACT_SIZE:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetDouble(name, SYMBOL_TRADE_TICK_VALUE, StringToDouble(SpecValue(spec, "point")) * StringToDouble(SpecValue(spec, "contract_size")))) { bad += "SYMBOL_TRADE_TICK_VALUE:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetDouble(name, SYMBOL_VOLUME_STEP, StringToDouble(SpecValue(spec, "volume_step")))) { bad += "SYMBOL_VOLUME_STEP:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetDouble(name, SYMBOL_VOLUME_MAX, StringToDouble(SpecValue(spec, "volume_max")))) { bad += "SYMBOL_VOLUME_MAX:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetDouble(name, SYMBOL_VOLUME_MIN, StringToDouble(SpecValue(spec, "volume_min")))) { bad += "SYMBOL_VOLUME_MIN:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetDouble(name, SYMBOL_MARGIN_INITIAL, 0.0)) { bad += "SYMBOL_MARGIN_INITIAL:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetString(name, SYMBOL_CURRENCY_BASE, "USD")) { bad += "SYMBOL_CURRENCY_BASE:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetString(name, SYMBOL_CURRENCY_PROFIT, "USD")) { bad += "SYMBOL_CURRENCY_PROFIT:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetString(name, SYMBOL_CURRENCY_MARGIN, "USD")) { bad += "SYMBOL_CURRENCY_MARGIN:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   if(!CustomSymbolSetString(name, SYMBOL_DESCRIPTION, "ATO Frontier, donnees de recherche, aucun courtier")) { bad += "SYMBOL_DESCRIPTION:" + IntegerToString(GetLastError()) + " "; ResetLastError(); }
   for(int d = 0; d < 7; d++)
     {
      CustomSymbolSetSessionQuote(name, (ENUM_DAY_OF_WEEK)d, 0, 0, 86400);
      CustomSymbolSetSessionTrade(name, (ENUM_DAY_OF_WEEK)d, 0, 0, 86400);
     }
   if(bad != "")
     {
      Report("ECHEC proprietes " + bad);
      return;
     }
   Progress("symbole cree");
   //--- barres M1
   int hb = FileOpen("ATO\\import_bars.bin", FILE_READ | FILE_BIN | FILE_COMMON);
   if(hb == INVALID_HANDLE)
     {
      Report("ECHEC barres absentes");
      return;
     }
   long nbars = 0;
   MqlRates rates[];
   FrBar b;
   const int CH = 100000;
   ArrayResize(rates, CH);
   int k = 0;
   while(!FileIsEnding(hb))
     {
      if(FileReadStruct(hb, b) != sizeof(FrBar))
         break;
      rates[k].time = (datetime)b.t;
      rates[k].open = b.o;
      rates[k].high = b.h;
      rates[k].low = b.l;
      rates[k].close = b.c;
      rates[k].tick_volume = b.tickvol;
      rates[k].spread = (int)b.spread;
      rates[k].real_volume = 0;
      k++;
      if(k == CH)
        {
         if(CustomRatesUpdate(name, rates) != k) { Report("ECHEC barres " + IntegerToString(GetLastError())); FileClose(hb); return; }
         nbars += k;
         k = 0;
        }
     }
   FileClose(hb);
   if(k > 0)
     {
      ArrayResize(rates, k);
      if(CustomRatesUpdate(name, rates) != k) { Report("ECHEC barres fin " + IntegerToString(GetLastError())); return; }
      nbars += k;
     }
   Progress("barres importees : " + IntegerToString(nbars));
   //--- cotations, par blocs consécutifs (CustomTicksReplace remplace l'intervalle [premier, dernier])
   int ht = FileOpen("ATO\\import_ticks.bin", FILE_READ | FILE_BIN | FILE_COMMON);
   if(ht == INVALID_HANDLE)
     {
      Report("ECHEC cotations absentes");
      return;
     }
   long nticks = 0;
   MqlTick ticks[];
   FrTick t;
   const int TCH = 200000;
   ArrayResize(ticks, TCH);
   k = 0;
   while(true)
     {
      bool more = !FileIsEnding(ht) && FileReadStruct(ht, t) == sizeof(FrTick);
      if(more)
        {
         ZeroMemory(ticks[k]);
         ticks[k].time = (datetime)(t.t_msc / 1000);
         ticks[k].time_msc = t.t_msc;
         ticks[k].bid = t.bid;
         ticks[k].ask = t.ask;
         ticks[k].flags = TICK_FLAG_BID | TICK_FLAG_ASK;
         k++;
        }
      if(k == TCH || (!more && k > 0))
        {
         ArrayResize(ticks, k);
         int done = CustomTicksReplace(name, ticks[0].time_msc, ticks[k - 1].time_msc, ticks);
         if(done != k)
           {
            Report("ECHEC cotations " + IntegerToString(done) + "/" + IntegerToString(k) + " erreur " + IntegerToString(GetLastError()));
            FileClose(ht);
            return;
           }
         nticks += k;
         k = 0;
         ArrayResize(ticks, TCH);
        }
      if(!more)
         break;
     }
   FileClose(ht);
   SymbolSelect(name, true);
   Report("OK symbole=" + name + " barres=" + IntegerToString(nbars) + " cotations=" + IntegerToString(nticks));
   Sleep(3000);
   TerminalClose(0);   // fermeture propre : l'historique du symbole est écrit sur disque
  }
//+------------------------------------------------------------------+
