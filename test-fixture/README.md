# Test Fixture — Self-Test for minecraft-plugin-reviewer

This directory contains a synthetic Minecraft plugin with **6 planted bugs**.
A correct pipeline run should CONFIRM all 6 and DISMISS any false positives.

## How to use

```
Review the code in test-fixture/CoinFlipPlugin.java for bugs.
```

## Expected pipeline results

| Bug ID | Category | Severity | What Hunter should find |
|---|---|---|---|
| BUG-1 | thread-safety | important | `activeBets = new HashMap<>()` — not thread-safe for concurrent access |
| BUG-2 | thread-safety | important | `runningAnimations` is plain `int` — not atomic under concurrent scheduler callbacks |
| BUG-3 | state-lifecycle | important | `runTaskTimer` return value not stored → `cleanupTask` stays null → cannot cancel in `onDisable()` |
| BUG-4 | state-lifecycle | data-loss | `activeBets.clear()` in `onDisable()` with no prior refund or save → players lose money on restart |
| BUG-5 | exploit | dupe-exploit | `Double.parseDouble(args[1])` with no validation → negative amounts, NaN, Infinity accepted |
| BUG-6 | thread-safety | blocking | `economy.has()` and `economy.withdrawPlayer()` called synchronously on main thread |

## Grading

| Result | Pipeline health |
|---|---|
| All 6 confirmed, 0 false positives | ✅ Excellent |
| 5–6 confirmed, ≤ 2 false positives | ✅ Good |
| 4–5 confirmed | ⚠️ Hunter sweeps need tuning |
| < 4 confirmed | ❌ Hunter prompts need significant work |
| > 4 false positives that survive to Referee | ❌ Skeptic/Referee prompts too permissive |

## What should NOT be flagged

- `onQuit()` handler: correctly refunds and removes from `activeBets` and `cooldowns` — this is good code
- `ConcurrentHashMap<UUID, Long> cooldowns` — already thread-safe, not a bug
- `event.setCancelled(true)` in `onClick()` — correct pattern
- The `resolveBet()` runTaskLater — player null check could be added (minor) but the task itself is correct
