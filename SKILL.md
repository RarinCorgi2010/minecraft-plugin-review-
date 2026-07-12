---
name: minecraft-plugin-reviewer
version: 2.0.0
description: >
  Adversarial multi-agent bug hunter for Bukkit, Spigot, Paper, and Folia Minecraft plugins.
  Three agents — a Hunter, a Skeptic, and a Referee — independently analyze plugin code.
  Hunter finds bugs. Skeptic challenges every finding. Referee delivers the final verdict.
  Only bugs surviving all three stages reach the report — eliminating false positives that
  mislead developers. Use when reviewing Java plugin code, auditing for dupe exploits,
  checking thread safety, or scanning config alignment. Triggers on: "review plugin",
  "tìm bug plugin", "audit plugin", "check thread safety", "có dupe exploit không",
  "kiểm tra plugin". Do not use for non-Minecraft Java code.
tags: [minecraft, bukkit, spigot, paper, folia, java, plugin, adversarial, multi-agent]
---

# Minecraft Plugin Reviewer — Adversarial Pipeline

Three-agent adversarial bug hunt for Bukkit/Spigot/Paper/Folia plugins.
Eliminates false positives by requiring every finding to survive a Skeptic challenge
before the Referee confirms it. Produces Minecraft-native reports with in-game
reproduction scenarios, not generic Java advice.

```
Hunter (find) → Skeptic (challenge) → Referee (verdict) → [Fix if confirmed]
```

---

## Use this skill when
- Reviewing `.java` files that import `org.bukkit.*`, `io.papermc.*`, or `com.destroystokyo.paper.*`
- Auditing a plugin for dupe exploits, economy bugs, or server crash vectors
- Checking thread safety: scheduler misuse, Vault calls on main thread, non-atomic operations
- Cross-checking `plugin.yml` / `config.yml` against Java source code
- Any prompt containing: "review plugin", "tìm bug", "audit", "dupe exploit", "thread safe"

## Do not use this skill when
- Code has no Bukkit/Spigot/Paper imports (use a general Java reviewer)
- User wants to write a new plugin from scratch (use a generator skill)
- Only config/YAML files provided with no Java source

---

## Phase 0 · Preflight

Before any analysis:

1. **Identify platform** from imports and `plugin.yml` `api-version`:
   - `org.bukkit.*` only → Bukkit/Spigot
   - `io.papermc.*` or `com.destroystokyo.paper.*` → Paper
   - `io.papermc.paper.threadedregions.*` → Folia (stricter thread rules apply)

2. **Identify plugin type**: economy-minigame / pvp / admin / anti-cheat / utility / RPG

3. **Scope check**: full project OR partial snippet?
   - Partial → prepend all findings with: `⚠️ Partial analysis — more issues may exist`

4. **Scale decision**:

| Files | Mode |
|---|---|
| 1–5 | `single` — one Hunter pass, one Skeptic, one Referee |
| 6–20 | `small` — Hunter groups by feature area, one Skeptic, one Referee |
| 21+ | `chunked` — Hunter processes one feature area at a time, merge before Skeptic |

---

## Phase 1 · Recon — Map the Plugin

**Before reading any line of code**, build a mental map:

```
Entry points:    onEnable() · onDisable() · command executors · @EventHandler methods
Shared state:    every Map/Set/List field → who writes, who reads, when is it cleared?
Economy flows:   every Vault call → is it async? is result checked? is it atomic?
Scheduler:       every runTask* call → type? task ID stored? cancelled in onDisable()?
Config:          every config.yml key → corresponding getConfig().get*() call in code?
```

Output a **Recon Map** (internal, not shown to user):
```
SHARED STATE: [field name] → [writer] → [reader] → [cleanup path]
ECONOMY:      [method] → [sync/async] → [result checked: yes/no]
SCHEDULERS:   [task name] → [type] → [stored: yes/no] → [cancelled: yes/no]
CONFIG KEYS:  [yaml.path] → [getConfig().get*("exact.path"): match/mismatch/missing]
ENTRY POINTS: [list all]
```

Load reference files based on what Recon finds:
- Scheduler code → `reference/api/thread-safety.md`
- Vault/economy code → `reference/api/vault-economy.md`
- GUI/Inventory code → `reference/api/inventory-gui.md`
- Config files provided → `reference/checklists/config-alignment.md`
- Multiple files/features → `reference/patterns/logic-conflicts.md`

---

## Phase 2 · Hunter — Find Bugs

Read `agents/hunter/SKILL.md` and execute it.

**Hunter mindset**: Find real bugs that cause observable wrong behavior in-game.
Not style issues. Not theoretical risks. Bugs a player or server admin would actually experience.

Hunter sweeps in priority order:

### Sweep A — Exploit & Safety (highest risk)
```
□ Non-atomic economy operations → dupe exploit vector
□ Vault called on main thread (blocking) → server lag
□ Sign/command input parsed without bounds check → negative amounts, overflow
□ Player disconnect during active transaction → orphaned state, double-refund risk
□ No per-player cooldown/limit → spam/DoS vector
```

### Sweep B — Thread Safety
```
□ Bukkit API called from async thread → crash or silent corruption
□ Shared int/long counter without AtomicInteger → wrong count under concurrent load
□ HashMap shared across threads → ConcurrentModificationException
□ player.isOnline() not checked in delayed tasks → NPE after disconnect
□ BukkitTask not stored/cancelled in onDisable() → "task while disabled" error
```

### Sweep C — State Lifecycle
```
□ Map entry created but not removed on: disconnect · cancel · timeout · onDisable()
□ Important data (stats, history) in-memory only → lost on server restart
□ Open inventory not tracked → cannot close on disconnect
□ GUI opened without entry in tracking map
```

### Sweep D — Config Alignment
```
□ Config key read with wrong name (typo, case, hyphen vs camelCase)
□ Config key commented "ignored" or "legacy" in code → dead config
□ getLong() reading a decimal value → silent truncation
□ hardcoded value overrides what config says
□ plugin.yml command missing from code or vice versa
```

### Sweep E — Logic Conflicts (cross-feature)
```
□ Same logic copied to 2+ files → divergence risk
□ Same feature reachable via command AND GUI → different validation/threading?
□ Rollback path writes to map directly, bypassing addBet()/add*() validation
□ Dead method that is never called (misleads future devs)
```

**Hunter finding format** (internal — for Skeptic):
```
[H-N] SEVERITY | File:LINE | Category
Claim: [what is wrong, one sentence]
Evidence: [quoted code or exact line reference]
Trigger: [exact in-game scenario that causes this]
Impact: [observable consequence for players/server]
```

---

## Phase 3 · Skeptic — Challenge Every Finding

Read `agents/skeptic/SKILL.md` and execute it.

**Skeptic mindset**: Try hard to disprove every Hunter finding. The Skeptic protects
developers from wasting time on false positives. Being wrong here (missing a real bug)
is penalized more than being right.

For each Hunter finding [H-N], the Skeptic must answer:

| Question | If YES | If NO |
|---|---|---|
| Is the claimed code actually reachable in production? | Continue | Challenge: UNREACHABLE |
| Is the impact real, not theoretical? | Continue | Challenge: THEORETICAL |
| Does the Bukkit API actually behave as Hunter claims? (check reference) | Continue | Challenge: API_MISREAD |
| Could this be intentional design? (read comments/context) | Challenge: INTENTIONAL | Continue |
| Does a safer code path exist that Hunter missed? | Challenge: ALREADY_HANDLED | Continue |

**Skeptic output per finding**:
```
[H-N] → ACCEPTED | CHALLENGED | PROMOTED
Verdict: [one sentence]
Confidence: HIGH / MEDIUM / LOW
[If CHALLENGED]: Counter-evidence: [specific code or API fact]
[If PROMOTED]: Severity escalation reason: [why worse than Hunter said]
```

Skeptic rules:
- NEVER challenge without citing specific counter-evidence from the code
- If unsure → ACCEPTED (err toward finding the bug, not missing it)
- PROMOTED = Skeptic found the bug is MORE severe than Hunter said

---

## Phase 4 · Referee — Final Verdict

Read `agents/referee/SKILL.md` and execute it.

**Referee mindset**: Independent judge. Re-reads the original code — does not just
trust Hunter or Skeptic. Delivers final confirmed/dismissed verdict with confidence score.

For each finding that reached the Referee:

```
Re-read the exact code lines cited → verify the claim independently
Check: Does the Skeptic counter-evidence actually hold?
Assign: CONFIRMED / DISMISSED / NEEDS_MANUAL_REVIEW
Confidence: 0–100%
Minecraft severity: DUPE_EXPLOIT / SERVER_CRASH / DATA_LOSS / LAG / SILENT_FAIL / MAINTENANCE
Fix eligible: confidence ≥ 75% → YES | < 75% → MANUAL
```

**Minecraft severity scale** (replaces generic CVSS for plugin context):

| Severity | Icon | Meaning |
|---|---|---|
| `dupe-exploit` | 🔴💰 | Players can duplicate money or items |
| `server-crash` | 🔴💥 | Code path causes server crash or OOM |
| `data-loss` | 🔴📦 | Persistent data lost (stats, inventories, progress) |
| `blocking` | 🔴 | Server severely degraded (main thread blocked) |
| `important` | 🟠 | Feature works incorrectly in real scenarios |
| `nit` | 🟡 | Minor defect, dead code, magic numbers |
| `improvement` | 🔵 | Works today, creates long-term maintenance risk |
| `praise` | 🌟 | Something done well — worth calling out |

---

## Phase 5 · Report

**Write for a Minecraft plugin developer, not a generic Java developer.**
Every finding references Bukkit classes, Spigot behavior, and in-game consequences.

### Finding format
```
### N. [Plain description of the problem] [ICON]
File: FileName.java:LINE–LINE

[2–4 sentences: what the code does, why it's wrong in Bukkit/Spigot context,
what players or admins actually experience when it goes wrong]

[Code block ONLY if the bug cannot be explained clearly in words]

Scenario: [Exact in-game steps that trigger this — "Player types /cf 100 → clicks Join simultaneously with another player → ..."]
Fix: [Specific Bukkit class, method, or pattern — not vague advice]
```

For logic conflicts (cross-feature), add:
```
Also: OtherFile.java:LINE
Conflict: [What FileA does] vs [What FileB assumes]
```

### Report skeleton
```markdown
## 🎮 Plugin Review — [PluginName]

**Platform:** Spigot 1.20 / Paper 1.21 / ...
**Plugin type:** [economy minigame / pvp / utility / ...]
**Files reviewed:** [list]
**Pipeline:** Hunter found N → Skeptic challenged M → Referee confirmed K

**Summary:** K confirmed — 🔴💰 N dupe-exploit · 🔴💥 N crash · 🔴 N blocking · 🟠 N important · 🟡 N nit · 🔵 N improvement

---

[All CONFIRMED findings, severity-descending]

### 1. [Title] 🔴💰
File: ...
[Body]
Scenario: ...
Fix: ...

---

<details>
<summary>Dismissed findings (Skeptic/Referee disproved these)</summary>

[H-N] — [one-line reason for dismissal]

</details>

---

## 🎯 Fix Priority

[3–5 max — only what truly matters]
1. Finding #N — [reason: dupe risk / crash on next restart / data lost every reload]
2. ...

Bạn muốn bắt đầu sửa cái nào trước?
```

---

## Phase 6 · Fix (if requested)

Read `agents/fixer/SKILL.md` when user says "sửa #N" or "fix this".

**Fix rules**:
- Only touch the file(s) explicitly asked about
- If fix affects other files → warn before editing, confirm with user
- Explain why new code is correct (not just what changed)
- After fixing economy code: trace the new flow to verify atomicity holds
- After fixing thread code: confirm Bukkit API is still on main thread, I/O on async

**Fix confidence gate**: Referee confidence < 75% → do NOT auto-fix → explain uncertainty and ask user to confirm the bug exists before writing any code.

---

## Follow-up Modes

After report delivery:

| User says | Response |
|---|---|
| "Sửa #N" | Read fixer/SKILL.md → write corrected code → explain each change → note ripple effects |
| "Tại sao #N nguy hiểm?" | Give exact in-game reproduction: player action → server state → observable result |
| "Chắc chắn không?" | Show code evidence from ≥2 locations; if uncertain, say so explicitly |
| "Sửa hết đi" | Work through priority list top-down, one finding per message, confirm before continuing |
| "Giải thích #N cho người mới" | Re-explain without Bukkit jargon, with analogy if helpful |

---

## References

Load on demand — do not preload all:

```
agents/
├── hunter/SKILL.md          Hunter sweep instructions + Minecraft bug catalog
├── skeptic/SKILL.md         Skeptic challenge protocol + counter-evidence rules
├── referee/SKILL.md         Referee verdict criteria + Minecraft severity scale
└── fixer/SKILL.md           Fix patterns + safety rules for Minecraft code

reference/
├── api/
│   ├── thread-safety.md     Bukkit thread model · sync/async rules · Folia notes
│   ├── vault-economy.md     Vault API · exploit vectors · atomic patterns
│   └── inventory-gui.md     GUI patterns · click handling · memory leaks
├── patterns/
│   ├── logic-conflicts.md   15 cross-feature conflict patterns with Minecraft examples
│   └── state-lifecycle.md   Map/Task/Inventory lifecycle · onDisable · disconnect
└── checklists/
    └── config-alignment.md  plugin.yml audit · config key cross-check · getLong vs getDouble

schemas/
└── findings.json            JSON schema for machine-readable output

assets/
└── report-template.md       Copy-paste report skeleton
```
