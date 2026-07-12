# Changelog

All notable changes to minecraft-plugin-reviewer are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.0.0/)
Versioning: [Semantic Versioning](https://semver.org/spec/v2.0.0.html)

---

## [2.0.0] — 2026-07-12

### Added
- **Adversarial pipeline**: Hunter → Skeptic → Referee three-agent architecture
  eliminates false positives that waste developer debugging time
- **Skeptic agent** (`agents/skeptic/SKILL.md`): 5 challenge types — UNREACHABLE,
  API_MISREAD, ALREADY_HANDLED, INTENTIONAL, THEORETICAL
- **Referee agent** (`agents/referee/SKILL.md`): independent code re-read, confidence
  scoring (0–100%), fix eligibility gate at 75%
- **Fixer agent** (`agents/fixer/SKILL.md`): Minecraft-native fix patterns with
  confidence gate — refuses to fix NEEDS_MANUAL_REVIEW findings
- **Chunked mode** (`modes/chunked.md`): partitions 21+ file projects by feature area
- **Full reference library**:
  - `reference/api/thread-safety.md` — Bukkit thread model, Folia regional threading
  - `reference/api/vault-economy.md` — Vault atomicity, exploit vectors, persistence
  - `reference/api/inventory-gui.md` — InventoryHolder pattern, animation safety
  - `reference/patterns/logic-conflicts.md` — 15 cross-feature conflict patterns
  - `reference/patterns/state-lifecycle.md` — Map/Task/Inventory lifecycle
  - `reference/checklists/config-alignment.md` — plugin.yml and config.yml audit
- **JSON schema** (`schemas/findings.json`) for machine-readable output
- **Scripts**: `count-findings.py`, `validate-findings.py`
- **Test fixture**: `CoinFlipPlugin.java` with 6 planted bugs + grading rubric
- **Minecraft severity scale**: dupe-exploit 🔴💰, server-crash 🔴💥, data-loss 🔴📦,
  blocking 🔴, important 🟠, nit 🟡, improvement 🔵, praise 🌟
- Hunter Sweep E: permission check inconsistency between command and GUI handlers (P-15)
- Hunter Sweep B: Folia RegionScheduler / EntityScheduler detection

### Changed
- SKILL.md restructured into 6 named phases with clear agent boundaries
- Severity labels now Minecraft-specific (not generic Java: blocking/important/nit)
- All findings require `Scenario:` field with exact in-game reproduction steps
- Report includes `<details>` collapsed section for dismissed findings (transparency)

### Removed
- Generic Java patterns not specific to Minecraft plugins
- CVSS scoring (replaced with Minecraft severity scale)

---

## [1.0.0] — 2026-06-01

### Added
- Initial skill: four-phase review (Context → Flow Tracing → Analysis → Report)
- Bukkit/Spigot/Paper/Folia platform detection
- Sweep A–E: exploit, thread safety, state lifecycle, config, logic conflicts
- Vault economy reference with atomicity patterns
- Thread safety reference with sync/async rules
- 15 logic conflict patterns (Minecraft examples)
- `plugin.yml` and `config.yml` alignment checklist
- `count-findings.py` script
