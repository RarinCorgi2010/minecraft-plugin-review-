# Report Template

Copy this skeleton and fill in the blanks. Delete sections that don't apply.

---

```markdown
## 🎮 Plugin Review — [PluginName]

**Platform:** Spigot 1.20.6 / Paper 1.21 / Folia 1.20.4 / ...
**Plugin type:** economy minigame / pvp / admin tool / utility / RPG
**Files reviewed:** FileName1.java, FileName2.java, config.yml, plugin.yml
**Pipeline:** Hunter found N → Skeptic challenged M (disproved P, promoted Q) → Referee confirmed K

**Summary:** K confirmed findings
🔴💰 N dupe-exploit · 🔴💥 N server-crash · 🔴📦 N data-loss · 🔴 N blocking · 🟠 N important · 🟡 N nit · 🔵 N improvement

---

### 1. [Plain title describing the exact problem] 🔴💰
File: FileName.java:45–67

[2–4 sentences: what the code does, why it's wrong in Bukkit/Spigot context,
what actually happens in production. Reference Bukkit class names, not generic Java.]

```java
// Optional: short code block ONLY if words aren't sufficient
if (!economy.has(player, amount)) { ... }
economy.withdrawPlayer(player, amount);   // ← window between these two calls
```

Scenario: Player A clicks "Join bet" → passes economy.has() check → simultaneously Player B clicks the same button → both pass → both withdraw → money duplicated
Fix: Withdraw first via economy.withdrawPlayer(), check EconomyResponse.transactionSuccess() — do not separate has() and withdraw()

---

### 2. [Title] ⚠️ LOGIC CONFLICT 🟠
File: FileA.java:128
Also: FileB.java:116

FileA calls VaultUtil.getBalance() synchronously on the main thread. FileB calls the same method inside runTaskAsynchronously(). Same feature, different thread strategy.

Scenario: Player types /coinflip random → main thread blocks on VaultUtil (if DB-backed) → server TPS drops → GUI button path does not lag
Fix: Extract to shared async helper: runTaskAsynchronously() → VaultUtil.getBalance() → runTask() → handle result

---

### 3. [Title] 🟠
File: FileName.java:200

[Explanation]

Scenario: [Player action → consequence]
Fix: [Specific Bukkit method/class to use]

---

### 4. [Title] 🟡
File: FileName.java:81

[Explanation]

Fix: [Recommendation]

---

<details>
<summary>Dismissed findings (Skeptic/Referee disproved these — shown for transparency)</summary>

[H-3] — Skeptic: ALREADY_HANDLED — line 89 null-checks the player before the delayed task fires
[H-7] — Referee: UNREACHABLE — the code path requires isAdmin=true which is never set in this context

</details>

---

## 🎯 Fix Priority

[3–5 items max — only what truly matters. Not a repeat of all findings.]

1. Finding #1 — dupe exploit, players can abuse this immediately with two accounts
2. Finding #3 — data lost on every server restart, affects all player stats
3. Finding #2 — server lag under concurrent players, TPS visible to all online players

Bạn muốn bắt đầu sửa cái nào trước?
```
