# Cross-Feature Logic Conflict Patterns
## Minecraft Plugin Edition — 15 Patterns

**Detection rule**: All three must hold before declaring a conflict:
1. Code evidence from ≥ 2 locations (quote both)
2. Concrete in-game scenario where a player observes wrong behavior
3. Not obviously intentional (no comment explaining the design)

If unsure → mark `❓ NEEDS CONFIRMATION`, not `⚠️ CONFIRMED`

---

## P-01 · Config Value Silently Ignored

```java
// config.yml: animation.speed.ticks: 8

// AnimationManager.java:81
// Fixed: 4 ticks per frame (config key kept for backward compat but ignored)
int frameTicks = DEFAULT_FRAME_TICKS;  // always 4, ignores config
```
**In-game**: Admin spends 20 minutes tuning animation speed. Nothing changes.
**Signal**: Comments containing "ignored", "legacy", "kept for backward compat", "deprecated"

---

## P-02 · Duplicate Logic That Drifts

```java
// CoinFlipCommand.java:248   — parseMoney() — 20 lines
// CoinFlipListener.java:402  — parseMoney() — 20 lines identical
```
**In-game**: Bug patched in command path (e.g. negative value check). GUI path untouched.
Players discover they can dupe by using the sign input instead of command.
**Signal**: Same method name in 2+ files; diff shows near-identical bodies

---

## P-03 · Command vs GUI Handler Threading Mismatch

```java
// CoinFlipListener.java — GUI click (CORRECT)
Bukkit.getScheduler().runTaskAsynchronously(plugin, () -> {
    double bal = VaultUtil.getBalance(player);
    Bukkit.getScheduler().runTask(plugin, () -> { /* Bukkit API */ });
});

// CoinFlipCommand.java — /coinflip random (WRONG)
double bal = VaultUtil.getBalance(player);  // sync on main thread
```
**In-game**: Command lags server under load; GUI button does not. Same feature, different quality.

---

## P-04 · Rollback Bypasses Validation

```java
// Validated path:
public void addBet(CoinFlipBet bet) {
    validateBet(bet);
    activeBets.put(bet.getOwnerUUID(), bet);
    notifyListeners(BetEvent.CREATED, bet);
}
// Rollback — skips validation AND listeners:
activeBets.put(bet.getOwnerUUID(), bet);   // direct write
```
**In-game**: After a failed join attempt, restored bet bypasses any per-player limits or
notification hooks added to addBet() later. Silent regression as plugin evolves.

---

## P-05 · State Not Cleared on All Exit Paths

```java
// onQuit handler:
void onQuit(PlayerQuitEvent e) {
    UUID uuid = e.getPlayer().getUniqueId();
    refundActiveBet(uuid);       // ✓ money returned
    // ✗ openInventories not cleared
    // ✗ signInputState not cleared
    // ✗ pendingJoins not cleared
    // ✗ animationTasks not cancelled
}
```
**In-game**: Player disconnects mid-bet → reconnects → GUI shows wrong state, or animation
task fires on an offline player → NPE cascade.
**Check**: List every `map.put(uuid, ...)` call → verify onQuit removes from ALL of them.

---

## P-06 · Critical Data Not Persisted

```java
private final Map<UUID, PlayerStats> playerStats = new ConcurrentHashMap<>();

@Override
public void onDisable() {
    playerStats.clear();  // no save before clear!
}
```
**In-game**: `/restart` → all player win/loss history gone. Players report leaderboard reset.
**Check**: Every important Map → does onDisable() save it to YamlConfiguration or DB first?

---

## P-07 · Non-Atomic Bet Join — Dupe Vector

```java
// executeCoinFlip():
CoinFlipBet bet = takeAndRemoveBet(ownerUUID);  // removes from map
// ... validation ...
if (!economy.has(joiner, amount)) {
    activeBets.put(bet.getOwnerUUID(), bet);     // put back directly (not via addBet!)
}
```
**In-game**: Two players click "Join" simultaneously. Both pass `takeAndRemoveBet()`.
First player fails balance check → bet restored. Second player joins the now-restored bet.
First player's refund fires too. Net: money created from nothing.

---

## P-08 · Shared Counter Without Atomicity

```java
private int runningAnimations = 0;   // NOT thread-safe

// In scheduler tasks (can run "simultaneously" between ticks):
runningAnimations++;
runningAnimations = Math.max(0, runningAnimations - 1);
```
**In-game**: Two animations start in the same tick. Both read `0`, both write `1`.
System thinks 1 animation is running — cleanup fires early, cuts animations short.
**Fix**: `AtomicInteger.incrementAndGet()` / `updateAndGet(v -> Math.max(0, v-1))`

---

## P-09 · getLong() Reading a Decimal Config Value

```java
// config.yml: maxamount: 999.99

double max = plugin.getConfig().getLong("settings.maxamount");
// getLong() returns 999 — player can bet exactly 999 when limit should be 999.99
```
**In-game**: Admin sets precise limit. Players can exceed it by a fraction.
Usually minor but can matter for economy balance on competitive servers.

---

## P-10 · Sign Input Not Validated Before Economy Call

```java
// CoinFlipListener — SignChangeEvent handler
String input = event.getLines()[0];
double amount = Double.parseDouble(input);   // throws on non-number, no catch
createBet(player, amount);                   // no negative check, no max check
```
**In-game**:
- Player types `-9999` → negative withdrawal → some economy plugins credit the account
- Player types `NaN` → Double.parseDouble("NaN") succeeds → undefined economy behavior
- Player types `1e308` → Double.MAX_VALUE → economy plugin overflow

---

## P-11 · Dead Method (Legacy Redirect Never Called)

```java
// AnimationManager.java
private void finishAnimation(/* params */) {
    // Legacy — redirects to new implementation
    showWinnerResultAndFinish(/* params */);
}
// finishAnimation() is never called. Only showWinnerResultAndFinish() is used directly.
```
**In-game**: No direct bug. But next developer calls `finishAnimation()` assuming it does
something different, introduces a double-call bug.

---

## P-12 · BukkitTask Not Cancelled on Disable

```java
// AnimationManager — never stores task reference
Bukkit.getScheduler().runTaskTimer(plugin, () -> {
    tickAnimation();
}, 0L, 4L);
// No BukkitTask variable stored, nothing to cancel in onDisable()
```
**In-game**: `/reload` or plugin disable → task continues running against unloaded plugin
→ `IllegalPluginAccessException`, NPE cascade, or "Plugin attempted to register task
while disabled" spam in console.

---

## P-13 · Inventory Not Tracked — Cannot Close on Disconnect

```java
// CoinFlipListener — opens GUI without tracking
player.openInventory(coinFlipGui);
// openGUIs map never updated
// onQuit() cannot find and close this player's open GUI
```
**In-game**: Player has animation GUI open → disconnects → GUI state never cleaned up.
On reconnect, partial state from previous session may interfere.

---

## P-14 · No Anti-Spam / Rate Limiting

```java
// CoinFlipCommand — no cooldown check
public boolean onCommand(CommandSender sender, Command cmd, ...) {
    Player player = (Player) sender;
    createBet(player, parseAmount(args[0]));  // called on every execution
}
```
**In-game**: Script: `for i in {1..10000}; do /coinflip create 1; done`
→ `activeBets` grows unbounded → server OOM or severe lag within seconds.
**Fix**: `Map<UUID, Long> cooldowns` with `System.currentTimeMillis()` timestamp check

---

## P-15 · Permission Check Inconsistency Between Command and GUI

```java
// CoinFlipCommand — checks permission
if (!player.hasPermission("coinflip.use")) {
    player.sendMessage("No permission.");
    return true;
}

// CoinFlipListener — GUI click handler
@EventHandler
public void onClick(InventoryClickEvent e) {
    if (!(e.getInventory().getHolder() instanceof CoinFlipGUI)) return;
    // No permission check! Player who lost permission can still use GUI
    handleCoinFlipClick(e);
}
```
**In-game**: Player's permission removed while GUI is open. They can still interact with
the GUI and trigger economy operations without permission.
