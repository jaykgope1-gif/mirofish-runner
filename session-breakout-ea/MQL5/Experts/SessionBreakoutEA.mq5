//+------------------------------------------------------------------+
//|                                            SessionBreakoutEA.mq5 |
//|                                   Copyright 2026, Job Kgope      |
//|                                                                  |
//| Session range breakout Expert Advisor for MetaTrader 5.          |
//| Marks the high and low of a time window (server time) and opens  |
//| at most one Buy and one Sell per day when price breaks out.      |
//+------------------------------------------------------------------+
#property copyright   "Copyright 2026, Job Kgope"
#property version     "1.00"
#property description "Session Breakout EA: builds a high/low range from M1 data between two hours"
#property description "(server time) and trades the breakout. At most one Buy and one Sell per day."
#property description "Every trade has a stop loss. Fixed or risk-based lot size. Optional trailing stop."

#include <Trade\Trade.mqh>

//--------------------------------------------------------------------
// ACCOUNT LOCK FOR DIRECT SALES (Payhip etc.)
// Put the buyer's MT5 login number here and compile one copy per buyer.
// For the MQL5 Market keep this at 0: MQL5 does its own licensing.
//--------------------------------------------------------------------
#define LOCKED_ACCOUNT 0

#define EA_NAME            "Session Breakout EA"
#define EA_VERSION         "1.00"
#define MAX_HARD_FAILURES  3      // send failures per side per day before giving up
#define PANEL_ROWS         8

//--- inputs ---------------------------------------------------------
input group "Account"
input long     AuthorizedAccount  = 0;           // Authorized account login (0 = any account)

input group "Lot size"
input double   FixedLotSize       = 0.01;        // Fixed lot (used when RiskPercent = 0)
input double   RiskPercent        = 0.0;         // Risk per trade, % of balance (0 = use fixed lot)

input group "Session (broker server time)"
input int      RangeStartHour     = 8;           // Range start hour (0-22)
input int      RangeEndHour       = 10;          // Range end hour = first hour entries are allowed (1-23)
input int      TradeEndHour       = 18;          // No new entries from this hour (2-24)
input int      CloseAtHour        = -1;          // Close this EA's positions at this hour (-1 = off)

input group "Trade"
input double   StopLossPips       = 30.0;        // Stop loss, pips (required)
input double   TakeProfitPips     = 60.0;        // Take profit, pips (0 = no take profit)
input double   TrailingStopPips   = 0.0;         // Trailing stop, pips (0 = off)
input double   TrailingStepPips   = 1.0;         // Minimum trailing move, pips
input double   BreakoutBufferPips = 0.0;         // Extra distance beyond the range before entry, pips
input double   MaxSpreadPips      = 0.0;         // Skip entry if spread is wider, pips (0 = off)
input double   GoldPipSize        = 0.10;        // Pip size for gold (XAU / GOLD symbols)
input ulong    MagicNumber        = 20261213;    // Magic number
input ulong    MaxSlippagePoints  = 30;          // Max slippage, points
input string   TradeComment       = "SessionBreakout"; // Order comment

input group "Display"
input bool     ShowPanel          = true;        // Show on-chart panel
input bool     DrawRange          = true;        // Draw the range box on the chart

//--- state ------------------------------------------------------------
CTrade   g_trade;
string   g_prefix         = "SBEA_";   // chart object name prefix
double   g_pip            = 0.0;
bool     g_hedging        = true;
bool     g_graphics       = true;
int      g_lockState      = 1;      // 1 ok, 0 waiting for login, -1 wrong account

datetime g_day            = 0;
datetime g_rangeStart     = 0;
datetime g_rangeEnd       = 0;
datetime g_tradeEnd       = 0;
bool     g_rangeReady     = false;
double   g_rangeHigh      = 0.0;
double   g_rangeLow       = 0.0;

bool     g_buyTaken       = false;
bool     g_sellTaken      = false;
int      g_buyFailures    = 0;
int      g_sellFailures   = 0;
datetime g_buyNextTry     = 0;
datetime g_sellNextTry    = 0;
datetime g_closeNextTry   = 0;
datetime g_trailNextTry   = 0;

string   g_status         = "";
string   g_buyNote        = "";
string   g_sellNote       = "";

//--- prototypes -------------------------------------------------------
datetime AddSeconds(const datetime t, const long seconds);
string   HourText(const int hour);
string   PriceText(const double price);
double   PipSizeForSymbol();
double   NormalizePrice(const double price);
int      VolumeDigits(const double step);
double   FloorToStep(const double lots);
double   ClampVolume(const double lots);
double   MinStopDistance();
double   FreezeDistance();
bool     IsOurPosition();
double   SymbolOpenVolume();
double   ApplyVolumeLimit(const double lots);
double   FitToMargin(const ENUM_ORDER_TYPE type, const double lots, const double price);
double   RiskLots(const ENUM_ORDER_TYPE type, const double entry, const double sl);
int      CheckAccountLock();
bool     ValidateInputs(string &why);
void     SetStatus(const string text, const bool log);
void     MarkTodayTrades();
void     SetupDay(const datetime now);
bool     CalcRange();
bool     TradingAllowed(string &why);
bool     IsSoftRetcode(const uint rc);
bool     TryOpen(const bool isBuy, const datetime now);
void     CheckEntries(const datetime now);
void     ManageTrailing(const datetime now);
void     CloseAtHourCheck(const datetime now);
void     PanelLine(const int row, const string text, const color clr);
void     UpdatePanel();
void     DrawRangeObjects();

//+------------------------------------------------------------------+
//| Small helpers                                                    |
//+------------------------------------------------------------------+
datetime AddSeconds(const datetime t, const long seconds)
  {
   return (datetime)((long)t + seconds);
  }

string HourText(const int hour)
  {
   return StringFormat("%02d:00", hour);
  }

string PriceText(const double price)
  {
   return DoubleToString(price, _Digits);
  }

//--- pip size: 5/3-digit quotes = 10 points, 4/2-digit = 1 point, gold = input
double PipSizeForSymbol()
  {
   string name = _Symbol;
   StringToUpper(name);
   if(StringFind(name, "XAU") >= 0 || StringFind(name, "GOLD") >= 0)
      return GoldPipSize;

   int    digits = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double point  = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   if(digits == 5 || digits == 3)
      return point * 10.0;
   return point;
  }

double NormalizePrice(const double price)
  {
   double tick = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double p    = price;
   if(tick > 0.0)
      p = MathRound(p / tick) * tick;
   return NormalizeDouble(p, _Digits);
  }

int VolumeDigits(const double step)
  {
   int digits = 0;
   while(digits < 8)
     {
      double scaled = step * MathPow(10.0, digits);
      if(MathAbs(scaled - MathRound(scaled)) < 1e-7)
         break;
      digits++;
     }
   return digits;
  }

//--- round a lot size DOWN to the volume step (never rounds up risk)
double FloorToStep(const double lots)
  {
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(step <= 0.0)
      step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   if(step <= 0.0)
      return NormalizeDouble(lots, 2);
   double floored = MathFloor(lots / step + 1e-9) * step;
   return NormalizeDouble(floored, VolumeDigits(step));
  }

//--- fixed lot: snap to step and keep inside broker min/max
double ClampVolume(const double lots)
  {
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double v    = FloorToStep(lots);
   if(v < vmin)
      v = vmin;
   if(vmax > 0.0 && v > vmax)
      v = FloorToStep(vmax);
   return v;
  }

//--- broker minimum distance for SL/TP, with one point of safety
double MinStopDistance()
  {
   long level = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL);
   if(level <= 0)
      return 0.0;
   return (double)(level + 1) * _Point;
  }

double FreezeDistance()
  {
   long level = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_FREEZE_LEVEL);
   if(level <= 0)
      return 0.0;
   return (double)level * _Point;
  }

//--- call after PositionGetTicket(): is the selected position ours?
bool IsOurPosition()
  {
   if(PositionGetString(POSITION_SYMBOL) != _Symbol)
      return false;
   return ((ulong)PositionGetInteger(POSITION_MAGIC) == MagicNumber);
  }

double SymbolOpenVolume()
  {
   double total = 0.0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0)
         continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol)
         total += PositionGetDouble(POSITION_VOLUME);
     }
   return total;
  }

//--- respect SYMBOL_VOLUME_LIMIT (max total volume on the symbol)
double ApplyVolumeLimit(const double lots)
  {
   double limit = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_LIMIT);
   if(limit <= 0.0)
      return lots;
   double room = FloorToStep(limit - SymbolOpenVolume());
   if(room < SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN))
      return 0.0;
   if(lots > room)
      return room;
   return lots;
  }

//--- cut the lot down until the margin fits in free margin (0 = cannot fit)
double FitToMargin(const ENUM_ORDER_TYPE type, const double lots, const double price)
  {
   double freeMargin = AccountInfoDouble(ACCOUNT_MARGIN_FREE);
   double vmin       = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double step       = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(step <= 0.0)
      step = vmin;

   double margin = 0.0;
   if(!OrderCalcMargin(type, _Symbol, lots, price, margin))
     {
      Print(EA_NAME, ": OrderCalcMargin failed, error ", GetLastError());
      return 0.0;
     }
   if(margin <= freeMargin * 0.98)
      return lots;
   if(margin <= 0.0 || lots <= 0.0)
      return 0.0;

   //--- margin is linear in volume: estimate, then step down until it fits
   double v = FloorToStep(lots * (freeMargin * 0.95) / margin);
   for(int i = 0; i < 1000 && v >= vmin && step > 0.0; i++)
     {
      double m = 0.0;
      if(!OrderCalcMargin(type, _Symbol, v, price, m))
         return 0.0;
      if(m <= freeMargin * 0.98)
         return v;
      v = FloorToStep(v - step);
     }
   return 0.0;
  }

//--- lot size so that hitting the stop loses RiskPercent of balance
double RiskLots(const ENUM_ORDER_TYPE type, const double entry, const double sl)
  {
   double riskMoney  = AccountInfoDouble(ACCOUNT_BALANCE) * RiskPercent / 100.0;
   double lossPerLot = 0.0;
   double profit     = 0.0;

   if(OrderCalcProfit(type, _Symbol, 1.0, entry, sl, profit))
      lossPerLot = MathAbs(profit);

   if(lossPerLot <= 0.0)
     {
      double tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS);
      if(tickValue <= 0.0)
         tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
      double tickSize = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
      if(tickValue > 0.0 && tickSize > 0.0)
         lossPerLot = MathAbs(entry - sl) / tickSize * tickValue;
     }
   if(lossPerLot <= 0.0 || riskMoney <= 0.0)
      return 0.0;
   return riskMoney / lossPerLot;
  }

//+------------------------------------------------------------------+
//| Account lock: 1 = ok, 0 = login not known yet, -1 = wrong account |
//+------------------------------------------------------------------+
int CheckAccountLock()
  {
   if(MQLInfoInteger(MQL_TESTER))
      return 1;                       // backtests are always allowed
   long locked = LOCKED_ACCOUNT;
   if(locked == 0 && AuthorizedAccount == 0)
      return 1;
   long login = AccountInfoInteger(ACCOUNT_LOGIN);
   if(login == 0)
      return 0;
   if(locked != 0 && login != locked)
      return -1;
   if(AuthorizedAccount != 0 && login != AuthorizedAccount)
      return -1;
   return 1;
  }

bool ValidateInputs(string &why)
  {
   if(RiskPercent < 0.0 || RiskPercent > 50.0)
     { why = "RiskPercent must be between 0 and 50"; return false; }
   if(RiskPercent == 0.0 && FixedLotSize <= 0.0)
     { why = "FixedLotSize must be above 0 when RiskPercent is 0"; return false; }
   if(RangeStartHour < 0 || RangeStartHour > 22)
     { why = "RangeStartHour must be 0-22"; return false; }
   if(RangeEndHour <= RangeStartHour || RangeEndHour > 23)
     { why = "RangeEndHour must be after RangeStartHour and at most 23"; return false; }
   if(TradeEndHour <= RangeEndHour || TradeEndHour > 24)
     { why = "TradeEndHour must be after RangeEndHour and at most 24"; return false; }
   if(CloseAtHour != -1 && (CloseAtHour < TradeEndHour || CloseAtHour > 23))
     { why = "CloseAtHour must be -1 (off) or between TradeEndHour and 23"; return false; }
   if(StopLossPips <= 0.0)
     { why = "StopLossPips must be above 0"; return false; }
   if(TakeProfitPips < 0.0 || TrailingStopPips < 0.0 || TrailingStepPips < 0.0 ||
      BreakoutBufferPips < 0.0 || MaxSpreadPips < 0.0)
     { why = "Pip inputs cannot be negative"; return false; }
   if(GoldPipSize <= 0.0)
     { why = "GoldPipSize must be above 0"; return false; }
   if(StringLen(TradeComment) > 31)
     { why = "TradeComment must be 31 characters or fewer"; return false; }
   return true;
  }

void SetStatus(const string text, const bool log)
  {
   if(text == g_status)
      return;
   g_status = text;
   if(log)
      Print(EA_NAME, ": ", text);
  }

//+------------------------------------------------------------------+
//| Mark sides already traded today (history + open positions).      |
//| Only ever sets flags to true, so a fresh fill is never forgotten.|
//+------------------------------------------------------------------+
void MarkTodayTrades()
  {
   if(HistorySelect(g_day, AddSeconds(TimeCurrent(), 86400)))
     {
      int total = HistoryDealsTotal();
      for(int i = 0; i < total; i++)
        {
         ulong deal = HistoryDealGetTicket(i);
         if(deal == 0)
            continue;
         if(HistoryDealGetString(deal, DEAL_SYMBOL) != _Symbol)
            continue;
         if((ulong)HistoryDealGetInteger(deal, DEAL_MAGIC) != MagicNumber)
            continue;
         if(HistoryDealGetInteger(deal, DEAL_ENTRY) != DEAL_ENTRY_IN)
            continue;
         if((datetime)HistoryDealGetInteger(deal, DEAL_TIME) < g_day)
            continue;
         long type = HistoryDealGetInteger(deal, DEAL_TYPE);
         if(type == DEAL_TYPE_BUY)
            g_buyTaken = true;
         else if(type == DEAL_TYPE_SELL)
            g_sellTaken = true;
        }
     }

   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0 || !IsOurPosition())
         continue;
      if((datetime)PositionGetInteger(POSITION_TIME) < g_day)
         continue;
      if(PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY)
         g_buyTaken = true;
      else
         g_sellTaken = true;
     }
  }

//--- reset the daily state when the server date changes
void SetupDay(const datetime now)
  {
   if(now <= 0)
      return;
   datetime day = (datetime)((long)now - (long)now % 86400);
   if(day == g_day)
      return;

   g_day          = day;
   g_rangeStart   = AddSeconds(day, (long)RangeStartHour * 3600);
   g_rangeEnd     = AddSeconds(day, (long)RangeEndHour * 3600);
   g_tradeEnd     = AddSeconds(day, (long)TradeEndHour * 3600);
   g_rangeReady   = false;
   g_rangeHigh    = 0.0;
   g_rangeLow     = 0.0;
   g_buyTaken     = false;
   g_sellTaken    = false;
   g_buyFailures  = 0;
   g_sellFailures = 0;
   g_buyNextTry   = 0;
   g_sellNextTry  = 0;
   g_buyNote      = "";
   g_sellNote     = "";
   MarkTodayTrades();
  }

//+------------------------------------------------------------------+
//| High/low of the M1 bars that open in [rangeStart, rangeEnd)      |
//+------------------------------------------------------------------+
bool CalcRange()
  {
   int first = iBarShift(_Symbol, PERIOD_M1, g_rangeStart, false);
   int last  = iBarShift(_Symbol, PERIOD_M1, AddSeconds(g_rangeEnd, -1), false);
   if(first < 0 || last < 0)
      return false;

   //--- iBarShift returns the nearest bar if there is a gap; step inside the window
   if(iTime(_Symbol, PERIOD_M1, first) < g_rangeStart)
      first--;
   if(iTime(_Symbol, PERIOD_M1, last) >= g_rangeEnd)
      last++;
   if(first < last || last < 0)
      return false;

   datetime tFirst = iTime(_Symbol, PERIOD_M1, first);
   datetime tLast  = iTime(_Symbol, PERIOD_M1, last);
   if(tFirst < g_rangeStart || tFirst >= g_rangeEnd || tLast < g_rangeStart || tLast >= g_rangeEnd)
      return false;

   int count = first - last + 1;
   int hi = iHighest(_Symbol, PERIOD_M1, MODE_HIGH, count, last);
   int lo = iLowest(_Symbol, PERIOD_M1, MODE_LOW, count, last);
   if(hi < 0 || lo < 0)
      return false;

   double high = iHigh(_Symbol, PERIOD_M1, hi);
   double low  = iLow(_Symbol, PERIOD_M1, lo);
   if(high <= 0.0 || low <= 0.0 || high < low)
      return false;

   g_rangeHigh = high;
   g_rangeLow  = low;
   return true;
  }

bool TradingAllowed(string &why)
  {
   if(!TerminalInfoInteger(TERMINAL_TRADE_ALLOWED))
     { why = "Algo Trading is switched off in the terminal"; return false; }
   if(!MQLInfoInteger(MQL_TRADE_ALLOWED))
     { why = "Allow Algo Trading is off in the EA settings"; return false; }
   if(!AccountInfoInteger(ACCOUNT_TRADE_EXPERT))
     { why = "The broker does not allow EAs on this account"; return false; }
   if(!AccountInfoInteger(ACCOUNT_TRADE_ALLOWED))
     { why = "Trading is not allowed on this account"; return false; }
   long limit = AccountInfoInteger(ACCOUNT_LIMIT_ORDERS);
   if(limit > 0 && PositionsTotal() + OrdersTotal() >= limit)
     { why = "Account order limit reached"; return false; }
   return true;
  }

//--- temporary problems: retry soon, do not count as a failure
bool IsSoftRetcode(const uint rc)
  {
   return (rc == TRADE_RETCODE_REQUOTE || rc == TRADE_RETCODE_PRICE_CHANGED ||
           rc == TRADE_RETCODE_PRICE_OFF || rc == TRADE_RETCODE_TIMEOUT ||
           rc == TRADE_RETCODE_CONNECTION || rc == TRADE_RETCODE_MARKET_CLOSED ||
           rc == TRADE_RETCODE_TOO_MANY_REQUESTS || rc == TRADE_RETCODE_SERVER_DISABLES_AT ||
           rc == TRADE_RETCODE_CLIENT_DISABLES_AT);
  }

//+------------------------------------------------------------------+
//| Open one market order with SL/TP after all pre-trade checks      |
//+------------------------------------------------------------------+
bool TryOpen(const bool isBuy, const datetime now)
  {
   string side = isBuy ? "Buy" : "Sell";

   //--- the deal may already exist (e.g. after a timeout): check history first
   MarkTodayTrades();
   if((isBuy && g_buyTaken) || (!isBuy && g_sellTaken))
      return true;

   long tradeMode = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_MODE);
   bool sideOk = (tradeMode == SYMBOL_TRADE_MODE_FULL) ||
                 (isBuy && tradeMode == SYMBOL_TRADE_MODE_LONGONLY) ||
                 (!isBuy && tradeMode == SYMBOL_TRADE_MODE_SHORTONLY);
   if(!sideOk)
     {
      SetStatus(side + " not allowed on this symbol by the broker", true);
      if(isBuy) g_buyNextTry = AddSeconds(now, 300); else g_sellNextTry = AddSeconds(now, 300);
      return false;
     }

   //--- netting account: a new order would close or reverse the open position
   if(!g_hedging && PositionSelect(_Symbol))
     {
      SetStatus("Netting account: waiting for the open position on " + _Symbol + " to close", true);
      if(isBuy) g_buyNextTry = AddSeconds(now, 60); else g_sellNextTry = AddSeconds(now, 60);
      return false;
     }

   MqlTick tick;
   if(!SymbolInfoTick(_Symbol, tick) || tick.bid <= 0.0 || tick.ask <= 0.0)
      return false;

   double entry   = isBuy ? tick.ask : tick.bid;
   double slDist  = StopLossPips * g_pip;
   double tpDist  = TakeProfitPips * g_pip;
   double minDist = MinStopDistance();
   double sl = 0.0, tp = 0.0;

   //--- stops are measured from the closing price (Bid for Buy, Ask for Sell)
   if(isBuy)
     {
      sl = NormalizePrice(MathMin(tick.ask - slDist, tick.bid - minDist));
      tp = (tpDist > 0.0) ? NormalizePrice(MathMax(tick.ask + tpDist, tick.bid + minDist)) : 0.0;
     }
   else
     {
      sl = NormalizePrice(MathMax(tick.bid + slDist, tick.ask + minDist));
      tp = (tpDist > 0.0) ? NormalizePrice(MathMin(tick.bid - tpDist, tick.ask - minDist)) : 0.0;
     }
   if(sl <= 0.0 || (tpDist > 0.0 && tp <= 0.0))
     {
      SetStatus(side + ": stop loss or take profit would be at or below zero", true);
      if(isBuy) g_buyNextTry = AddSeconds(now, 300); else g_sellNextTry = AddSeconds(now, 300);
      return false;
     }

   ENUM_ORDER_TYPE type = isBuy ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double lots = 0.0;

   if(RiskPercent > 0.0)
     {
      lots = FloorToStep(RiskLots(type, entry, sl));
      if(vmax > 0.0 && lots > vmax)
         lots = FloorToStep(vmax);
      if(lots < vmin)
        {
         SetStatus(side + ": risk lot is below the broker minimum " + DoubleToString(vmin, 2) +
                   ", trade skipped", true);
         if(isBuy) g_buyNextTry = AddSeconds(now, 300); else g_sellNextTry = AddSeconds(now, 300);
         return false;
        }
     }
   else
      lots = ClampVolume(FixedLotSize);

   lots = ApplyVolumeLimit(lots);
   if(lots <= 0.0)
     {
      SetStatus(side + ": symbol volume limit reached", true);
      if(isBuy) g_buyNextTry = AddSeconds(now, 300); else g_sellNextTry = AddSeconds(now, 300);
      return false;
     }

   lots = FitToMargin(type, lots, entry);
   if(lots <= 0.0)
     {
      SetStatus(side + ": not enough free margin for the minimum lot", true);
      if(isBuy) g_buyNextTry = AddSeconds(now, 300); else g_sellNextTry = AddSeconds(now, 300);
      return false;
     }

   bool sent = isBuy ? g_trade.Buy(lots, _Symbol, entry, sl, tp, TradeComment)
                     : g_trade.Sell(lots, _Symbol, entry, sl, tp, TradeComment);
   uint rc = g_trade.ResultRetcode();

   if(sent && (rc == TRADE_RETCODE_DONE || rc == TRADE_RETCODE_DONE_PARTIAL || rc == TRADE_RETCODE_PLACED))
     {
      if(isBuy) g_buyTaken = true; else g_sellTaken = true;
      SetStatus(StringFormat("%s %s lots at %s, SL %s, TP %s", side, DoubleToString(lots, VolumeDigits(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP))),
                             PriceText(g_trade.ResultPrice() > 0.0 ? g_trade.ResultPrice() : entry),
                             PriceText(sl), tp > 0.0 ? PriceText(tp) : "none"), true);
      return true;
     }

   if(IsSoftRetcode(rc))
     {
      if(isBuy) g_buyNextTry = AddSeconds(now, 10); else g_sellNextTry = AddSeconds(now, 10);
     }
   else
     {
      if(isBuy) { g_buyFailures++;  g_buyNextTry  = AddSeconds(now, 60); }
      else      { g_sellFailures++; g_sellNextTry = AddSeconds(now, 60); }
     }
   SetStatus(StringFormat("%s failed: %u %s", side, rc, g_trade.ResultRetcodeDescription()), true);
   return false;
  }

void CheckEntries(const datetime now)
  {
   if(now < g_rangeEnd || now >= g_tradeEnd)
      return;

   MqlTick tick;
   if(!SymbolInfoTick(_Symbol, tick) || tick.bid <= 0.0)
      return;

   double buffer   = BreakoutBufferPips * g_pip;
   bool buySignal  = !g_buyTaken  && g_buyFailures  < MAX_HARD_FAILURES && tick.bid > g_rangeHigh + buffer;
   bool sellSignal = !g_sellTaken && g_sellFailures < MAX_HARD_FAILURES && tick.bid < g_rangeLow - buffer;

   if(!buySignal && !sellSignal)
     {
      SetStatus("Watching for a breakout", false);
      return;
     }

   string why = "";
   if(!TradingAllowed(why))
     {
      SetStatus(why, true);
      return;
     }
   if(MaxSpreadPips > 0.0 && (tick.ask - tick.bid) > MaxSpreadPips * g_pip)
     {
      SetStatus(StringFormat("Spread %.1f pips is above MaxSpreadPips, waiting", (tick.ask - tick.bid) / g_pip), false);
      return;
     }

   if(buySignal && now >= g_buyNextTry)
      TryOpen(true, now);
   if(sellSignal && now >= g_sellNextTry)
      TryOpen(false, now);
  }

//+------------------------------------------------------------------+
//| Trailing stop: only ever moves the stop in the trade's favour    |
//+------------------------------------------------------------------+
void ManageTrailing(const datetime now)
  {
   if(TrailingStopPips <= 0.0 || now < g_trailNextTry)
      return;

   MqlTick tick;
   if(!SymbolInfoTick(_Symbol, tick) || tick.bid <= 0.0 || tick.ask <= 0.0)
      return;

   double trail   = TrailingStopPips * g_pip;
   double step    = MathMax(TrailingStepPips * g_pip, _Point);
   double minDist = MinStopDistance();
   double freeze  = FreezeDistance();
   double dist    = MathMax(trail, minDist);

   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0 || !IsOurPosition())
         continue;

      long   type = PositionGetInteger(POSITION_TYPE);
      double open = PositionGetDouble(POSITION_PRICE_OPEN);
      double sl   = PositionGetDouble(POSITION_SL);
      double tp   = PositionGetDouble(POSITION_TP);
      double newSL = 0.0;

      if(type == POSITION_TYPE_BUY)
        {
         double price = tick.bid;
         if(price - open < trail)
            continue;                                   // not far enough in profit yet
         newSL = NormalizePrice(price - dist);
         if(price - newSL < minDist)
            continue;
         if(tp > 0.0 && tp - price < minDist)
            continue;                                   // TP already inside the stop level: broker rejects any change
         if(sl > 0.0 && newSL < sl + step - _Point * 0.5)
            continue;                                   // only forward, by at least one step
         if(freeze > 0.0 && ((sl > 0.0 && price - sl <= freeze) || (tp > 0.0 && tp - price <= freeze)))
            continue;                                   // inside freeze level: broker forbids changes
        }
      else
        {
         double price = tick.ask;
         if(open - price < trail)
            continue;
         newSL = NormalizePrice(price + dist);
         if(newSL - price < minDist)
            continue;
         if(tp > 0.0 && price - tp < minDist)
            continue;
         if(sl > 0.0 && newSL > sl - step + _Point * 0.5)
            continue;
         if(freeze > 0.0 && ((sl > 0.0 && sl - price <= freeze) || (tp > 0.0 && price - tp <= freeze)))
            continue;
        }

      if(!g_trade.PositionModify(ticket, newSL, tp))
        {
         PrintFormat("%s: trailing stop update failed on #%I64u: %u %s", EA_NAME, ticket,
                     g_trade.ResultRetcode(), g_trade.ResultRetcodeDescription());
         g_trailNextTry = AddSeconds(now, 10);
         return;
        }
     }
  }

//--- optional daily close of this EA's positions
void CloseAtHourCheck(const datetime now)
  {
   if(CloseAtHour < 0 || now < g_closeNextTry)
      return;
   if(now < AddSeconds(g_day, (long)CloseAtHour * 3600))
      return;

   double freeze = FreezeDistance();
   MqlTick tick;
   bool haveTick = SymbolInfoTick(_Symbol, tick);

   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0 || !IsOurPosition())
         continue;

      if(freeze > 0.0 && haveTick)
        {
         bool   isBuy = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY);
         double price = isBuy ? tick.bid : tick.ask;
         double sl    = PositionGetDouble(POSITION_SL);
         double tp    = PositionGetDouble(POSITION_TP);
         if((sl > 0.0 && MathAbs(price - sl) <= freeze) || (tp > 0.0 && MathAbs(tp - price) <= freeze))
            continue;                                   // broker freeze level: SL/TP is about to trigger
        }

      if(!g_trade.PositionClose(ticket, MaxSlippagePoints))
        {
         PrintFormat("%s: close at %s failed on #%I64u: %u %s", EA_NAME, HourText(CloseAtHour), ticket,
                     g_trade.ResultRetcode(), g_trade.ResultRetcodeDescription());
         g_closeNextTry = AddSeconds(now, 10);
         return;
        }
      Print(EA_NAME, ": closed #", ticket, " at the daily close hour ", HourText(CloseAtHour));
     }
  }

//+------------------------------------------------------------------+
//| On-chart panel and range drawing                                 |
//+------------------------------------------------------------------+
void PanelLine(const int row, const string text, const color clr)
  {
   string name = g_prefix + "Row" + IntegerToString(row);
   if(ObjectFind(0, name) < 0)
     {
      ObjectCreate(0, name, OBJ_LABEL, 0, 0, 0.0);
      ObjectSetInteger(0, name, OBJPROP_CORNER, CORNER_LEFT_UPPER);
      ObjectSetInteger(0, name, OBJPROP_XDISTANCE, 22);
      ObjectSetInteger(0, name, OBJPROP_YDISTANCE, 40 + row * 18);
      ObjectSetString(0, name, OBJPROP_FONT, "Consolas");
      ObjectSetInteger(0, name, OBJPROP_FONTSIZE, 9);
      ObjectSetInteger(0, name, OBJPROP_SELECTABLE, false);
      ObjectSetInteger(0, name, OBJPROP_HIDDEN, true);
     }
   ObjectSetString(0, name, OBJPROP_TEXT, text);
   ObjectSetInteger(0, name, OBJPROP_COLOR, clr);
  }

void UpdatePanel()
  {
   if(!g_graphics || !ShowPanel)
      return;

   string bg = g_prefix + "Panel";
   if(ObjectFind(0, bg) < 0)
     {
      ObjectCreate(0, bg, OBJ_RECTANGLE_LABEL, 0, 0, 0.0);
      ObjectSetInteger(0, bg, OBJPROP_CORNER, CORNER_LEFT_UPPER);
      ObjectSetInteger(0, bg, OBJPROP_XDISTANCE, 10);
      ObjectSetInteger(0, bg, OBJPROP_YDISTANCE, 30);
      ObjectSetInteger(0, bg, OBJPROP_XSIZE, 430);
      ObjectSetInteger(0, bg, OBJPROP_YSIZE, 20 + PANEL_ROWS * 18);
      ObjectSetInteger(0, bg, OBJPROP_BGCOLOR, clrBlack);
      ObjectSetInteger(0, bg, OBJPROP_BORDER_TYPE, BORDER_FLAT);
      ObjectSetInteger(0, bg, OBJPROP_COLOR, clrDimGray);
      ObjectSetInteger(0, bg, OBJPROP_SELECTABLE, false);
      ObjectSetInteger(0, bg, OBJPROP_HIDDEN, true);
     }

   datetime now    = TimeCurrent();
   string   window = HourText(RangeStartHour) + "-" + HourText(RangeEndHour);
   string   rangeText = "";
   if(g_rangeReady)
      rangeText = StringFormat("Range %s  H %s  L %s  (%.1f pips)", window, PriceText(g_rangeHigh),
                               PriceText(g_rangeLow), (g_rangeHigh - g_rangeLow) / g_pip);
   else if(now >= g_rangeStart && now < g_rangeEnd)
      rangeText = "Range " + window + "  building";
   else if(now < g_rangeStart)
      rangeText = "Range " + window + "  starts at " + HourText(RangeStartHour);
   else
      rangeText = "Range " + window + "  waiting for M1 history";

   bool   windowOpen = (now >= g_rangeEnd && now < g_tradeEnd);
   string entryText  = "Entries " + HourText(RangeEndHour) + "-" + HourText(TradeEndHour) +
                       (windowOpen ? "  open" : "  closed");

   string buyText = "", sellText = "";
   if(g_buyTaken)
      buyText = "Buy   taken today";
   else if(g_buyFailures >= MAX_HARD_FAILURES)
      buyText = "Buy   stopped for today after failed orders";
   else if(g_rangeReady)
      buyText = "Buy   waiting for Bid above " + PriceText(g_rangeHigh + BreakoutBufferPips * g_pip);
   else
      buyText = "Buy   waiting for the range";

   if(g_sellTaken)
      sellText = "Sell  taken today";
   else if(g_sellFailures >= MAX_HARD_FAILURES)
      sellText = "Sell  stopped for today after failed orders";
   else if(g_rangeReady)
      sellText = "Sell  waiting for Bid below " + PriceText(g_rangeLow - BreakoutBufferPips * g_pip);
   else
      sellText = "Sell  waiting for the range";

   string lotText = (RiskPercent > 0.0)
                    ? StringFormat("Lot   %.2f%% of balance per trade", RiskPercent)
                    : "Lot   fixed " + DoubleToString(FixedLotSize, 2);

   PanelLine(0, StringFormat("%s  v%s   %s", EA_NAME, EA_VERSION, _Symbol), clrWhite);
   PanelLine(1, rangeText, clrSilver);
   PanelLine(2, entryText, windowOpen ? clrSilver : clrGray);
   PanelLine(3, buyText, g_buyTaken ? clrMediumSeaGreen : clrSilver);
   PanelLine(4, sellText, g_sellTaken ? clrTomato : clrSilver);
   PanelLine(5, lotText, clrSilver);
   PanelLine(6, StringFormat("SL %.1f  TP %.1f  Trail %.1f pips  (pip %s)", StopLossPips, TakeProfitPips,
                             TrailingStopPips, DoubleToString(g_pip, _Digits)), clrSilver);
   PanelLine(7, "Now   " + g_status, clrDeepSkyBlue);
   ChartRedraw(0);
  }

void DrawRangeObjects()
  {
   if(!g_graphics || !DrawRange || !g_rangeReady)
      return;

   string day = TimeToString(g_day, TIME_DATE);
   string box = g_prefix + "Box_" + day;
   if(ObjectFind(0, box) < 0)
     {
      ObjectCreate(0, box, OBJ_RECTANGLE, 0, g_rangeStart, g_rangeHigh, g_rangeEnd, g_rangeLow);
      ObjectSetInteger(0, box, OBJPROP_COLOR, clrSteelBlue);
      ObjectSetInteger(0, box, OBJPROP_FILL, true);
      ObjectSetInteger(0, box, OBJPROP_BACK, true);
      ObjectSetInteger(0, box, OBJPROP_SELECTABLE, false);
      ObjectSetInteger(0, box, OBJPROP_HIDDEN, true);
     }

   string hiName = g_prefix + "High_" + day;
   string loName = g_prefix + "Low_" + day;
   if(ObjectFind(0, hiName) < 0)
     {
      ObjectCreate(0, hiName, OBJ_TREND, 0, g_rangeEnd, g_rangeHigh, g_tradeEnd, g_rangeHigh);
      ObjectSetInteger(0, hiName, OBJPROP_COLOR, clrMediumSeaGreen);
      ObjectSetInteger(0, hiName, OBJPROP_STYLE, STYLE_DOT);
      ObjectSetInteger(0, hiName, OBJPROP_RAY_RIGHT, false);
      ObjectSetInteger(0, hiName, OBJPROP_SELECTABLE, false);
      ObjectSetInteger(0, hiName, OBJPROP_HIDDEN, true);
     }
   if(ObjectFind(0, loName) < 0)
     {
      ObjectCreate(0, loName, OBJ_TREND, 0, g_rangeEnd, g_rangeLow, g_tradeEnd, g_rangeLow);
      ObjectSetInteger(0, loName, OBJPROP_COLOR, clrTomato);
      ObjectSetInteger(0, loName, OBJPROP_STYLE, STYLE_DOT);
      ObjectSetInteger(0, loName, OBJPROP_RAY_RIGHT, false);
      ObjectSetInteger(0, loName, OBJPROP_SELECTABLE, false);
      ObjectSetInteger(0, loName, OBJPROP_HIDDEN, true);
     }
   ChartRedraw(0);
  }

//+------------------------------------------------------------------+
//| Expert initialization                                            |
//+------------------------------------------------------------------+
int OnInit()
  {
   //--- reset everything: globals survive a timeframe change in MT5
   g_day          = 0;
   g_status       = "";
   g_closeNextTry = 0;
   g_trailNextTry = 0;

   string why = "";
   if(!ValidateInputs(why))
     {
      Alert(EA_NAME, ": ", why);
      return INIT_PARAMETERS_INCORRECT;
     }

   g_lockState = CheckAccountLock();
   if(g_lockState < 0)
     {
      Alert(EA_NAME, ": this copy is licensed to a different MT5 account. The EA will not run on account ",
            AccountInfoInteger(ACCOUNT_LOGIN), ".");
      return INIT_FAILED;
     }

   g_pip = PipSizeForSymbol();
   if(g_pip <= 0.0)
     {
      Alert(EA_NAME, ": could not work out the pip size for ", _Symbol);
      return INIT_FAILED;
     }

   g_hedging  = ((ENUM_ACCOUNT_MARGIN_MODE)AccountInfoInteger(ACCOUNT_MARGIN_MODE) == ACCOUNT_MARGIN_MODE_RETAIL_HEDGING);
   g_graphics = !(MQLInfoInteger(MQL_TESTER) && !MQLInfoInteger(MQL_VISUAL_MODE)) && !MQLInfoInteger(MQL_OPTIMIZATION);

   g_trade.SetExpertMagicNumber(MagicNumber);
   g_trade.SetDeviationInPoints(MaxSlippagePoints);
   g_trade.SetTypeFillingBySymbol(_Symbol);
   g_trade.SetMarginMode();
   g_trade.LogLevel(LOG_LEVEL_ERRORS);

   SetupDay(TimeCurrent());
   if(g_lockState == 0)
      SetStatus("Waiting for the account login to check the licence", false);
   else
      SetStatus("Started", false);

   if(g_graphics)
     {
      EventSetTimer(1);
      UpdatePanel();
     }
   PrintFormat("%s %s started on %s, pip size %s, %s account", EA_NAME, EA_VERSION, _Symbol,
               DoubleToString(g_pip, _Digits), g_hedging ? "hedging" : "netting");
   return INIT_SUCCEEDED;
  }

//+------------------------------------------------------------------+
//| Expert deinitialization                                          |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
  {
   EventKillTimer();
   ObjectsDeleteAll(0, g_prefix);
   ChartRedraw(0);
  }

//+------------------------------------------------------------------+
//| Expert tick                                                      |
//+------------------------------------------------------------------+
void OnTick()
  {
   if(g_lockState == 0)
     {
      g_lockState = CheckAccountLock();
      if(g_lockState < 0)
        {
         Alert(EA_NAME, ": this copy is licensed to a different MT5 account. The EA has been removed.");
         ExpertRemove();
         return;
        }
      if(g_lockState == 0)
         return;
      SetStatus("Licence checked", false);
     }

   datetime now = TimeCurrent();
   SetupDay(now);

   ManageTrailing(now);
   CloseAtHourCheck(now);

   if(!g_rangeReady)
     {
      if(now >= g_rangeEnd)
        {
         if(CalcRange())
           {
            g_rangeReady = true;
            DrawRangeObjects();
            SetStatus(StringFormat("Range ready: high %s, low %s", PriceText(g_rangeHigh), PriceText(g_rangeLow)), true);
           }
         else
            SetStatus("Waiting for M1 history of the range window", false);
        }
      else if(now >= g_rangeStart)
         SetStatus("Building the range until " + HourText(RangeEndHour), false);
      else
         SetStatus("Waiting for the range to start at " + HourText(RangeStartHour), false);
     }

   if(g_rangeReady)
     {
      if(now < g_tradeEnd)
         CheckEntries(now);
      else
         SetStatus("Entry window closed for today", false);
     }

   if(!g_graphics)
      return;
   UpdatePanel();
  }

//+------------------------------------------------------------------+
//| Timer keeps the panel fresh when no ticks arrive                 |
//+------------------------------------------------------------------+
void OnTimer()
  {
   UpdatePanel();
  }
//+------------------------------------------------------------------+
