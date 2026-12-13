# Selling Session Breakout EA: step by step

Work through these steps in order. Steps 1–3 happen on your Windows PC with MetaTrader 5.

## 1. Compile (5 minutes)

1. In MetaTrader 5 press **F4** to open MetaEditor.
2. In MetaEditor: **File > Open Data Folder**, go to `MQL5\Experts`, and copy `MQL5/Experts/SessionBreakoutEA.mq5` from this folder into it.
3. Open the file in MetaEditor and press **F7**.
4. The Errors tab at the bottom should end with `0 errors, 0 warnings`. That creates `SessionBreakoutEA.ex5` next to the `.mq5`.
5. If you see any error or warning, copy the whole Errors tab and send it to me. I'll fix it.

The code was checked here with a strict C++ build (0 warnings) and 30+ simulated scenarios (see `tools/sim`), but MetaEditor itself could not run here. That's why step 4 matters.

## 2. Backtest before you list anything (1–2 evenings)

Buyers and MQL5 moderators expect real backtest results, and you need to know whether the strategy holds up. Nobody has tested it on real data yet.

1. MT5: **View > Strategy Tester**, choose **Expert Advisor > SessionBreakoutEA**.
2. Run each of these, with **Every tick based on real ticks** and a $10,000 deposit:
   - XAUUSD, H1 chart, last 2 years, preset `presets/SessionBreakout_XAUUSD.set`
   - EURUSD, H1 chart, last 2 years, preset `presets/SessionBreakout_EURUSD.set`
3. Save from each run: the **Backtest** tab (screenshot), the **Graph** tab (screenshot), and the report (right-click > Report > HTML).
4. Look at it honestly. If the equity curve falls, change the hours or stops and test again. Don't list a losing setup. Don't over-optimise one period either: check any settings you pick on a different year too.
5. Make sure your broker's server time is what you think it is (see section 3 of the user guide).

Screenshots for MQL5 must be in English and at least 720 px on one side. You can upload up to 12.

## 3. Choose where to sell

| | MQL5 Market | Payhip (direct) |
|---|---|---|
| Licence | MQL5 locks it to the buyer's PC (activations) | You lock it to the buyer's account number |
| What you upload | the `.ex5`, unlocked | one `.ex5` per buyer, made with `tools/make_buyer_copy.sh` |
| Validation | automatic test on MetaQuotes-Demo | none |
| Fee | MQL5 takes a share of each sale | Payhip fee plus payment fees |
| Reach | traders searching the Market | only your own traffic |

You can do both. **Never upload a locked copy to MQL5**: `LOCKED_ACCOUNT` and `AuthorizedAccount` must stay at 0 there, or the automatic check fails.

## 4. MQL5 Market

1. **Seller account:** mql5.com > your profile > **Seller**. Accept the rules. Upload a recent photo of your ID (a photo, not a scan), then a selfie holding the same ID.
2. **Market > Add Product** (in your seller area), type **Expert Advisor**, platform **MetaTrader 5**.
3. **Name:** `Session Breakout EA`. No money words, no all-caps.
4. **Logo:** upload `listing/logo_200.png` and choose "From big logo".
5. **Description:** paste `listing/MQL5_Market_Description.txt`. It already follows the rules: no emojis, no links, no profit promises, and a risk disclaimer at the end.
6. **Screenshots:** your backtest screenshots from step 2, plus one live chart showing the panel and range box.
7. **Price:** look at what similar new range-breakout EAs without a track record charge on the Market today and stay in that range. A monthly rental lowers the barrier for a new product with no reviews yet.
8. **Versions:** upload `SessionBreakoutEA.ex5`. MQL5 runs it on MetaQuotes-Demo across several symbols and timeframes, which takes about 10 minutes.
   - If it fails, copy the whole report and send it to me.
   - The EA is built for the usual failures: invalid volume, not enough money, invalid stops, modify with no changes, and no trading operations. Every order is checked before it is sent.
9. **Publish.** For every later update, raise `#property version` in the code (1.00 → 1.01), compile, and upload the new `.ex5` with a short changelog.

## 5. Payhip

1. **New product > Digital download.**
2. Title and description: `listing/Payhip_Description.txt`. Cover image: `listing/payhip_cover_1280x720.png`.
3. Product file: a zip made with `tools/make_buyer_pack.sh`, containing the user guide and both presets.
4. In the product settings, turn on a checkout question (or add a note on the receipt) asking for the buyer's **MT5 account number**.
5. For each sale:
   ```
   tools/make_buyer_copy.sh 12345678
   ```
   Open `buyer_copies/SessionBreakoutEA_12345678.mq5` in MetaEditor, press F7, and email the buyer **only** `SessionBreakoutEA_12345678.ex5`. Never send the `.mq5` source.
6. The description promises the file within 24 hours. Keep that promise or change the wording.

The lock checks the account number, so a buyer can't share their copy with someone on another account. It is not unbreakable (no MT5 lock is), but it stops casual sharing.

## 6. What's in this folder

| Path | What it is |
|---|---|
| `MQL5/Experts/SessionBreakoutEA.mq5` | The EA source. Keep it private. |
| `presets/*.set` | Starting presets for XAUUSD and EURUSD (MT5 UTF-16 format) |
| `listing/MQL5_Market_Description.txt` | MQL5 product description |
| `listing/Payhip_Description.txt` | Payhip title and description |
| `listing/Risk_Disclaimer.txt` | Risk disclaimer on its own |
| `listing/logo_200.png` | 200×200 Market logo |
| `listing/payhip_cover_1280x720.png` | Payhip cover image |
| `listing/SessionBreakoutEA_User_Guide.pdf` | Buyer manual (6 pages) |
| `tools/make_buyer_copy.sh` | Makes a copy locked to one buyer's account |
| `tools/make_buyer_pack.sh` | Zips the guide and presets for Payhip |
| `tools/sim/` | Compile check and simulator: `tools/sim/run_tests.sh` |
| `design/` | Source for the logo, cover and guide: `node design/render.js` |

## Rules to keep

- Never promise profit or show money in the logo or title. MQL5 rejects it, and it isn't honest.
- Always include the risk disclaimer.
- Answer buyer questions quickly. Early reviews decide whether a new product sells.
