// mql5_shim.h - minimal MQL5 runtime emulation for compile-checking and
// simulating SessionBreakoutEA.mq5 with g++. Development tool only: this is
// NOT MetaTrader. The broker side is deliberately strict so EA mistakes
// (bad volume, stops too close, freeze level, unchanged modify, no margin)
// show up as rejections.
#pragma once
#include <string>
#include <vector>
#include <map>
#include <set>
#include <cmath>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <climits>
#include <iostream>
#include <sstream>
#include <algorithm>

typedef std::string        string;
typedef long long          datetime;
typedef unsigned long      ulong;   // 64-bit on Linux, same as MQL5 ulong
typedef unsigned int       uint;
typedef unsigned int       color;
typedef unsigned short     ushort;

// ---------------------------------------------------------------- enums
enum ENUM_TIMEFRAMES { PERIOD_CURRENT = 0, PERIOD_M1 = 1 };
enum ENUM_SERIESMODE { MODE_OPEN = 0, MODE_LOW = 1, MODE_HIGH = 2, MODE_CLOSE = 3 };
enum ENUM_ORDER_TYPE { ORDER_TYPE_BUY = 0, ORDER_TYPE_SELL = 1 };
enum ENUM_POSITION_TYPE { POSITION_TYPE_BUY = 0, POSITION_TYPE_SELL = 1 };
enum ENUM_DEAL_TYPE { DEAL_TYPE_BUY = 0, DEAL_TYPE_SELL = 1 };
enum ENUM_DEAL_ENTRY { DEAL_ENTRY_IN = 0, DEAL_ENTRY_OUT = 1, DEAL_ENTRY_INOUT = 2 };
enum ENUM_SYMBOL_TRADE_MODE { SYMBOL_TRADE_MODE_DISABLED = 0, SYMBOL_TRADE_MODE_LONGONLY = 1,
                              SYMBOL_TRADE_MODE_SHORTONLY = 2, SYMBOL_TRADE_MODE_CLOSEONLY = 3,
                              SYMBOL_TRADE_MODE_FULL = 4 };
enum ENUM_ACCOUNT_MARGIN_MODE { ACCOUNT_MARGIN_MODE_RETAIL_NETTING = 0, ACCOUNT_MARGIN_MODE_EXCHANGE = 1,
                                ACCOUNT_MARGIN_MODE_RETAIL_HEDGING = 2 };
enum ENUM_SYMBOL_INFO_INTEGER { SYMBOL_DIGITS, SYMBOL_TRADE_STOPS_LEVEL, SYMBOL_TRADE_FREEZE_LEVEL, SYMBOL_TRADE_MODE };
enum ENUM_SYMBOL_INFO_DOUBLE { SYMBOL_POINT, SYMBOL_TRADE_TICK_SIZE, SYMBOL_TRADE_TICK_VALUE,
                               SYMBOL_TRADE_TICK_VALUE_LOSS, SYMBOL_VOLUME_MIN, SYMBOL_VOLUME_MAX,
                               SYMBOL_VOLUME_STEP, SYMBOL_VOLUME_LIMIT, SYMBOL_BID, SYMBOL_ASK };
enum ENUM_ACCOUNT_INFO_INTEGER { ACCOUNT_LOGIN, ACCOUNT_TRADE_ALLOWED, ACCOUNT_TRADE_EXPERT,
                                 ACCOUNT_LIMIT_ORDERS, ACCOUNT_MARGIN_MODE };
enum ENUM_ACCOUNT_INFO_DOUBLE { ACCOUNT_BALANCE, ACCOUNT_EQUITY, ACCOUNT_MARGIN_FREE };
enum ENUM_MQL_INFO_INTEGER { MQL_TESTER, MQL_VISUAL_MODE, MQL_OPTIMIZATION, MQL_TRADE_ALLOWED };
enum ENUM_TERMINAL_INFO_INTEGER { TERMINAL_TRADE_ALLOWED };
enum ENUM_POSITION_PROPERTY_INTEGER { POSITION_TICKET, POSITION_TIME, POSITION_TYPE, POSITION_MAGIC };
enum ENUM_POSITION_PROPERTY_DOUBLE { POSITION_VOLUME, POSITION_PRICE_OPEN, POSITION_SL, POSITION_TP };
enum ENUM_POSITION_PROPERTY_STRING { POSITION_SYMBOL, POSITION_COMMENT };
enum ENUM_DEAL_PROPERTY_INTEGER { DEAL_TIME, DEAL_TYPE, DEAL_ENTRY, DEAL_MAGIC };
enum ENUM_DEAL_PROPERTY_STRING { DEAL_SYMBOL };
enum ENUM_OBJECT { OBJ_TREND, OBJ_RECTANGLE, OBJ_LABEL, OBJ_RECTANGLE_LABEL };
enum ENUM_OBJECT_PROPERTY_INTEGER { OBJPROP_COLOR, OBJPROP_STYLE, OBJPROP_BACK, OBJPROP_SELECTABLE,
                                    OBJPROP_HIDDEN, OBJPROP_RAY_RIGHT, OBJPROP_FILL, OBJPROP_CORNER,
                                    OBJPROP_XDISTANCE, OBJPROP_YDISTANCE, OBJPROP_XSIZE, OBJPROP_YSIZE,
                                    OBJPROP_FONTSIZE, OBJPROP_BGCOLOR, OBJPROP_BORDER_TYPE };
enum ENUM_OBJECT_PROPERTY_STRING { OBJPROP_TEXT, OBJPROP_FONT };
enum ENUM_BASE_CORNER { CORNER_LEFT_UPPER = 0 };
enum ENUM_BORDER_TYPE { BORDER_FLAT = 0 };
enum ENUM_LINE_STYLE { STYLE_SOLID = 0, STYLE_DOT = 2 };
enum ENUM_LOG_LEVELS { LOG_LEVEL_NO = 0, LOG_LEVEL_ERRORS = 1, LOG_LEVEL_ALL = 2 };
enum ENUM_INIT_RETCODE { INIT_SUCCEEDED = 0, INIT_FAILED = 1, INIT_PARAMETERS_INCORRECT = 2 };

#define TIME_DATE    1
#define TIME_MINUTES 2

#define TRADE_RETCODE_REQUOTE              10004
#define TRADE_RETCODE_PLACED               10008
#define TRADE_RETCODE_DONE                 10009
#define TRADE_RETCODE_DONE_PARTIAL         10010
#define TRADE_RETCODE_ERROR                10011
#define TRADE_RETCODE_TIMEOUT              10012
#define TRADE_RETCODE_INVALID_VOLUME       10014
#define TRADE_RETCODE_INVALID_PRICE        10015
#define TRADE_RETCODE_INVALID_STOPS        10016
#define TRADE_RETCODE_TRADE_DISABLED       10017
#define TRADE_RETCODE_MARKET_CLOSED        10018
#define TRADE_RETCODE_NO_MONEY             10019
#define TRADE_RETCODE_PRICE_CHANGED        10020
#define TRADE_RETCODE_PRICE_OFF            10021
#define TRADE_RETCODE_TOO_MANY_REQUESTS    10024
#define TRADE_RETCODE_NO_CHANGES           10025
#define TRADE_RETCODE_SERVER_DISABLES_AT   10026
#define TRADE_RETCODE_CLIENT_DISABLES_AT   10027
#define TRADE_RETCODE_FROZEN               10029
#define TRADE_RETCODE_CONNECTION           10031
#define TRADE_RETCODE_POSITION_CLOSED      10036

const color clrWhite = 0xFFFFFF, clrSilver = 0xC0C0C0, clrGray = 0x808080, clrDimGray = 0x696969,
            clrBlack = 0, clrMediumSeaGreen = 0x71B33C, clrTomato = 0x4763FF, clrDeepSkyBlue = 0xFFBF00,
            clrSteelBlue = 0xB48246;

struct MqlTick { datetime time; double bid; double ask; double last; ulong volume; };

// ---------------------------------------------------------------- sim state
struct SimBar { datetime time; double o, h, l, c; };
struct SimPos { ulong ticket; int type; double volume, open, sl, tp; datetime time; ulong magic; string symbol; };
struct SimDeal { ulong ticket; datetime time; int type; int entry; ulong magic; string symbol;
                 double price, volume, bid, ask, sl, tp, profit; ulong position; };
struct SimMod { ulong ticket; datetime time; double oldSL, newSL; int type; };

struct Sim {
   // symbol
   string symbol = "EURUSD";
   int    digits = 5;
   double point = 0.00001, tickSize = 0.00001, contract = 100000.0;
   double volMin = 0.01, volMax = 100.0, volStep = 0.01, volLimit = 0.0;
   long   stopsLevel = 0, freezeLevel = 0;
   int    tradeMode = SYMBOL_TRADE_MODE_FULL;
   // account
   long   login = 12345678;
   int    marginMode = ACCOUNT_MARGIN_MODE_RETAIL_HEDGING;
   double balance = 10000.0, leverage = 100.0;
   bool   tester = true;
   // market
   std::vector<SimBar> bars;     // all bars, ascending
   int    cur = -1;              // index of forming bar
   SimBar forming{};             // forming bar revealed so far
   MqlTick tick{};
   // trading
   std::vector<SimPos>  positions;
   std::vector<SimDeal> deals;
   std::vector<SimMod>  mods;
   std::vector<string>  rejections;
   ulong  nextTicket = 1000;
   int    selPos = -1;
   std::vector<int> histSel;     // indices into deals
   // misc
   std::map<string,int> objects;
   bool   removed = false;
   int    alerts = 0;
   bool   quiet = true;
   std::vector<string> log;
};
inline Sim g_sim;

#define _Symbol (g_sim.symbol)
#define _Point  (g_sim.point)
#define _Digits (g_sim.digits)
#define NULL_STR ""

// ---------------------------------------------------------------- formatting
inline string fmt_arg_s(const string &s) { return s; }
template <typename T> inline T fmt_conv(T v) { return v; }
inline const char *fmt_conv(const string &s) { return s.c_str(); }

template <typename... Args>
inline string StringFormat(const string &f, Args... args)
  {
   string fm = f;
   size_t p;
   while((p = fm.find("I64")) != string::npos) fm.replace(p, 3, "ll");
   char buf[2048];
   snprintf(buf, sizeof(buf), fm.c_str(), fmt_conv(args)...);
   return string(buf);
  }
template <typename... Args>
inline void PrintFormat(const string &f, Args... args)
  {
   string s = StringFormat(f, args...);
   g_sim.log.push_back(s);
   if(!g_sim.quiet) std::cout << "  [EA] " << s << "\n";
  }
inline void print_one(std::ostringstream &) {}
template <typename T, typename... R>
inline void print_one(std::ostringstream &os, const T &v, const R &...rest) { os << v; print_one(os, rest...); }
template <typename... Args>
inline void Print(const Args &...args)
  {
   std::ostringstream os; print_one(os, args...);
   g_sim.log.push_back(os.str());
   if(!g_sim.quiet) std::cout << "  [EA] " << os.str() << "\n";
  }
template <typename... Args>
inline void Alert(const Args &...args)
  {
   std::ostringstream os; print_one(os, args...);
   g_sim.alerts++;
   g_sim.log.push_back("ALERT " + os.str());
   if(!g_sim.quiet) std::cout << "  [ALERT] " << os.str() << "\n";
  }

inline string DoubleToString(double v, int digits = 8)
  { char b[64]; snprintf(b, sizeof(b), "%.*f", digits, v); return b; }
inline string IntegerToString(long v, int = 0, ushort = ' ') { return std::to_string(v); }
inline int    StringLen(const string &s) { return (int)s.size(); }
inline int    StringFind(const string &s, const string &m, int start = 0)
  { size_t p = s.find(m, (size_t)start); return p == string::npos ? -1 : (int)p; }
inline bool   StringToUpper(string &s) { for(auto &c : s) c = (char)toupper(c); return true; }

// civil date helpers
inline long days_from_civil(long y, unsigned m, unsigned d)
  {
   y -= m <= 2; const long era = (y >= 0 ? y : y - 399) / 400; const unsigned yoe = (unsigned)(y - era * 400);
   const unsigned doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1; const unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
   return era * 146097 + (long)doe - 719468;
  }
inline void civil_from_days(long z, int &y, int &m, int &d)
  {
   z += 719468; const long era = (z >= 0 ? z : z - 146096) / 146097; const unsigned doe = (unsigned)(z - era * 146097);
   const unsigned yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365; const long yy = (long)yoe + era * 400;
   const unsigned doy = doe - (365 * yoe + yoe / 4 - yoe / 100); const unsigned mp = (5 * doy + 2) / 153;
   d = (int)(doy - (153 * mp + 2) / 5 + 1); m = (int)(mp < 10 ? mp + 3 : mp - 9); y = (int)(yy + (m <= 2));
  }
inline string TimeToString(datetime t, int mode = TIME_DATE | TIME_MINUTES)
  {
   int y, m, d; civil_from_days((long)(t / 86400), y, m, d);
   char b[64];
   if(mode == TIME_DATE) snprintf(b, sizeof(b), "%04d.%02d.%02d", y, m, d);
   else snprintf(b, sizeof(b), "%04d.%02d.%02d %02lld:%02lld", y, m, d, (t % 86400) / 3600, (t % 3600) / 60);
   return b;
  }

// ---------------------------------------------------------------- math
inline double MathAbs(double v) { return std::fabs(v); }
inline double MathMax(double a, double b) { return a > b ? a : b; }
inline double MathMin(double a, double b) { return a < b ? a : b; }
inline double MathRound(double v) { return std::round(v); }
inline double MathFloor(double v) { return std::floor(v); }
inline double MathPow(double b, double e) { return std::pow(b, e); }
inline double NormalizeDouble(double v, int digits) { double f = std::pow(10.0, digits); return std::round(v * f) / f; }
inline int    GetLastError() { return 0; }

// ---------------------------------------------------------------- terminal/account/symbol
inline int  MQLInfoInteger(ENUM_MQL_INFO_INTEGER p)
  { switch(p) { case MQL_TESTER: return g_sim.tester ? 1 : 0; case MQL_TRADE_ALLOWED: return 1; default: return 0; } }
inline int  TerminalInfoInteger(ENUM_TERMINAL_INFO_INTEGER) { return 1; }
inline datetime TimeCurrent() { return g_sim.tick.time; }

inline double sim_floating()
  {
   double f = 0;
   for(auto &p : g_sim.positions)
      f += (p.type == 0 ? (g_sim.tick.bid - p.open) : (p.open - g_sim.tick.ask)) * g_sim.contract * p.volume;
   return f;
  }
inline double sim_margin_for(double lots, double price) { return lots * g_sim.contract * price / g_sim.leverage; }
inline double sim_used_margin()
  { double m = 0; for(auto &p : g_sim.positions) m += sim_margin_for(p.volume, p.open); return m; }

inline long AccountInfoInteger(ENUM_ACCOUNT_INFO_INTEGER p)
  {
   switch(p)
     {
      case ACCOUNT_LOGIN: return g_sim.login;
      case ACCOUNT_TRADE_ALLOWED: case ACCOUNT_TRADE_EXPERT: return 1;
      case ACCOUNT_LIMIT_ORDERS: return 200;
      case ACCOUNT_MARGIN_MODE: return g_sim.marginMode;
     }
   return 0;
  }
inline double AccountInfoDouble(ENUM_ACCOUNT_INFO_DOUBLE p)
  {
   double eq = g_sim.balance + sim_floating();
   switch(p)
     {
      case ACCOUNT_BALANCE: return g_sim.balance;
      case ACCOUNT_EQUITY: return eq;
      case ACCOUNT_MARGIN_FREE: return eq - sim_used_margin();
     }
   return 0;
  }
inline long SymbolInfoInteger(const string &, ENUM_SYMBOL_INFO_INTEGER p)
  {
   switch(p)
     {
      case SYMBOL_DIGITS: return g_sim.digits;
      case SYMBOL_TRADE_STOPS_LEVEL: return g_sim.stopsLevel;
      case SYMBOL_TRADE_FREEZE_LEVEL: return g_sim.freezeLevel;
      case SYMBOL_TRADE_MODE: return g_sim.tradeMode;
     }
   return 0;
  }
inline double SymbolInfoDouble(const string &, ENUM_SYMBOL_INFO_DOUBLE p)
  {
   switch(p)
     {
      case SYMBOL_POINT: return g_sim.point;
      case SYMBOL_TRADE_TICK_SIZE: return g_sim.tickSize;
      case SYMBOL_TRADE_TICK_VALUE: case SYMBOL_TRADE_TICK_VALUE_LOSS: return g_sim.tickSize * g_sim.contract;
      case SYMBOL_VOLUME_MIN: return g_sim.volMin;
      case SYMBOL_VOLUME_MAX: return g_sim.volMax;
      case SYMBOL_VOLUME_STEP: return g_sim.volStep;
      case SYMBOL_VOLUME_LIMIT: return g_sim.volLimit;
      case SYMBOL_BID: return g_sim.tick.bid;
      case SYMBOL_ASK: return g_sim.tick.ask;
     }
   return 0;
  }
inline bool SymbolInfoTick(const string &, MqlTick &t) { t = g_sim.tick; return g_sim.tick.time > 0; }
inline bool OrderCalcMargin(ENUM_ORDER_TYPE, const string &, double volume, double price, double &margin)
  { margin = sim_margin_for(volume, price); return true; }
inline bool OrderCalcProfit(ENUM_ORDER_TYPE type, const string &, double volume, double open, double close, double &profit)
  { profit = (type == ORDER_TYPE_BUY ? close - open : open - close) * g_sim.contract * volume; return true; }

// ---------------------------------------------------------------- series (M1 only)
inline const SimBar &sim_bar_at_shift(int shift) { return shift == 0 ? g_sim.forming : g_sim.bars[(size_t)(g_sim.cur - shift)]; }
inline int iBarShift(const string &, ENUM_TIMEFRAMES, datetime time, bool exact = false)
  {
   if(g_sim.cur < 0) return -1;
   if(time < g_sim.bars[0].time) return -1;
   int lo = 0, hi = g_sim.cur, idx = -1;           // last bar with open time <= time
   while(lo <= hi) { int mid = (lo + hi) / 2; if(g_sim.bars[(size_t)mid].time <= time) { idx = mid; lo = mid + 1; } else hi = mid - 1; }
   if(idx < 0) return -1;
   if(exact && g_sim.bars[(size_t)idx].time + 60 <= time) return -1;
   return g_sim.cur - idx;
  }
inline datetime iTime(const string &, ENUM_TIMEFRAMES, int shift)
  { if(shift < 0 || shift > g_sim.cur) return 0; return sim_bar_at_shift(shift).time; }
inline double iHigh(const string &, ENUM_TIMEFRAMES, int shift)
  { if(shift < 0 || shift > g_sim.cur) return 0; return sim_bar_at_shift(shift).h; }
inline double iLow(const string &, ENUM_TIMEFRAMES, int shift)
  { if(shift < 0 || shift > g_sim.cur) return 0; return sim_bar_at_shift(shift).l; }
inline int iHighest(const string &, ENUM_TIMEFRAMES, ENUM_SERIESMODE mode, int count, int start)
  {
   if(start < 0 || count <= 0 || start + count - 1 > g_sim.cur) return -1;
   int best = start;
   for(int s = start; s < start + count; s++)
     {
      double v = mode == MODE_HIGH ? sim_bar_at_shift(s).h : sim_bar_at_shift(s).l;
      double b = mode == MODE_HIGH ? sim_bar_at_shift(best).h : sim_bar_at_shift(best).l;
      if(v > b) best = s;
     }
   return best;
  }
inline int iLowest(const string &, ENUM_TIMEFRAMES, ENUM_SERIESMODE mode, int count, int start)
  {
   if(start < 0 || count <= 0 || start + count - 1 > g_sim.cur) return -1;
   int best = start;
   for(int s = start; s < start + count; s++)
     {
      double v = mode == MODE_LOW ? sim_bar_at_shift(s).l : sim_bar_at_shift(s).h;
      double b = mode == MODE_LOW ? sim_bar_at_shift(best).l : sim_bar_at_shift(best).h;
      if(v < b) best = s;
     }
   return best;
  }

// ---------------------------------------------------------------- positions & history
inline int PositionsTotal() { return (int)g_sim.positions.size(); }
inline int OrdersTotal() { return 0; }
inline ulong PositionGetTicket(int i)
  {
   if(i < 0 || i >= (int)g_sim.positions.size()) { g_sim.selPos = -1; return 0; }
   g_sim.selPos = i; return g_sim.positions[(size_t)i].ticket;
  }
inline bool PositionSelect(const string &sym)
  {
   for(size_t i = 0; i < g_sim.positions.size(); i++)
      if(g_sim.positions[i].symbol == sym) { g_sim.selPos = (int)i; return true; }
   return false;
  }
inline const SimPos &sim_sel() { return g_sim.positions[(size_t)g_sim.selPos]; }
inline long PositionGetInteger(ENUM_POSITION_PROPERTY_INTEGER p)
  {
   const SimPos &s = sim_sel();
   switch(p) { case POSITION_TICKET: return (long)s.ticket; case POSITION_TIME: return s.time;
               case POSITION_TYPE: return s.type; case POSITION_MAGIC: return (long)s.magic; }
   return 0;
  }
inline double PositionGetDouble(ENUM_POSITION_PROPERTY_DOUBLE p)
  {
   const SimPos &s = sim_sel();
   switch(p) { case POSITION_VOLUME: return s.volume; case POSITION_PRICE_OPEN: return s.open;
               case POSITION_SL: return s.sl; case POSITION_TP: return s.tp; }
   return 0;
  }
inline string PositionGetString(ENUM_POSITION_PROPERTY_STRING p)
  { return p == POSITION_SYMBOL ? sim_sel().symbol : string(""); }

inline bool HistorySelect(datetime from, datetime to)
  {
   g_sim.histSel.clear();
   for(size_t i = 0; i < g_sim.deals.size(); i++)
      if(g_sim.deals[i].time >= from && g_sim.deals[i].time <= to) g_sim.histSel.push_back((int)i);
   return true;
  }
inline int HistoryDealsTotal() { return (int)g_sim.histSel.size(); }
inline ulong HistoryDealGetTicket(int i)
  { if(i < 0 || i >= (int)g_sim.histSel.size()) return 0; return g_sim.deals[(size_t)g_sim.histSel[(size_t)i]].ticket; }
inline const SimDeal *sim_deal(ulong t)
  { for(auto &d : g_sim.deals) if(d.ticket == t) return &d; return nullptr; }
inline long HistoryDealGetInteger(ulong t, ENUM_DEAL_PROPERTY_INTEGER p)
  {
   const SimDeal *d = sim_deal(t); if(!d) return 0;
   switch(p) { case DEAL_TIME: return d->time; case DEAL_TYPE: return d->type;
               case DEAL_ENTRY: return d->entry; case DEAL_MAGIC: return (long)d->magic; }
   return 0;
  }
inline string HistoryDealGetString(ulong t, ENUM_DEAL_PROPERTY_STRING)
  { const SimDeal *d = sim_deal(t); return d ? d->symbol : string(""); }

// ---------------------------------------------------------------- chart objects & events
inline int  ObjectFind(long, const string &n) { return g_sim.objects.count(n) ? 0 : -1; }
inline bool ObjectCreate(long, const string &n, ENUM_OBJECT t, int, datetime, double, datetime = 0, double = 0)
  { if(g_sim.objects.count(n)) return false; g_sim.objects[n] = (int)t; return true; }
inline bool ObjectSetInteger(long, const string &n, ENUM_OBJECT_PROPERTY_INTEGER, long) { return g_sim.objects.count(n) > 0; }
inline bool ObjectSetString(long, const string &n, ENUM_OBJECT_PROPERTY_STRING, const string &) { return g_sim.objects.count(n) > 0; }
inline int  ObjectsDeleteAll(long, const string &prefix, int = -1, int = -1)
  {
   int n = 0;
   for(auto it = g_sim.objects.begin(); it != g_sim.objects.end();)
      if(it->first.rfind(prefix, 0) == 0) { it = g_sim.objects.erase(it); n++; } else ++it;
   return n;
  }
inline void ChartRedraw(long = 0) {}
inline bool EventSetTimer(int) { return true; }
inline void EventKillTimer() {}
inline void ExpertRemove() { g_sim.removed = true; }

// ---------------------------------------------------------------- strict broker
inline bool sim_on_tick_size(double p)
  { double r = p / g_sim.tickSize; return std::fabs(r - std::round(r)) < 1e-6; }
inline bool sim_volume_ok(double v)
  {
   if(v < g_sim.volMin - 1e-12 || v > g_sim.volMax + 1e-12) return false;
   double r = v / g_sim.volStep; return std::fabs(r - std::round(r)) < 1e-7;
  }
inline bool sim_stops_ok(int type, double sl, double tp)
  {
   double minD = (double)g_sim.stopsLevel * g_sim.point - 1e-9;
   if(sl > 0 && !sim_on_tick_size(sl)) return false;
   if(tp > 0 && !sim_on_tick_size(tp)) return false;
   if(type == 0)
     {
      if(sl > 0 && !(g_sim.tick.bid - sl >= minD && sl < g_sim.tick.bid)) return false;
      if(tp > 0 && !(tp - g_sim.tick.bid >= minD && tp > g_sim.tick.bid)) return false;
     }
   else
     {
      if(sl > 0 && !(sl - g_sim.tick.ask >= minD && sl > g_sim.tick.ask)) return false;
      if(tp > 0 && !(g_sim.tick.ask - tp >= minD && tp < g_sim.tick.ask)) return false;
     }
   return true;
  }
inline void sim_close_position(size_t idx, double price)
  {
   SimPos p = g_sim.positions[idx];
   double profit = (p.type == 0 ? price - p.open : p.open - price) * g_sim.contract * p.volume;
   g_sim.balance += profit;
   SimDeal d{ g_sim.nextTicket++, g_sim.tick.time, p.type == 0 ? 1 : 0, DEAL_ENTRY_OUT, p.magic, p.symbol,
              price, p.volume, g_sim.tick.bid, g_sim.tick.ask, p.sl, p.tp, profit, p.ticket };
   g_sim.deals.push_back(d);
   g_sim.positions.erase(g_sim.positions.begin() + (long)idx);
  }

class CTrade
  {
   ulong  m_magic = 0;
   uint   m_retcode = 0;
   double m_price = 0;
   bool reject(uint rc, const string &why)
     {
      m_retcode = rc;
      g_sim.rejections.push_back(TimeToString(g_sim.tick.time) + " " + why);
      return false;
     }
   bool open(int type, double volume, const string &symbol, double sl, double tp)
     {
      if(symbol != g_sim.symbol) return reject(TRADE_RETCODE_ERROR, "wrong symbol");
      if(g_sim.tradeMode == SYMBOL_TRADE_MODE_DISABLED || g_sim.tradeMode == SYMBOL_TRADE_MODE_CLOSEONLY ||
         (type == 0 && g_sim.tradeMode == SYMBOL_TRADE_MODE_SHORTONLY) ||
         (type == 1 && g_sim.tradeMode == SYMBOL_TRADE_MODE_LONGONLY))
         return reject(TRADE_RETCODE_TRADE_DISABLED, "trade disabled");
      if(!sim_volume_ok(volume)) return reject(TRADE_RETCODE_INVALID_VOLUME, "invalid volume " + DoubleToString(volume, 8));
      if(!sim_stops_ok(type, sl, tp)) return reject(TRADE_RETCODE_INVALID_STOPS, "invalid stops sl=" + DoubleToString(sl, 6) + " tp=" + DoubleToString(tp, 6));
      double price = type == 0 ? g_sim.tick.ask : g_sim.tick.bid;
      if(sim_margin_for(volume, price) > AccountInfoDouble(ACCOUNT_MARGIN_FREE)) return reject(TRADE_RETCODE_NO_MONEY, "no money");
      if(g_sim.marginMode != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
         for(auto &p : g_sim.positions) if(p.symbol == symbol) return reject(TRADE_RETCODE_ERROR, "netting reversal not modelled");
      SimPos p{ g_sim.nextTicket++, type, volume, price, sl, tp, g_sim.tick.time, m_magic, symbol };
      g_sim.positions.push_back(p);
      SimDeal d{ g_sim.nextTicket++, g_sim.tick.time, type, DEAL_ENTRY_IN, m_magic, symbol, price, volume,
                 g_sim.tick.bid, g_sim.tick.ask, sl, tp, 0.0, p.ticket };
      g_sim.deals.push_back(d);
      m_retcode = TRADE_RETCODE_DONE; m_price = price;
      return true;
     }
public:
   void SetExpertMagicNumber(ulong m) { m_magic = m; }
   void SetDeviationInPoints(ulong) {}
   bool SetTypeFillingBySymbol(const string &) { return true; }
   void SetMarginMode() {}
   void LogLevel(ENUM_LOG_LEVELS) {}
   bool Buy(double volume, const string &symbol = "", double = 0.0, double sl = 0.0, double tp = 0.0, const string & = "")
     { return open(0, volume, symbol, sl, tp); }
   bool Sell(double volume, const string &symbol = "", double = 0.0, double sl = 0.0, double tp = 0.0, const string & = "")
     { return open(1, volume, symbol, sl, tp); }
   bool PositionModify(ulong ticket, double sl, double tp)
     {
      for(auto &p : g_sim.positions)
         if(p.ticket == ticket)
           {
            if(std::fabs(p.sl - sl) < 1e-12 && std::fabs(p.tp - tp) < 1e-12) return reject(TRADE_RETCODE_NO_CHANGES, "modify with no changes");
            double fr = (double)g_sim.freezeLevel * g_sim.point;
            double price = p.type == 0 ? g_sim.tick.bid : g_sim.tick.ask;
            if(fr > 0 && ((p.sl > 0 && std::fabs(price - p.sl) <= fr) || (p.tp > 0 && std::fabs(p.tp - price) <= fr)))
               return reject(TRADE_RETCODE_FROZEN, "frozen");
            if(!sim_stops_ok(p.type, sl, tp)) return reject(TRADE_RETCODE_INVALID_STOPS, "modify invalid stops");
            g_sim.mods.push_back({ ticket, g_sim.tick.time, p.sl, sl, p.type });
            p.sl = sl; p.tp = tp; m_retcode = TRADE_RETCODE_DONE;
            return true;
           }
      return reject(TRADE_RETCODE_POSITION_CLOSED, "modify unknown position");
     }
   bool PositionClose(ulong ticket, ulong = ULONG_MAX)
     {
      for(size_t i = 0; i < g_sim.positions.size(); i++)
         if(g_sim.positions[i].ticket == ticket)
           {
            SimPos &p = g_sim.positions[i];
            double fr = (double)g_sim.freezeLevel * g_sim.point;
            double price = p.type == 0 ? g_sim.tick.bid : g_sim.tick.ask;
            if(fr > 0 && ((p.sl > 0 && std::fabs(price - p.sl) <= fr) || (p.tp > 0 && std::fabs(p.tp - price) <= fr)))
               return reject(TRADE_RETCODE_FROZEN, "close frozen");
            sim_close_position(i, price);
            m_retcode = TRADE_RETCODE_DONE;
            return true;
           }
      return reject(TRADE_RETCODE_POSITION_CLOSED, "close unknown position");
     }
   uint   ResultRetcode() const { return m_retcode; }
   string ResultRetcodeDescription() const { return "retcode " + std::to_string(m_retcode); }
   double ResultPrice() const { return m_price; }
  };
