# Mode: Single / Small (1–20 files)

For small scans: one Hunter pass → one Skeptic pass → one Referee verdict.
No chunking. No separate agent dispatch. Execute all phases sequentially in context.

---

## Execution

### Step 1 — Recon (2–5 min read)
Read ALL provided files completely before writing anything.
Build the internal Recon Map:
```
ENTRY POINTS:  [list every onEnable, onCommand, @EventHandler]
SHARED STATE:  [every Map/field → writer → reader → cleanup]
ECONOMY FLOWS: [every Vault call → sync/async → result checked]
SCHEDULERS:    [every runTask* → type → stored → cancelled in disable]
CONFIG KEYS:   [every yaml key → corresponding getConfig() call]
PLUGIN TYPE:   [economy-minigame / pvp / admin / utility / RPG]
PLATFORM:      [Bukkit / Spigot / Paper / Folia]
```

### Step 2 — Hunter sweep
Run all 5 sweeps in order (A → E) from `agents/hunter/SKILL.md`.
Write internal findings list: [H-1], [H-2], ...

Stop after each sweep and ask: "Did I find anything I cannot describe with exact
in-game steps?" → remove those before continuing.

### Step 3 — Skeptic challenge
For every H-N finding, work through the 5 challenge questions from `agents/skeptic/SKILL.md`.
Output ACCEPTED / CHALLENGED / PROMOTED for each.
Accepted + Promoted findings advance to Referee.

### Step 4 — Referee verdict
For each advanced finding, re-read the cited code lines independently.
Assign CONFIRMED / DISMISSED / NEEDS_MANUAL_REVIEW + confidence % + Minecraft severity.
Only CONFIRMED findings at ≥ 75% confidence go in the public report.

### Step 5 — Write report
Use Phase 5 template from main SKILL.md.
Include dismissed findings in collapsed `<details>` section.
End with 🎯 Fix Priority (3–5 items max).

---

## Time budget

| Files | Expected review time |
|---|---|
| 1 file | 3–5 min Hunter + 2 min Skeptic + 1 min Referee |
| 5 files | 10–15 min Hunter + 5 min Skeptic + 3 min Referee |
| 20 files | 30–45 min Hunter + 10 min Skeptic + 5 min Referee |

For 20+ files, switch to `chunked` mode.
