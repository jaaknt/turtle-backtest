---
name: lightyear-import
description: Fetch Lightyear trades over MCP and import the strategy's ones into the production table turtle.lightyear_transaction, always after the user confirms. Without arguments it proposes trades with a matching signal; with a symbol and date it imports that one trade, e.g. `/lightyear-import DUOL 2026-01-16`.
argument-hint: "[SYMBOL YYYY-MM-DD]"
disable-model-invocation: true
---

# Import Lightyear trades

Arguments: `$ARGUMENTS`, either nothing or a symbol and the date of the trade. With only one of the
two, ask for the other. This writes to **production**: never run step 5 before the user has
confirmed the exact trades in this conversation, and never write the rows with SQL.

1. **Fetch.** With the Lightyear MCP, call `listAccounts`, then `listActivity` with
   `types: ["ORDER", "ORDER_DRAFT", "INVESTMENT_PLAN_ORDER"]` and `size: 50`. Orders
   approved from a draft are listed only inside that draft. If there are several accounts, ask which one. `from` and `to`
   select on the booking time, which can be days after the trade:
   - no arguments: the last 60 days
   - symbol and date: from that date to 7 days after it

   If `hasMore` is true, shorten the period or raise `size`. Never fetch a second page: the
   importer reads one complete response, and a last page looks complete to it. Use no other Lightyear tool: some of them draft orders.

2. **Save** the response unchanged to `data/lightyear/activity-<from>_<to>.json` (gitignored). Copy
   every number and time exactly; do not round, reorder or leave out orders. If the tool's output
   was itself saved to a file, copy that file instead of retyping it.

3. **Preview**, which stores nothing:

   ```bash
   ACTIVE_PROFILE=hetzner-db uv run lightyear-import --activity <file>
   ACTIVE_PROFILE=hetzner-db uv run lightyear-import --activity <file> --symbol DUOL --date 2026-01-16
   ```

   Check that the `Database connection:` line names the VPS. If the importer refuses the file,
   compare the order it names with the MCP response and fix the copy, never the check.
   Compare each proposed trade's time with the response: a wrong time is the one mistake the amount
   checks cannot catch.

4. **Ask.** Show the `PROPOSED` trades in a table (symbol, side, date, quantity, price, total,
   reason), and name the `SKIPPED` ones, which the user can choose as well. Pass on any warning.
   Then ask which to import and stop until the user answers. With nothing new, say so and end.

5. **Import** only the confirmed trades, by the references from the preview:

   ```bash
   ACTIVE_PROFILE=hetzner-db uv run lightyear-import --activity <file> --confirm MCP-… MCP-…
   ```

   It also adds their tickers to the `lightyear` ticker group and links buys to their signals.

6. **Report** the counts it logged. The local mirror gets the rows with the next
   `scripts/update-local-db.sh`.
