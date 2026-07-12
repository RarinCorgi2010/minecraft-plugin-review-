# Mode: Chunked (21+ files)

For large plugins: partition by feature area, run Hunter per chunk, merge findings,
then single Skeptic + Referee pass over merged list.

---

## Step 1 — Recon & Partition

Read: all file names, `plugin.yml`, and top-level class declarations.
Partition files into feature chunks:

```
ECONOMY chunk:    Manager classes, command for economy actions, economy event listeners
GUI chunk:        GUI classes, InventoryHolder impls, click/close listeners
ANIMATION chunk:  Animation classes, scheduler-heavy code
COMMAND chunk:    Command executor classes not covered above
CORE chunk:       Main plugin class, onEnable/onDisable, config loading
CONFIG chunk:     config.yml, messages.yml, plugin.yml (cross-check only)
```

Target: 5–10 files per chunk. Smaller is better for accuracy.

---

## Step 2 — Hunter per chunk

For each chunk, run the full 5-sweep Hunter protocol from `agents/hunter/SKILL.md`.
Write findings with chunk prefix: [ECON-H-1], [GUI-H-1], etc.

**After each chunk**: record any cross-chunk signals:
```
CROSS-CHUNK NOTE: [ChunkA] method X is called from [ChunkB] line Y —
check for thread boundary crossing
```

---

## Step 3 — Merge & deduplicate

Collect all [*-H-N] findings into a single numbered list [H-1], [H-2]...
Deduplicate: same bug reported from different angles in different chunks → keep one.
Add cross-chunk logic conflicts found from cross-chunk notes.

---

## Step 4 — Skeptic (single pass over merged list)

Run Skeptic protocol from `agents/skeptic/SKILL.md` over the merged list.
For cross-chunk findings: verify both sides of the conflict have evidence.

---

## Step 5 — Referee

Same as single mode — re-read code for each advanced finding, assign verdict.

---

## Step 6 — Report

Same format as single mode. Include chunk breakdown in pipeline summary:
```
Pipeline: ECON: 4 findings | GUI: 3 findings | CMD: 2 findings
          Merged: 9 unique | Skeptic challenged: 2 | Referee confirmed: 7
```
