# Thread Safety Reference — Bukkit / Spigot / Paper / Folia

## The One Rule

The Bukkit server runs on a single **main server thread**.
Almost all Bukkit API is only safe on this thread.
Violating this causes **silent data corruption**, **ConcurrentModificationException**,
or **server crashes** — often with delayed symptoms that are hard to trace.

---

## Thread map

```
MAIN THREAD (safe for ALL Bukkit API)
├── onEnable() / onDisable()
├── @EventHandler methods (all events fire on main thread)
├── CommandExecutor.onCommand()
├── Bukkit.getScheduler().runTask()           ← sync, immediate
├── Bukkit.getScheduler().runTaskLater()      ← sync, delayed
└── Bukkit.getScheduler().runTaskTimer()      ← sync, repeating

ASYNC THREAD (NEVER touch Bukkit API here)
├── Bukkit.getScheduler().runTaskAsynchronously()
├── Bukkit.getScheduler().runTaskTimerAsynchronously()
├── new Thread() / ExecutorService
└── CompletableFuture callbacks
```

---

## What MUST run on main thread

```java
// Player operations
player.sendMessage()
player.sendTitle()
player.sendActionBar()
player.teleport()
player.kickPlayer()
player.getInventory()
player.openInventory()
player.closeInventory()
player.addPotionEffect()
player.setHealth() / player.setFoodLevel()

// World / Block operations
world.getBlockAt()
world.setBlock() / block.setType()
location.getBlock()
world.spawnEntity()
world.dropItem()

// Inventory / GUI
Bukkit.createInventory()
inventory.setItem() / inventory.clear()
inventory.getItem()

// Entity operations
entity.remove()
entity.setVelocity()
entity.teleport()

// Server operations
Bukkit.broadcastMessage()
Bukkit.getOnlinePlayers()
Bukkit.getWorld()
```

## What SHOULD run async

```java
// Economy / Vault (if DB-backed, these are blocking I/O)
economy.getBalance(player)
economy.has(player, amount)
economy.withdrawPlayer(player, amount)
economy.depositPlayer(player, amount)

// File I/O
new YamlConfiguration().load(file)
fileConfiguration.save(file)
Files.writeString(path, data)

// Database queries (HikariCP, SQLite, MySQL)
connection.prepareStatement(sql).executeQuery()
hikariDataSource.getConnection()

// HTTP / external API calls
httpClient.send(request, BodyHandlers.ofString())

// Heavy computation over many players/items
// anything > ~1ms that doesn't need Bukkit API
```

---

## Correct async → sync handoff (canonical pattern)

```java
// CORRECT
Bukkit.getScheduler().runTaskAsynchronously(plugin, () -> {
    // Step 1: blocking I/O off main thread
    double balance = economy.getBalance(player);
    EconomyResponse result = economy.withdrawPlayer(player, amount);

    // Step 2: hand result back to main thread for Bukkit API
    Bukkit.getScheduler().runTask(plugin, () -> {
        if (!result.transactionSuccess()) {
            player.sendMessage(ChatColor.RED + "Insufficient funds.");
            return;
        }
        player.openInventory(buildResultGUI(player, balance));
    });
});

// WRONG — Vault sync on main thread
double balance = economy.getBalance(player);  // blocks server tick
player.openInventory(buildResultGUI(player, balance));
```

---

## Shared state between threads

```java
// WRONG — plain int, not atomic
private int animationCount = 0;
animationCount++;   // read-modify-write is NOT atomic

// CORRECT
private final AtomicInteger animationCount = new AtomicInteger(0);
animationCount.incrementAndGet();
animationCount.updateAndGet(v -> Math.max(0, v - 1)); // safe decrement

// WRONG — HashMap for shared state
private final Map<UUID, GameState> states = new HashMap<>();

// CORRECT
private final Map<UUID, GameState> states = new ConcurrentHashMap<>();

// WRONG — iterating a shared collection without snapshot
for (Player p : activePlayers) {
    // another thread may modify activePlayers here
}

// CORRECT — snapshot first
new ArrayList<>(activePlayers).forEach(p -> { ... });
```

---

## BukkitTask lifecycle

```java
// WRONG — task created, never stored, never cancelled
Bukkit.getScheduler().runTaskTimer(plugin, () -> tick(), 0L, 20L);

// CORRECT — store and cancel in onDisable()
private final Map<UUID, BukkitTask> playerTasks = new ConcurrentHashMap<>();

public void startGameLoop(UUID playerUUID) {
    BukkitTask task = Bukkit.getScheduler().runTaskTimer(plugin, () -> {
        Player p = Bukkit.getPlayer(playerUUID);
        if (p == null || !p.isOnline()) {
            stopGameLoop(playerUUID);  // self-cleanup if player gone
            return;
        }
        tick(p);
    }, 0L, 20L);
    playerTasks.put(playerUUID, task);
}

public void stopGameLoop(UUID playerUUID) {
    BukkitTask task = playerTasks.remove(playerUUID);
    if (task != null && !task.isCancelled()) task.cancel();
}

@Override
public void onDisable() {
    // Cancel all remaining tasks before unloading
    playerTasks.values().forEach(t -> { if (!t.isCancelled()) t.cancel(); });
    playerTasks.clear();
}
```

---

## Folia — Regional Threading (Paper fork)

Folia splits the world into regions, each with its own thread. Rules are stricter:

```
// WRONG in Folia — BukkitScheduler doesn't exist
Bukkit.getScheduler().runTask(plugin, runnable);

// CORRECT in Folia — use RegionScheduler for world-location tasks
plugin.getServer().getRegionScheduler().run(plugin, location, task -> {
    // runs on the region thread owning that location
    world.getBlockAt(location).setType(Material.DIAMOND_BLOCK);
});

// CORRECT in Folia — use EntityScheduler for entity tasks
entity.getScheduler().run(plugin, task -> {
    entity.teleport(destination);
}, null, 1L);

// CORRECT in Folia — GlobalRegionScheduler for non-location tasks
plugin.getServer().getGlobalRegionScheduler().run(plugin, task -> {
    // global server operations (no world location needed)
});
```

**Flag**: Any code using `Bukkit.getScheduler()` in a Folia-targeted plugin is broken.
Check `plugin.yml` for `folia-supported: true` as the signal.

---

## Detection checklist

```
□ All Bukkit API calls are on main thread (in @EventHandler, onCommand, or runTask callback)
□ All Vault / DB / file calls are on async thread (in runTaskAsynchronously callback)
□ Async callbacks that need Bukkit API hand off via Bukkit.getScheduler().runTask()
□ Shared counters use AtomicInteger / AtomicLong — not int/long
□ Shared maps use ConcurrentHashMap — not HashMap / LinkedHashMap
□ player.isOnline() checked before any delayed operation targeting a specific player
□ All BukkitTask references stored, all cancelled in onDisable()
□ No Thread.sleep() or busy-wait on any thread (use runTaskLater instead)
□ No synchronized blocks where ConcurrentHashMap.computeIfAbsent() suffices
□ Folia: no Bukkit.getScheduler() usage if plugin.yml has folia-supported: true
```
