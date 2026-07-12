# 🎮 Minecraft Plugin Reviewer

**Adversarial multi-agent bug hunter for Bukkit, Spigot, Paper, and Folia plugins.**

Three AI agents argue with each other so you don't have to debug false positives.
Hunter finds bugs. Skeptic tries to disprove them. Referee delivers the final verdict.
Only bugs that survive all three stages reach your report.

---

## Why adversarial?

Most AI code reviews flood you with findings — half of which don't apply to your plugin.
Debugging a false positive wastes as much time as the real bug.

The adversarial pipeline eliminates this:

| Agent | Rewarded for | Penalized for |
|---|---|---|
| **Hunter** | Finding real bugs | False positives (easy for Skeptic to disprove) |
| **Skeptic** | Disproving false positives | Missing real bugs (2× penalty) |
| **Referee** | Accurate independent verdicts | Blindly trusting either side |

---

## What it finds

**Economy exploits** — dupe vectors, non-atomic check-then-withdraw, negative amount inputs, overflow

**Thread safety** — Bukkit API called from async thread, non-atomic counters (`int` vs `AtomicInteger`), `HashMap` vs `ConcurrentHashMap`, tasks not cancelled in `onDisable()`

**State lifecycle** — UUID leaks in tracking Maps, in-memory data lost on restart, inventory tracking gaps, `PlayerQuitEvent` cleanup holes

**Config alignment** — `config.yml` keys vs `getConfig()` calls (name mismatches, ignored keys, `getLong()` on decimals)

**Logic conflicts** — duplicate logic that drifts, command vs GUI handler inconsistency, rollback path bypassing validation, permission check gaps

---

## Severity scale

| Severity | Icon | Meaning |
|---|---|---|
| `dupe-exploit` | 🔴💰 | Players can duplicate money or items |
| `server-crash` | 🔴💥 | Code path crashes the server or causes OOM |
| `data-loss` | 🔴📦 | Persistent data lost permanently (restart, reload) |
| `blocking` | 🔴 | Main thread blocked — server TPS degraded |
| `important` | 🟠 | Feature works incorrectly in real scenarios |
| `nit` | 🟡 | Minor defect, dead code, magic numbers |
| `improvement` | 🔵 | Works today, maintenance risk long-term |
| `praise` | 🌟 | Something done correctly — called out explicitly |

---

## Pipeline

```
Phase 0 · Preflight    Identify platform, plugin type, scope, select mode
       ↓
Phase 1 · Recon        Map entry points, shared state, economy flows, schedulers, config keys
       ↓
Phase 2 · Hunter       5-sweep scan (exploit → thread → state → config → logic)
       ↓
Phase 3 · Skeptic      Challenge every finding — ACCEPTED / CHALLENGED / PROMOTED
       ↓
Phase 4 · Referee      Re-reads code independently — CONFIRMED / DISMISSED / NEEDS_MANUAL_REVIEW
       ↓
Phase 5 · Report       Minecraft-native findings with in-game scenarios + fix priority
       ↓
Phase 6 · Fix          On request — Minecraft-native fix patterns, confidence-gated
```

---

## Example prompts

```
Review this plugin code for bugs
Tìm bug trong plugin CoinFlip này
Kiểm tra có dupe exploit không
Check thread safety trong AnimationManager
Audit config.yml và code có khớp nhau không
```

---

## Project structure

```
minecraft-plugin-reviewer/
├── SKILL.md                              Core orchestrator — pipeline phases
├── README.md                             This file
├── CHANGELOG.md                          Version history
├── agents/
│   ├── hunter/SKILL.md                   5-sweep bug catalog + finding format
│   ├── skeptic/SKILL.md                  Challenge protocol + 5 challenge types
│   ├── referee/SKILL.md                  Verdict criteria + Minecraft severity scale
│   └── fixer/SKILL.md                    Fix patterns + confidence gate
├── reference/
│   ├── api/
│   │   ├── thread-safety.md              Bukkit thread model · sync/async rules · Folia
│   │   ├── vault-economy.md              Vault API · atomicity · exploit patterns
│   │   └── inventory-gui.md              GUI patterns · click handling · tracking
│   ├── patterns/
│   │   ├── logic-conflicts.md            15 cross-feature conflict patterns
│   │   └── state-lifecycle.md            Map/Task lifecycle · onDisable · onQuit
│   └── checklists/
│       └── config-alignment.md           plugin.yml audit · config key cross-check
├── modes/
│   ├── single.md                         1–20 files: single sequential pass
│   └── chunked.md                        21+ files: chunk by feature area
├── schemas/
│   └── findings.json                     JSON schema for machine-readable output
├── scripts/
│   ├── count-findings.py                 Parse report, print severity summary
│   └── validate-findings.py              Validate findings.json against schema
└── test-fixture/
    ├── CoinFlipPlugin.java               6 planted bugs for pipeline validation
    └── README.md                         Expected results and grading rubric
```

---

## Self-test

To validate the pipeline finds real bugs:

```
Review the code in test-fixture/CoinFlipPlugin.java for bugs
```

Expected: 6 confirmed findings. See `test-fixture/README.md` for the grading rubric.

---

## Supported platforms

| Platform | Thread model | Notes |
|---|---|---|
| Bukkit (legacy) | Single main thread | Full support |
| Spigot | Single main thread | Full support |
| Paper | Single main thread | Paper-specific APIs noted |
| Folia | Regional threading | `RegionScheduler` / `EntityScheduler` rules enforced |

---

## License

MIT
# minecraft-plugin-review- git init git add . git commit -m first commit git branch -M main git remote add origin https://github.com/RarinCorgi2010/minecraft-plugin-review-.git git push -u origin main
# minecraft-plugin-review-
