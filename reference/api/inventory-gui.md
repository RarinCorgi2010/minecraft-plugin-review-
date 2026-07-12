# Inventory GUI Reference — Bukkit / Spigot / Paper

## InventoryHolder pattern (correct foundation)

Never create raw inventories without an InventoryHolder. Without it, you cannot
identify which GUI type triggered a click or close event.

```java
// CORRECT — typed GUI class
public class CoinFlipGUI implements InventoryHolder {
    private final Inventory inventory;
    private final UUID playerUUID;
    private final CoinFlipBet bet;

    public CoinFlipGUI(Plugin plugin, Player player, CoinFlipBet bet) {
        this.playerUUID = player.getUniqueId();
        this.bet = bet;
        this.inventory = Bukkit.createInventory(this, 54, ChatColor.GOLD + "CoinFlip");
        build();
    }

    @Override
    public Inventory getInventory() { return inventory; }
    public UUID getPlayerUUID() { return playerUUID; }
    public CoinFlipBet getBet() { return bet; }

    private void build() {
        // populate slots here on main thread
    }
}

// In listener:
@EventHandler
public void onClick(InventoryClickEvent e) {
    if (!(e.getInventory().getHolder() instanceof CoinFlipGUI gui)) return;
    e.setCancelled(true);  // always cancel in custom GUIs

    int slot = e.getRawSlot();
    // handle slot...
}
```

---

## Tracking open inventories (required for disconnect cleanup)

```java
// In plugin / manager:
private final Map<UUID, CoinFlipGUI> openGUIs = new ConcurrentHashMap<>();

// When opening:
public void openCoinFlipGUI(Player player, CoinFlipBet bet) {
    CoinFlipGUI gui = new CoinFlipGUI(plugin, player, bet);
    openGUIs.put(player.getUniqueId(), gui);
    player.openInventory(gui.getInventory());
}

// On close event:
@EventHandler
public void onClose(InventoryCloseEvent e) {
    if (!(e.getInventory().getHolder() instanceof CoinFlipGUI)) return;
    openGUIs.remove(e.getPlayer().getUniqueId());
}

// On disconnect:
@EventHandler
public void onQuit(PlayerQuitEvent e) {
    UUID uuid = e.getPlayer().getUniqueId();
    openGUIs.remove(uuid);   // don't need to close — player already gone
    // handle any state cleanup for this GUI type
}

// In onDisable():
openGUIs.keySet().stream()
    .map(Bukkit::getPlayer)
    .filter(Objects::nonNull)
    .forEach(HumanEntity::closeInventory);
openGUIs.clear();
```

---

## Common click-handler bugs

**Bug: Not cancelling the event**
```java
// WRONG — items can be taken from GUI
@EventHandler
public void onClick(InventoryClickEvent e) {
    if (!(e.getInventory().getHolder() instanceof CoinFlipGUI)) return;
    handleClick(e.getSlot());
    // forgot e.setCancelled(true) → player can steal items
}

// CORRECT
e.setCancelled(true);  // FIRST line after guard check
```

**Bug: Using getSlot() instead of getRawSlot()**
```java
// WRONG — getSlot() returns slot in top inventory only
// If player clicks their own inventory, getSlot() wraps around
int slot = e.getSlot();       // can return wrong slot for bottom inventory clicks

// CORRECT — use getRawSlot() and check bounds
int raw = e.getRawSlot();
if (raw < 0 || raw >= e.getInventory().getSize()) return;  // bottom inventory click
```

**Bug: Not checking click type for double-click**
```java
// A double-click fires TWO InventoryClickEvents
// Protect against double-processing:
if (e.getClick() == ClickType.DOUBLE_CLICK) return;
// OR track last-processed slot per player with a short debounce
```

**Bug: Updating inventory from async thread**
```java
// WRONG — updating GUI from async callback
Bukkit.getScheduler().runTaskAsynchronously(plugin, () -> {
    double balance = economy.getBalance(player);
    inventory.setItem(22, buildBalanceItem(balance));  // ← async Bukkit API!
});

// CORRECT
Bukkit.getScheduler().runTaskAsynchronously(plugin, () -> {
    double balance = economy.getBalance(player);
    Bukkit.getScheduler().runTask(plugin, () -> {
        inventory.setItem(22, buildBalanceItem(balance));  // main thread
    });
});
```

---

## Animation patterns

**Safe animation with self-stopping**
```java
private BukkitTask animationTask;
private int frame = 0;

public void startAnimation(Inventory inv, int totalFrames, Runnable onComplete) {
    animationTask = Bukkit.getScheduler().runTaskTimer(plugin, () -> {
        if (frame >= totalFrames) {
            animationTask.cancel();
            onComplete.run();
            return;
        }
        renderFrame(inv, frame++);
    }, 0L, 4L);   // 4 ticks = 0.2s per frame
}

// Must also cancel in onDisable() and on player disconnect
```

**Bug: Animation continues after player disconnects**
```java
// WRONG — animation references potentially-offline player
private void renderFrame(Player player, int frame) {
    player.sendTitle(...);  // player may have disconnected!
}

// CORRECT — guard every frame
private void renderFrame(UUID playerUUID, int frame) {
    Player player = Bukkit.getPlayer(playerUUID);
    if (player == null || !player.isOnline()) {
        animationTask.cancel();
        return;
    }
    // safe to use player here
}
```

---

## GUI checklist

```
□ All Inventory instances created via InventoryHolder implementation (not raw)
□ Every openInventory() call has corresponding entry in tracking map
□ InventoryCloseEvent handler removes entry from tracking map
□ PlayerQuitEvent handler removes entry from tracking map
□ onDisable() closes all open GUIs and clears map
□ All InventoryClickEvent handlers call e.setCancelled(true) first
□ getRawSlot() used instead of getSlot() to avoid bottom-inventory misrouting
□ Inventory updates (setItem) only called on main thread
□ Animation tasks stored and cancelled on disconnect + onDisable()
□ Animation tasks guard player.isOnline() on every frame tick
```
