# State & Lifecycle Reference

## The lifecycle question for every Map/field

For every `Map`, `Set`, `List`, or significant field, answer ALL of these:

| Question | Red flag if... |
|---|---|
| When is it populated? | Populated lazily with no bound |
| When is it cleared? | Only in onDisable(), not on player exit |
| Is it persisted? | In-memory only, data matters across restarts |
| Is it thread-safe? | HashMap in async context |
| Is it bounded? | Can grow unbounded under spam/abuse |

---

## onDisable() — canonical pattern

```java
@Override
public void onDisable() {
    // ── 1. Cancel all scheduled tasks FIRST ──────────────────────────────────
    //    Tasks may fire between steps if not cancelled first
    animationTasks.values().forEach(t -> { if (!t.isCancelled()) t.cancel(); });
    animationTasks.clear();
    if (globalTimerTask != null && !globalTimerTask.isCancelled()) {
        globalTimerTask.cancel();
    }

    // ── 2. Close open inventories ────────────────────────────────────────────
    openInventories.keySet().stream()
        .map(Bukkit::getPlayer)
        .filter(Objects::nonNull)
        .forEach(HumanEntity::closeInventory);
    openInventories.clear();

    // ── 3. Refund active economy transactions ─────────────────────────────────
    //    Do this synchronously on disable — no async allowed in onDisable()
    for (Map.Entry<UUID, CoinFlipBet> entry : activeBets.entrySet()) {
        OfflinePlayer owner = Bukkit.getOfflinePlayer(entry.getKey());
        economy.depositPlayer(owner, entry.getValue().getAmount());
    }
    activeBets.clear();

    // ── 4. Save persistent data BEFORE clearing ───────────────────────────────
    savePlayerStats();   // writes to YAML / SQLite
    saveActiveBets();    // or the refund above handles this
    playerStats.clear();

    // ── 5. Clear remaining tracking state ────────────────────────────────────
    cooldowns.clear();
    pendingSignInput.clear();
    processingJoin.clear();

    getLogger().info("Cleanup complete. All tasks cancelled, data saved.");
}
```

---

## PlayerQuitEvent — canonical cleanup

```java
@EventHandler(priority = EventPriority.MONITOR)
public void onQuit(PlayerQuitEvent event) {
    UUID uuid = event.getPlayer().getUniqueId();

    // ── 1. Cancel player-specific tasks ──────────────────────────────────────
    BukkitTask task = animationTasks.remove(uuid);
    if (task != null && !task.isCancelled()) task.cancel();

    // ── 2. Handle in-progress economy ────────────────────────────────────────
    CoinFlipBet bet = activeBets.remove(uuid);
    if (bet != null) {
        // Refund — use OfflinePlayer to avoid requiring online status
        economy.depositPlayer(event.getPlayer(), bet.getAmount());
        // Notify bet owner if this player was the joiner
        if (!bet.getOwnerUUID().equals(uuid)) {
            Player owner = Bukkit.getPlayer(bet.getOwnerUUID());
            if (owner != null) owner.sendMessage(ChatColor.YELLOW + "Your opponent disconnected. Bet cancelled.");
        }
    }

    // ── 3. Clear ALL tracking maps ───────────────────────────────────────────
    //    Do NOT miss any. If unsure, grep for every map.put(uuid, ...) call
    openInventories.remove(uuid);
    pendingSignInput.remove(uuid);
    cooldowns.remove(uuid);          // minor, but prevents stale entries
    processingJoin.remove(uuid);
    pendingJoins.remove(uuid);

    // ── 4. No need to close inventory — player already disconnected ───────────
}
```

---

## BukkitTask lifecycle

```java
// Per-player task pattern
private final Map<UUID, BukkitTask> playerTasks = new ConcurrentHashMap<>();

// Start
public void startFor(UUID uuid) {
    stopFor(uuid);  // cancel existing if any — idempotent
    BukkitTask task = Bukkit.getScheduler().runTaskTimer(plugin, () -> {
        Player p = Bukkit.getPlayer(uuid);
        if (p == null || !p.isOnline()) {
            stopFor(uuid);   // self-clean
            return;
        }
        tickFor(p);
    }, 0L, 20L);
    playerTasks.put(uuid, task);
}

// Stop
public void stopFor(UUID uuid) {
    BukkitTask t = playerTasks.remove(uuid);
    if (t != null && !t.isCancelled()) t.cancel();
}

// onDisable()
playerTasks.values().forEach(t -> { if (!t.isCancelled()) t.cancel(); });
playerTasks.clear();
```

---

## Persistence patterns

### FlatFile — YamlConfiguration (simple, no dependencies)

```java
private File statsFile;
private FileConfiguration statsData;

@Override
public void onEnable() {
    statsFile = new File(getDataFolder(), "stats.yml");
    if (!statsFile.exists()) {
        saveResource("stats.yml", false);  // copy from jar if bundled
    }
    statsData = YamlConfiguration.loadConfiguration(statsFile);
    loadPlayerStats();
}

private void loadPlayerStats() {
    for (String key : statsData.getKeys(false)) {
        try {
            UUID uuid = UUID.fromString(key);
            PlayerStats stats = new PlayerStats(
                statsData.getInt(key + ".wins"),
                statsData.getInt(key + ".losses"),
                statsData.getDouble(key + ".profit")
            );
            playerStats.put(uuid, stats);
        } catch (IllegalArgumentException e) {
            getLogger().warning("Invalid UUID in stats.yml: " + key);
        }
    }
}

// Call in onDisable() (sync OK) or periodically async
private void savePlayerStats() {
    playerStats.forEach((uuid, stats) -> {
        String path = uuid.toString();
        statsData.set(path + ".wins",   stats.getWins());
        statsData.set(path + ".losses", stats.getLosses());
        statsData.set(path + ".profit", stats.getProfit());
    });
    try {
        statsData.save(statsFile);
    } catch (IOException e) {
        getLogger().severe("Failed to save stats.yml: " + e.getMessage());
    }
}
```

### Async periodic autosave (prevents data loss between restarts)

```java
private BukkitTask autosaveTask;

@Override
public void onEnable() {
    // Autosave every 5 minutes (6000 ticks)
    autosaveTask = Bukkit.getScheduler().runTaskTimerAsynchronously(plugin, () -> {
        savePlayerStats();  // async is fine — only writes to file, no Bukkit API
    }, 6000L, 6000L);
}

@Override
public void onDisable() {
    if (autosaveTask != null) autosaveTask.cancel();
    savePlayerStats();  // final synchronous save on shutdown
}
```

---

## Memory leak detection

Signs of memory leaks in long-running Minecraft servers:

1. **UUID accumulation**: `activeBets.size()` grows monotonically even after players leave
2. **Task accumulation**: registered task count grows per player who joins the server
3. **Inventory tracking drift**: `openInventories.size()` doesn't return to 0 after all players leave

**Grep patterns to find leaks**:
```bash
# Find every put() call — verify there's a matching remove() on quit/disable
grep -n "\.put(" *.java

# Find every runTaskTimer call — verify BukkitTask is stored and cancelled
grep -n "runTaskTimer\|runTaskTimerAsynchronously" *.java

# Find every openInventory call — verify tracked
grep -n "openInventory\|player\.openInventory" *.java
```
