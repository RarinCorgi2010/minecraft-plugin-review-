# Config & plugin.yml Alignment Checklist

## Step 1 — Map every config.yml key to code

For each key in config.yml, find the corresponding `getConfig().get*()` call in Java.

| Config key | Expected code call | What to check |
|---|---|---|
| `settings.max-amount` | `getConfig().getDouble("settings.max-amount", ...)` | exact string match including hyphens |
| `settings.maxAmount` | `getConfig().getDouble("settings.maxAmount", ...)` | camelCase vs kebab-case mismatch |
| `animation.speed.ticks` | `getConfig().getInt("animation.speed.ticks", ...)` | nested path separator |

**Red flags**:
- Key in config → no `getConfig()` call anywhere → dead config key
- `getConfig()` call → no matching key in config → runtime returns default silently
- Near-match typo: `"settings.maxamount"` vs `"settings.max-amount"`

---

## Step 2 — Verify type correctness

```yaml
# config.yml
settings:
  max-amount: 1000000.50   # decimal
  min-amount: 1.0          # decimal
  max-bets: 5              # integer
  plugin-enabled: true     # boolean
  prefix: "&6[CoinFlip] "  # string
```

| YAML value type | Correct Java call | Wrong call (silent fail) |
|---|---|---|
| Decimal `1000.50` | `getDouble("key", default)` | `getLong("key")` → truncates |
| Large integer `1e17` | `getDouble("key", default)` | `getLong("key")` → overflow if > Long.MAX_VALUE |
| Integer `5` | `getInt("key", default)` | `getString("key")` → parses as "5" |
| Boolean `true` | `getBoolean("key", default)` | `getString("key")` → "true" |
| String with colors | `getConfig().getString("key", default)` + `ChatColor.translateAlternateColorCodes('&', val)` | raw string without color translation |

---

## Step 3 — Default value audit

Every `getConfig().get*()` call should have a fallback:

```java
// WRONG — no default, returns null/0 if key missing
String prefix = getConfig().getString("messages.prefix");
double max = getConfig().getDouble("settings.max-amount");

// CORRECT — always provide a sane default
String prefix = getConfig().getString("messages.prefix", "&6[Plugin] &r");
double max = getConfig().getDouble("settings.max-amount", 1_000_000.0);
int maxBets = getConfig().getInt("settings.max-bets", 5);
boolean enabled = getConfig().getBoolean("settings.enabled", true);
```

---

## Step 4 — Ignored / legacy key audit

Search code for these patterns — every hit is a potential misleading config:

```
"ignored"
"legacy"
"kept for backward compat"
"backward compatibility"
"deprecated"
"not used"
"reserved"
```

Each should either:
- Be REMOVED from config.yml (admin stops seeing it)
- OR be FIXED in code to actually read and use it

---

## Step 5 — plugin.yml audit

```yaml
# plugin.yml
name: CoinFlip
main: com.example.CoinFlipPlugin
version: 1.2.0
api-version: '1.20'
folia-supported: false   # set true only if Folia-compatible

commands:
  coinflip:
    description: Coin flip betting
    usage: /coinflip <amount>
    permission: coinflip.use

permissions:
  coinflip.use:
    description: Allows using the coin flip command
    default: true
  coinflip.admin:
    description: Admin access
    default: op
```

**Checks**:
```
□ name: matches plugin directory and class name convention
□ main: fully-qualified class that extends JavaPlugin
□ api-version: present and set to minimum version the plugin actually needs
   (omitting it triggers legacy-mode warning on 1.13+)
□ folia-supported: only true if plugin uses RegionScheduler / EntityScheduler

COMMANDS:
□ Every key under commands: has getCommand("name").setExecutor(...) in onEnable()
□ No command in plugin.yml is missing from the code (orphaned)
□ No command registered in code is missing from plugin.yml (unregistered)
□ usage: strings match the actual syntax — check args[] indexing in code

PERMISSIONS:
□ Every permission node in permissions: is referenced in code as hasPermission("node")
□ Every hasPermission("node") call has a matching entry in permissions:
□ default: op for admin-only permissions
□ default: true for general-use permissions (not op — if admin wants to restrict, they negate)
```

---

## Step 6 — Reload safety

If the plugin supports `/reload` or PlugMan:

```java
// WRONG — config values cached at startup, stale after reload
private double maxAmount;  // set in onEnable() from config

@Override
public void onEnable() {
    maxAmount = getConfig().getDouble("settings.max-amount", 1_000_000.0);
    // maxAmount is now stale after /reload if not re-read
}

// CORRECT — read from config on demand, or re-read after config.reload()
public double getMaxAmount() {
    return getConfig().getDouble("settings.max-amount", 1_000_000.0);
}

// OR — explicit reload method
public void reloadConfiguration() {
    reloadConfig();
    maxAmount = getConfig().getDouble("settings.max-amount", 1_000_000.0);
    minAmount = getConfig().getDouble("settings.min-amount", 1.0);
    // ... all cached values refreshed
}
```

---

## Step 7 — messages.yml / locale

```
□ Every messages.yml key referenced in Java exists in the file
□ Missing key → NPE when player triggers that code path
□ Placeholder format is consistent: {player}, %player%, <player> — pick ONE
□ Color codes translated: ChatColor.translateAlternateColorCodes('&', message)
□ No hardcoded player-facing strings in Java when messages.yml is present
□ MiniMessage (Paper): use MiniMessage.miniMessage().deserialize(msg) for adventure components
```
