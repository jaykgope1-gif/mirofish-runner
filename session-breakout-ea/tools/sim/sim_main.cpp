// sim_main.cpp - runs SessionBreakoutEA (translated by prep.py) on synthetic
// M1 data and checks its rules. Build: see run_tests.sh
#include "ea_sim.cpp"
#include <random>
#include <functional>

static int g_fail = 0;
#define CHECK(cond, msg) do { if(!(cond)) { g_fail++; std::cout << "    FAIL: " << msg << "\n"; } } while(0)

struct Cfg {
   string name;
   string symbol = "EURUSD"; int digits = 5; double point = 0.00001, contract = 100000, start = 1.1000;
   double vol = 0.00012;            // per-minute sigma
   double spread = 0.00008;
   int    days = 60;
   unsigned seed = 7;
   std::function<void()> setup;     // set inputs / broker params
   int    restartAtMinute = -1;     // re-run OnDeinit/OnInit at this minute of every day
};

static datetime T0() { return (datetime)days_from_civil(2026, 1, 5) * 86400; }   // a Monday

static void build_bars(const Cfg &c)
  {
   std::mt19937 rng(c.seed);
   std::normal_distribution<double> n(0.0, 1.0);
   g_sim.bars.clear();
   double price = c.start;
   for(int d = 0; d < c.days; d++)
     {
      long dayIdx = days_from_civil(2026, 1, 5) + d;
      int wd = (int)((dayIdx + 4) % 7);                       // 0 = Sunday
      if(wd == 0 || wd == 6) continue;
      double drift = n(rng) * c.vol * 0.25;                     // daily trend so breakouts happen
      for(int m = 0; m < 1440; m++)
        {
         double o = price;
         double cl = o + drift + n(rng) * c.vol;
         double h = std::max(o, cl) + std::fabs(n(rng)) * c.vol * 0.5;
         double l = std::min(o, cl) - std::fabs(n(rng)) * c.vol * 0.5;
         o = NormalizeDouble(o, c.digits); cl = NormalizeDouble(cl, c.digits);
         h = NormalizeDouble(h, c.digits); l = NormalizeDouble(l, c.digits);
         g_sim.bars.push_back({ (datetime)dayIdx * 86400 + m * 60, o, h, l, cl });
         price = cl;
        }
     }
  }

static void check_stops_hit()
  {
   for(size_t i = 0; i < g_sim.positions.size();)
     {
      SimPos &p = g_sim.positions[i];
      double b = g_sim.tick.bid, a = g_sim.tick.ask;
      if(p.type == 0 && ((p.sl > 0 && b <= p.sl) || (p.tp > 0 && b >= p.tp))) { sim_close_position(i, b); continue; }
      if(p.type == 1 && ((p.sl > 0 && a >= p.sl) || (p.tp > 0 && a <= p.tp))) { sim_close_position(i, a); continue; }
      i++;
     }
  }

static int run(const Cfg &c, bool expectInitOk = true)
  {
   std::cout << "\n== " << c.name << "\n";
   g_sim = Sim();
   g_sim.symbol = c.symbol; g_sim.digits = c.digits; g_sim.point = c.point; g_sim.tickSize = c.point; g_sim.contract = c.contract;
   // reset inputs to defaults
   AuthorizedAccount = 0; FixedLotSize = 0.01; RiskPercent = 0.0; RangeStartHour = 8; RangeEndHour = 10; TradeEndHour = 18;
   CloseAtHour = -1; StopLossPips = 30; TakeProfitPips = 60; TrailingStopPips = 0; TrailingStepPips = 1; BreakoutBufferPips = 0;
   MaxSpreadPips = 0; GoldPipSize = 0.10; MagicNumber = 20261213; MaxSlippagePoints = 30; TradeComment = "SessionBreakout";
   ShowPanel = true; DrawRange = true;
   if(c.setup) c.setup();
   build_bars(c);

   g_sim.cur = 0; g_sim.forming = g_sim.bars[0];
   g_sim.tick = { g_sim.bars[0].time, g_sim.bars[0].o, g_sim.bars[0].o + c.spread, 0, 0 };
   int rc = OnInit();
   if(!expectInitOk) return rc;
   CHECK(rc == INIT_SUCCEEDED, "OnInit returned " << rc);
   if(rc != INIT_SUCCEEDED) return rc;

   for(size_t i = 0; i < g_sim.bars.size() && !g_sim.removed; i++)
     {
      const SimBar &b = g_sim.bars[i];
      g_sim.cur = (int)i;
      bool upFirst = (b.c < b.o);
      double path[4] = { b.o, upFirst ? b.h : b.l, upFirst ? b.l : b.h, b.c };
      g_sim.forming = { b.time, b.o, b.o, b.o, b.o };
      for(int k = 0; k < 4; k++)
        {
         double px = path[k];
         g_sim.forming.h = std::max(g_sim.forming.h, px); g_sim.forming.l = std::min(g_sim.forming.l, px); g_sim.forming.c = px;
         g_sim.tick = { b.time + k * 15, px, NormalizeDouble(px + c.spread, c.digits), 0, 0 };
         check_stops_hit();
         if(c.restartAtMinute >= 0 && k == 0 && (b.time % 86400) == c.restartAtMinute * 60)
           { OnDeinit(0); int r2 = OnInit(); CHECK(r2 == INIT_SUCCEEDED, "re-init failed"); }
         OnTick();
        }
     }
   return rc;
  }

// independent recomputation of the range for checking entries
static bool ref_range(datetime day, double &hi, double &lo)
  {
   datetime s = day + RangeStartHour * 3600, e = day + RangeEndHour * 3600;
   hi = -1e9; lo = 1e9; bool any = false;
   for(auto &b : g_sim.bars) if(b.time >= s && b.time < e) { hi = std::max(hi, b.h); lo = std::min(lo, b.l); any = true; }
   return any;
  }

static void common_checks(double pip, bool expectTrades = true)
  {
   std::map<datetime, int> buys, sells;
   int ins = 0;
   for(auto &d : g_sim.deals)
     {
      if(d.entry != DEAL_ENTRY_IN) continue;
      ins++;
      datetime day = d.time - d.time % 86400;
      (d.type == 0 ? buys : sells)[day]++;
      long sec = d.time % 86400;
      CHECK(sec >= RangeEndHour * 3600 && sec < TradeEndHour * 3600, "entry outside window at " << TimeToString(d.time));
      CHECK(d.sl > 0, "entry without stop loss at " << TimeToString(d.time));
      double hi, lo;
      CHECK(ref_range(day, hi, lo), "no reference range");
      double buf = BreakoutBufferPips * pip;
      if(d.type == 0) CHECK(d.bid > hi + buf - 1e-9, "buy without breakout at " << TimeToString(d.time) << " bid " << d.bid << " hi " << hi);
      else            CHECK(d.bid < lo - buf + 1e-9, "sell without breakout at " << TimeToString(d.time) << " bid " << d.bid << " lo " << lo);
      if(d.type == 0) CHECK(d.sl < d.price && (d.tp == 0 || d.tp > d.price), "buy SL/TP on wrong side");
      else            CHECK(d.sl > d.price && (d.tp == 0 || d.tp < d.price), "sell SL/TP on wrong side");
     }
   for(auto &kv : buys)  CHECK(kv.second == 1, "more than one Buy on " << TimeToString(kv.first, TIME_DATE));
   for(auto &kv : sells) CHECK(kv.second == 1, "more than one Sell on " << TimeToString(kv.first, TIME_DATE));
   for(auto &r : g_sim.rejections) CHECK(false, "broker rejected: " << r);
   if(expectTrades) CHECK(ins > 0, "no trades at all");
   for(auto &m : g_sim.mods)
      CHECK(m.type == 0 ? m.newSL > m.oldSL : m.newSL < m.oldSL, "trailing moved SL backwards on #" << m.ticket);
   int days = (int)(buys.size() + sells.size());
   std::cout << "    entries " << ins << " (buy-days " << buys.size() << ", sell-days " << sells.size() << ", total "
             << days << "), SL moves " << g_sim.mods.size() << ", rejections " << g_sim.rejections.size()
             << ", final balance " << DoubleToString(g_sim.balance, 2) << "\n";
  }

int main()
  {
   // 1. defaults on EURUSD, 5 digits
   { Cfg c; c.name = "EURUSD 5-digit, defaults (fixed 0.01, SL30 TP60)"; run(c); common_checks(0.0001);
     for(auto &d : g_sim.deals) if(d.entry == DEAL_ENTRY_IN) { CHECK(std::fabs(d.volume - 0.01) < 1e-9, "fixed lot not 0.01");
        double slp = (d.type == 0 ? d.price - d.sl : d.sl - d.price) / 0.0001; CHECK(std::fabs(slp - 30) < 0.11, "SL not 30 pips: " << slp); } }

   // 2. risk 1%: lot = 1% balance / loss per lot at SL
   { Cfg c; c.name = "EURUSD risk 1% sizing"; c.setup = []{ RiskPercent = 1.0; };
     run(c); common_checks(0.0001);
     // check first trade exactly (balance still 10000 before first close)
     for(auto &d : g_sim.deals) if(d.entry == DEAL_ENTRY_IN) {
        double lossPerLot = std::fabs(d.price - d.sl) * 100000; double expect = std::floor(100.0 / lossPerLot / 0.01 + 1e-9) * 0.01;
        CHECK(std::fabs(d.volume - expect) < 1e-9, "risk lot " << d.volume << " expected " << expect);
        std::cout << "    first trade lot " << d.volume << " (expected " << expect << ")\n"; break; } }

   // 3. JPY 3-digit
   { Cfg c; c.name = "USDJPY 3-digit"; c.symbol = "USDJPY"; c.digits = 3; c.point = 0.001; c.start = 150.0; c.vol = 0.015; c.spread = 0.010; c.contract = 1000;
     run(c); common_checks(0.01);
     for(auto &d : g_sim.deals) if(d.entry == DEAL_ENTRY_IN) { double slp = (d.type == 0 ? d.price - d.sl : d.sl - d.price) / 0.01; CHECK(std::fabs(slp - 30) < 0.11, "JPY SL pips " << slp); break; } }

   // 4. 4-digit quote
   { Cfg c; c.name = "4-digit EURUSD"; c.digits = 4; c.point = 0.0001; c.spread = 0.0001; run(c); common_checks(0.0001); }

   // 5. Gold 2-digit with trailing + gold preset values
   { Cfg c; c.name = "XAUUSD 2-digit, XAUUSD preset (SL150 TP300 trail100 step10 buffer5 spread5)"; c.symbol = "XAUUSD"; c.digits = 2; c.point = 0.01; c.contract = 100;
     c.start = 2400; c.vol = 0.35; c.spread = 0.25;
     c.setup = []{ StopLossPips = 150; TakeProfitPips = 300; TrailingStopPips = 100; TrailingStepPips = 10; BreakoutBufferPips = 5; MaxSpreadPips = 5; };
     run(c); common_checks(0.10);
     for(auto &d : g_sim.deals) if(d.entry == DEAL_ENTRY_IN) { double sl = (d.type == 0 ? d.price - d.sl : d.sl - d.price); CHECK(std::fabs(sl - 15.0) < 0.011, "gold SL $ " << sl); break; }
     CHECK(!g_sim.mods.empty(), "trailing never moved"); }

   // 6. restart in the middle of every trading day: no duplicate entries
   { Cfg c; c.name = "Restart at 14:00 every day (history check)"; c.restartAtMinute = 14 * 60; run(c); common_checks(0.0001); }

   // 7. broker stops level 50 points + freeze 20 points, SL inside stops level, tight trailing
   { Cfg c; c.name = "Stops level 50pt, freeze 20pt, SL 3 pips, trail 2 pips";
     c.setup = []{ g_sim.stopsLevel = 50; g_sim.freezeLevel = 20; StopLossPips = 3; TakeProfitPips = 2; TrailingStopPips = 2; TrailingStepPips = 0; };
     run(c); common_checks(0.0001); }

   // 7b. trailing that really moves under a strict broker
   { Cfg c; c.name = "Stops level 50pt, freeze 20pt, SL 10, no TP, trail 6 step 0";
     c.setup = []{ g_sim.stopsLevel = 50; g_sim.freezeLevel = 20; StopLossPips = 10; TakeProfitPips = 0; TrailingStopPips = 6; TrailingStepPips = 0; };
     run(c); common_checks(0.0001); CHECK(g_sim.mods.size() > 50, "trailing barely moved"); }

   // 7c. live chart mode: panel and range drawing run every tick
   { Cfg c; c.name = "Live mode (panel + range box drawn)"; c.days = 10; c.setup = []{ g_sim.tester = false; };
     run(c); common_checks(0.0001);
     int boxes = 0; for(auto &o : g_sim.objects) if(o.first.rfind("SBEA_Box_", 0) == 0) boxes++;
     CHECK(boxes >= 7, "range boxes drawn: " << boxes); CHECK(g_sim.objects.count("SBEA_Panel") == 1, "panel missing");
     std::cout << "    range boxes " << boxes << ", panel rows " << (g_sim.objects.size() - (size_t)boxes * 3 - 1) << "\n";
     OnDeinit(0); CHECK(g_sim.objects.empty(), "objects left after removing the EA"); }

   // 8. tiny balance: lots reduced to fit margin or skipped, never "no money"
   { Cfg c; c.name = "Small balance $30, fixed lot 1.00 (margin cut)"; c.setup = []{ g_sim.balance = 30; FixedLotSize = 1.0; };
     run(c); common_checks(0.0001, false);
     for(auto &d : g_sim.deals) if(d.entry == DEAL_ENTRY_IN) { CHECK(d.volume <= 0.02 + 1e-9, "first lot not cut to margin: " << d.volume);
        std::cout << "    first trade lot " << d.volume << " (1.00 requested, $30 free margin)\n"; break; } }

   // 9. min lot 0.1, step 0.1, risk tiny -> skipped not raised
   { Cfg c; c.name = "Risk lot below broker minimum is skipped"; c.setup = []{ g_sim.volMin = 0.1; g_sim.volStep = 0.1; RiskPercent = 0.01; };
     run(c); common_checks(0.0001, false);
     int ins = 0; for(auto &d : g_sim.deals) if(d.entry == DEAL_ENTRY_IN) ins++; CHECK(ins == 0, "traded below min lot"); }

   // 10. netting account: never more than one position, no reversal attempts
   { Cfg c; c.name = "Netting account"; c.setup = []{ g_sim.marginMode = ACCOUNT_MARGIN_MODE_RETAIL_NETTING; TakeProfitPips = 0; StopLossPips = 80; };
     run(c); common_checks(0.0001); }

   // 11. close at hour 20
   { Cfg c; c.name = "CloseAtHour 20, no TP"; c.setup = []{ CloseAtHour = 20; TakeProfitPips = 0; StopLossPips = 200; };
     run(c); common_checks(0.0001);
     for(auto &d : g_sim.deals) if(d.entry == DEAL_ENTRY_OUT) { long s = d.time % 86400; CHECK(s < 20 * 3600 + 60 || d.price == d.sl, "closed late " << TimeToString(d.time)); }
     // every position opened on day D must be closed by 20:01 of day D
     for(auto &in : g_sim.deals) if(in.entry == DEAL_ENTRY_IN) {
        datetime limit = in.time - in.time % 86400 + 20 * 3600 + 60; bool closed = false;
        for(auto &o : g_sim.deals) if(o.entry == DEAL_ENTRY_OUT && o.position == in.position && o.time <= limit) closed = true;
        CHECK(closed, "position from " << TimeToString(in.time) << " not closed by 20:01"); }
     CHECK(g_sim.positions.empty() || g_sim.positions[0].time % 86400 < 20 * 3600, "position left open"); }

   // 12. buffer + max spread
   { Cfg c; c.name = "Breakout buffer 5 pips, max spread 1 pip"; c.setup = []{ BreakoutBufferPips = 5; MaxSpreadPips = 1; };
     run(c); common_checks(0.0001); }
   { Cfg c; c.name = "Spread above MaxSpreadPips blocks entries"; c.spread = 0.0003; c.setup = []{ MaxSpreadPips = 1; };
     run(c); common_checks(0.0001, false);
     int ins = 0; for(auto &d : g_sim.deals) if(d.entry == DEAL_ENTRY_IN) ins++; CHECK(ins == 0, "traded with wide spread"); }

   // 13. volume limit
   { Cfg c; c.name = "Symbol volume limit 0.01"; c.setup = []{ g_sim.volLimit = 0.01; TakeProfitPips = 0; StopLossPips = 300; };
     run(c); common_checks(0.0001);
     for(auto &d : g_sim.deals) if(d.entry == DEAL_ENTRY_IN) CHECK(d.volume <= 0.01 + 1e-9, "volume limit exceeded"); }

   // 14. long-only symbol
   { Cfg c; c.name = "Long-only symbol"; c.setup = []{ g_sim.tradeMode = SYMBOL_TRADE_MODE_LONGONLY; };
     run(c); common_checks(0.0001);
     for(auto &d : g_sim.deals) if(d.entry == DEAL_ENTRY_IN) CHECK(d.type == 0, "sold on long-only symbol"); }

   // 15. input validation
   { std::cout << "\n== Input validation\n";
     struct V { const char *n; std::function<void()> f; };
     V cases[] = {
       { "RangeEnd <= RangeStart", []{ RangeStartHour = 10; RangeEndHour = 10; } },
       { "TradeEnd <= RangeEnd",   []{ TradeEndHour = 10; } },
       { "TradeEnd 25",            []{ TradeEndHour = 25; } },
       { "CloseAtHour 0",          []{ CloseAtHour = 0; } },
       { "CloseAtHour 17 < TradeEnd", []{ CloseAtHour = 17; } },
       { "StopLoss 0",             []{ StopLossPips = 0; } },
       { "Risk 60%",               []{ RiskPercent = 60; } },
       { "Fixed lot 0",            []{ FixedLotSize = 0; } },
       { "Negative TP",            []{ TakeProfitPips = -1; } },
       { "Gold pip 0",             []{ GoldPipSize = 0; } },
     };
     for(auto &v : cases) { Cfg c; c.name = string("  invalid: ") + v.n; c.days = 1; c.setup = v.f;
        int rc = run(c, false); CHECK(rc == INIT_PARAMETERS_INCORRECT, v.n << " accepted (rc " << rc << ")"); }
     Cfg ok; ok.name = "  valid: TradeEnd 24, CloseAtHour -1"; ok.days = 1; ok.setup = []{ TradeEndHour = 24; };
     CHECK(run(ok, false) == INIT_SUCCEEDED, "TradeEnd 24 rejected"); }

   // 16. account lock (input) outside the tester
   { Cfg c; c.name = "AuthorizedAccount mismatch, live"; c.days = 1; c.setup = []{ g_sim.tester = false; AuthorizedAccount = 999; };
     CHECK(run(c, false) == INIT_FAILED, "wrong account accepted");
     Cfg c2; c2.name = "AuthorizedAccount match, live"; c2.days = 1; c2.setup = []{ g_sim.tester = false; AuthorizedAccount = 12345678; };
     CHECK(run(c2, false) == INIT_SUCCEEDED, "right account refused");
     Cfg c3; c3.name = "AuthorizedAccount mismatch, tester allowed"; c3.days = 1; c3.setup = []{ AuthorizedAccount = 999; };
     CHECK(run(c3, false) == INIT_SUCCEEDED, "tester refused");
     Cfg c4; c4.name = "Login not known yet at start, then wrong"; c4.days = 2; c4.setup = []{ g_sim.tester = false; AuthorizedAccount = 999; g_sim.login = 0; };
     CHECK(run(c4, false) == INIT_SUCCEEDED, "pending lock should start");
     g_sim.login = 12345678; OnTick(); CHECK(g_sim.removed, "EA not removed after wrong login appeared"); }

   std::cout << "\n" << (g_fail == 0 ? "ALL CHECKS PASSED" : "FAILURES: " + std::to_string(g_fail)) << "\n";
   return g_fail == 0 ? 0 : 1;
  }
