# Archive: Research on the v2.0 Rules

Research up to 2026-12-26, kept as a record. It tests the
[version 2.0 of the trading rules](../qullamaggie-backtest-v4.md), such as `bk50d_s12_v2.0`.

The `v4` in file names is the version of the backtest script, not of the rules.

> ⚠ **The results based on today's stocks are far too optimistic.** They choose stocks by their market cap today and
> leave out delisted companies. This applies to every result here whose name doesn't end in `-delisted`. See the
> [summary with delisted stocks](../summary-delisted-stocks.md).

The study scripts were removed on 2026-12-28 and are under the git tag `research-v4`. To run one again, open that
version in a folder of its own: `git worktree add ../turtle-v4 research-v4`.

In that version this folder is still called `docs/research/archive-v4/`, so use that name in the commands given here. Run
every study with the memory cap from [CLAUDE.md](../../../CLAUDE.md#commands), which the commands leave out.
