package com.example.coinflip;

import net.milkbowl.vault.economy.Economy;
import net.milkbowl.vault.economy.EconomyResponse;
import org.bukkit.Bukkit;
import org.bukkit.ChatColor;
import org.bukkit.command.Command;
import org.bukkit.command.CommandExecutor;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.Inventory;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitTask;

import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

/**
 * CoinFlipPlugin — Test fixture for minecraft-plugin-reviewer.
 * This file contains EXACTLY 6 planted bugs.
 * A correct pipeline pass should confirm all 6.
 *
 * DO NOT use this in production. For testing only.
 */
public class CoinFlipPlugin extends JavaPlugin implements CommandExecutor, Listener {

    private Economy economy;

    // BUG-1 [PLANTED]: HashMap instead of ConcurrentHashMap for shared state
    // Category: thread-safety | Severity: important
    // Scenario: Two players join simultaneously → ConcurrentModificationException
    private final Map<UUID, Double> activeBets = new HashMap<>();  // ← BUG-1

    // Correct collection for comparison
    private final Map<UUID, Long> cooldowns = new ConcurrentHashMap<>();

    // BUG-2 [PLANTED]: plain int counter modified from scheduler callbacks
    // Category: thread-safety | Severity: important
    // Scenario: Multiple animations run concurrently → count wrong → logic breaks
    private int runningAnimations = 0;  // ← BUG-2 (should be AtomicInteger)

    private BukkitTask cleanupTask;

    @Override
    public void onEnable() {
        // Register economy
        this.economy = getServer().getServicesManager()
            .getRegistration(Economy.class).getProvider();

        getCommand("coinflip").setExecutor(this);
        getServer().getPluginManager().registerEvents(this, this);

        // BUG-3 [PLANTED]: Task created but BukkitTask never stored → cannot cancel in onDisable()
        // Category: state-lifecycle | Severity: nit→important (on busy servers)
        // Scenario: /reload → cleanup task continues running against unloaded plugin
        Bukkit.getScheduler().runTaskTimer(this, this::expireOldBets, 0L, 20L * 60);  // ← BUG-3

        loadConfig();
    }

    @Override
    public void onDisable() {
        // BUG-3 manifests here: cleanupTask is null, nothing to cancel
        if (cleanupTask != null) cleanupTask.cancel();

        // BUG-4 [PLANTED]: In-memory data lost on disable — no save before clear
        // Category: state-lifecycle | Severity: data-loss
        // Scenario: Server /restart → all active bets lost → players lose money permanently
        activeBets.clear();  // ← BUG-4 (should save/refund before clearing)
    }

    @Override
    public boolean onCommand(CommandSender sender, Command cmd, String label, String[] args) {
        if (!(sender instanceof Player player)) return true;
        if (args.length == 0) { player.sendMessage(getUsage()); return true; }

        switch (args[0].toLowerCase()) {
            case "create" -> {
                if (args.length < 2) { player.sendMessage("Usage: /cf create <amount>"); return true; }

                // BUG-5 [PLANTED]: No input validation — negative/NaN/Infinity accepted
                // Category: exploit | Severity: dupe-exploit
                // Scenario: Player types /cf create -500 → economy.withdrawPlayer(-500)
                //           → some economy plugins interpret this as deposit → money dupe
                double amount = Double.parseDouble(args[1]);  // ← BUG-5 (no try-catch, no > 0 check, no max check)
                createBet(player, amount);
            }
            case "join" -> {
                if (args.length < 2) { player.sendMessage("Usage: /cf join <ownerName>"); return true; }
                Player owner = Bukkit.getPlayer(args[1]);
                if (owner == null) { player.sendMessage("Player not found."); return true; }
                joinBet(player, owner.getUniqueId());
            }
        }
        return true;
    }

    private void createBet(Player player, double amount) {
        // BUG-6 [PLANTED]: Vault called synchronously on main thread
        // Category: thread-safety | Severity: blocking
        // Scenario: Vault uses MySQL backend → /cf create → blocks main thread
        //           → server TPS drops → all players experience lag
        boolean hasEnough = economy.has(player, amount);  // ← BUG-6 (sync Vault call on main thread)
        if (!hasEnough) {
            player.sendMessage(ChatColor.RED + "Insufficient funds.");
            return;
        }
        // Note: has() + withdrawPlayer() is also non-atomic (P-07 in logic-conflicts.md)
        // but for this fixture we count it as one finding (BUG-6 covers the main thread issue)
        EconomyResponse r = economy.withdrawPlayer(player, amount);
        if (!r.transactionSuccess()) {
            player.sendMessage(ChatColor.RED + "Transaction failed: " + r.errorMessage);
            return;
        }
        activeBets.put(player.getUniqueId(), amount);
        player.sendMessage(ChatColor.GREEN + "Bet created: $" + amount);
    }

    private void joinBet(Player joiner, UUID ownerUUID) {
        Double betAmount = activeBets.remove(ownerUUID);
        if (betAmount == null) {
            joiner.sendMessage(ChatColor.RED + "No active bet found.");
            return;
        }
        // ... resolve the bet, pay winner
        resolveBet(joiner, ownerUUID, betAmount);
    }

    private void resolveBet(Player joiner, UUID ownerUUID, double amount) {
        // Use BUG-2 counter (incorrectly — not atomic)
        runningAnimations++;
        Bukkit.getScheduler().runTaskLater(this, () -> {
            runningAnimations--;  // not atomic, can go negative
            Player owner = Bukkit.getPlayer(ownerUUID);
            // ... animation and payout
            if (owner != null) owner.sendMessage(ChatColor.GOLD + "Result: ...");
            joiner.sendMessage(ChatColor.GOLD + "Result: ...");
        }, 60L);
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent event) {
        UUID uuid = event.getPlayer().getUniqueId();
        Double refundAmount = activeBets.remove(uuid);
        if (refundAmount != null) {
            economy.depositPlayer(event.getPlayer(), refundAmount);
        }
        cooldowns.remove(uuid);
        // Note: This is actually correct — demonstrating a GOOD pattern
        // The Hunter should see this and NOT flag it
    }

    @EventHandler
    public void onClick(InventoryClickEvent event) {
        if (!(event.getWhoClicked() instanceof Player player)) return;
        Inventory inv = event.getInventory();
        // Simplified — in real plugin would check InventoryHolder type
        event.setCancelled(true);
    }

    private void expireOldBets() {
        // Cleanup logic — would remove stale bets
        activeBets.entrySet().removeIf(entry -> {
            // Example: remove bets older than 5 minutes
            // For test fixture, just a placeholder
            return false;
        });
    }

    private void loadConfig() {
        saveDefaultConfig();
    }

    private String getUsage() {
        return ChatColor.YELLOW + "/coinflip create <amount> | /coinflip join <player>";
    }
}
