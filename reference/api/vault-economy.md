# Vault Economy Reference

## Core API contract

```java
// Always check has() before withdraw — but see atomicity warning below
boolean economy.has(OfflinePlayer player, double amount)
boolean economy.has(String playerName, double amount)

// Withdraw — ALWAYS check EconomyResponse
EconomyResponse economy.withdrawPlayer(OfflinePlayer player, double amount)
EconomyResponse economy.depositPlayer(OfflinePlayer player, double amount)

// EconomyResponse — always inspect this
response.transactionSuccess()  // was it committed?
response.type                  // EconomyResponse.ResponseType
response.errorMessage          // human-readable if failed
response.amount                // amount transacted
response.balance               // balance after transaction
```

---

## The atomicity problem (most common dupe vector)

Vault does NOT provide atomic check-and-withdraw. The `has()` and `withdrawPlayer()`
calls are two separate operations. Between them, the server state can change.

```java
// EXPLOITABLE — window between has() and withdraw()
if (!economy.has(player, betAmount)) {
    player.sendMessage("Not enough money");
    return;
}
// ← WINDOW: player can receive money here, or another thread can reach this point
EconomyResponse r = economy.withdrawPlayer(player, betAmount);
```

**Two-player simultaneous click attack**:
1. Player A and Player B both click "Join" for the same bet at the same millisecond
2. Both pass `economy.has()` check (both have enough)
3. Both call `economy.withdrawPlayer()` — one succeeds, one may fail or both succeed
4. If the underlying economy plugin lacks its own locking → both withdrawals succeed
5. Winner gets 2× the pot — money created from nothing

**Correct pattern — withdraw first, then check result**:
```java
// CORRECT — commit withdrawal first, check success
Bukkit.getScheduler().runTaskAsynchronously(plugin, () -> {
    EconomyResponse result = economy.withdrawPlayer(player, amount);
    Bukkit.getScheduler().runTask(plugin, () -> {
        if (!result.transactionSuccess()) {
            player.sendMessage(ChatColor.RED + "Payment failed: " + result.errorMessage);
            return;
        }
        // money is committed — proceed safely
        proceedWithAction(player, amount);
    });
});
```

**For high-stakes servers** — add a per-player mutex:
```java
private final Set<UUID> processingJoin = ConcurrentHashMap.newKeySet();

public void handleJoin(Player player, double amount) {
    if (!processingJoin.add(player.getUniqueId())) {
        player.sendMessage("Already processing your join request...");
        return;
    }
    Bukkit.getScheduler().runTaskAsynchronously(plugin, () -> {
        try {
            EconomyResponse r = economy.withdrawPlayer(player, amount);
            Bukkit.getScheduler().runTask(plugin, () -> {
                if (r.transactionSuccess()) proceed(player);
                else fail(player, r.errorMessage);
            });
        } finally {
            processingJoin.remove(player.getUniqueId());
        }
    });
}
```

---

## Input validation — sign & command amounts

```java
// WRONG — no validation, exploitable
double amount = Double.parseDouble(args[0]);
economy.withdrawPlayer(player, amount);

// CORRECT — full defensive parsing
private static final double MIN_BET = 1.0;

private double parseAmount(String input, CommandSender sender, double maxAmount) {
    double amount;
    try {
        amount = Double.parseDouble(input.trim().replace(",", ""));
    } catch (NumberFormatException e) {
        sender.sendMessage(ChatColor.RED + "Invalid amount: " + input);
        return -1;
    }
    if (Double.isNaN(amount) || Double.isInfinite(amount)) {
        sender.sendMessage(ChatColor.RED + "Invalid amount.");
        return -1;
    }
    if (amount < MIN_BET) {
        sender.sendMessage(ChatColor.RED + "Minimum bet: " + MIN_BET);
        return -1;
    }
    if (amount > maxAmount) {
        sender.sendMessage(ChatColor.RED + "Maximum bet: " + maxAmount);
        return -1;
    }
    return amount;
}
```

**Attack inputs to validate against**:
- `-100` → negative withdrawal = account credit on some economy plugins
- `1e308` → Double.MAX_VALUE → silent overflow
- `NaN` → `Double.parseDouble("NaN")` succeeds → undefined economy behavior
- `Infinity` → same issue
- `1,000` → comma as thousands separator → NumberFormatException if not handled

---

## Config reading for economy limits

```yaml
# config.yml
settings:
  maxamount: 1000000.00   # decimal — DO NOT use getLong()
  minamount: 1.0
```

```java
// WRONG — truncates decimal silently
double max = getConfig().getLong("settings.maxamount");   // returns 1000000, drops .00 (harmless here)
// BUT: if maxamount: 999.99
// getLong() returns 999 → player can bet 999.99 when limit is 999.99

// CORRECT
double max = getConfig().getDouble("settings.maxamount", 1_000_000.0);
double min = getConfig().getDouble("settings.minamount", 1.0);
```

**getLong() overflow**: If config value exceeds `Long.MAX_VALUE` (~9.2×10^18),
`getLong()` silently returns 0 or the default. Use `getDouble()` for all monetary values.

---

## Rollback path — bypass validation

```java
// CORRECT — normal add path with validation
public void addBet(CoinFlipBet bet) {
    validateBet(bet);                              // checks limits, duplicates
    activeBets.put(bet.getOwnerUUID(), bet);
    notifyListeners(BetEvent.CREATED, bet);        // any future hooks fire here
}

// WRONG — rollback writes directly, bypasses addBet()
private void rollbackJoin(CoinFlipBet bet) {
    activeBets.put(bet.getOwnerUUID(), bet);       // no validateBet(), no listeners
}

// CORRECT — rollback also uses controlled method
private void rollbackJoin(CoinFlipBet bet) {
    addBetWithoutValidation(bet);  // or addBet(bet) if validation is idempotent
}
```

---

## Persistence — stats and history

```java
// WRONG — in-memory only
private final Map<UUID, PlayerStats> playerStats = new ConcurrentHashMap<>();
// onDisable(): playerStats.clear() → server restart = all stats gone

// CORRECT — FlatFile persistence
@Override
public void onEnable() {
    loadPlayerStats();
    // ...
}

@Override
public void onDisable() {
    savePlayerStats();  // BEFORE clearing
    playerStats.clear();
}

private void savePlayerStats() {
    // Do this async if called mid-runtime, sync is OK in onDisable()
    FileConfiguration data = new YamlConfiguration();
    playerStats.forEach((uuid, stats) -> {
        String path = uuid.toString();
        data.set(path + ".wins",   stats.getWins());
        data.set(path + ".losses", stats.getLosses());
        data.set(path + ".profit", stats.getProfit());
        data.set(path + ".played", stats.getGamesPlayed());
    });
    try {
        data.save(new File(getDataFolder(), "stats.yml"));
    } catch (IOException e) {
        getLogger().severe("Could not save player stats: " + e.getMessage());
    }
}
```

---

## Vault checklist

```
□ has() and withdrawPlayer() are NOT split across a concurrency window
□ EconomyResponse checked after EVERY withdraw and deposit
□ Money operations run on async thread (if Vault backend is DB-backed)
□ Result handed back to main thread for sendMessage / openInventory
□ Player input parsed with try-catch, NaN/Infinite checked, bounds validated
□ config maxamount read with getDouble(), not getLong()
□ Rollback path uses the same validated add method, not direct map.put()
□ Per-player mutex for high-traffic operations that cannot afford race conditions
□ Player stats / bet history persisted to disk — not lost on /restart or /reload
□ No spam: per-player cooldown or active-bet limit enforced before creating
```
