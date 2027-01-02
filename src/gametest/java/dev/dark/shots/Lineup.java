package dev.dark.shots;

import dev.dark.extravillager.ActorEntity;
import dev.dark.extravillager.Actors;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.fabricmc.fabric.api.client.gametest.v1.screenshot.TestScreenshotOptions;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntitySpawnReason;

import java.util.List;

/** Puts the agent's kit in the player's hand, and stands the case board up, to check them in game. */
@SuppressWarnings("UnstableApiUsage")
final class Lineup {
    private static final int Y = 200;

    private Lineup() {
    }

    static void shoot(ClientGameTestContext context, TestSingleplayerContext game) {
        run(game, "weather clear", "time set noon", "gamemode spectator @a",
                "tp @a 0.5 " + Y + " 12.5 180 0", "kill @e[type=!player]");
        context.waitTicks(40);
        run(game, "kill @e[type=!player]", "fill -14 " + (Y - 1) + " -10 14 " + (Y - 1) + " 8 smooth_stone");
        // the kit: hold each thing in turn, hotbar in view
        run(game, "gamemode creative @a", "tp @a 0.5 " + Y + " 4.5 180 12");
        List<String> kit = List.of("phone", "camera", "magnifier", "fingerprint_kit", "uv_torch", "notebook");
        for (int i = 0; i < kit.size(); i++) {
            run(game, "item replace entity @a hotbar." + i + " with extravillager:" + kit.get(i));
        }
        for (int i = 0; i < kit.size(); i++) {
            int slot = i;
            context.runOnClient(client -> client.player.getInventory().setSelectedSlot(slot));
            context.waitTicks(20);
            context.runOnClient(client -> client.gui.getChat().clearMessages(false));
            context.takeScreenshot(TestScreenshotOptions.of("line_hold_" + kit.get(i)).withSize(1920, 1080));
        }
        // the board
        run(game, "gamemode spectator @a", "tp @a 0.5 " + (Y - 0.2) + " 3.2 180 8");
        game.getServer().runOnServer(server -> {
            ServerLevel level = server.overworld();
            ActorEntity board = Actors.TYPES.get("ev_board").create(level, EntitySpawnReason.COMMAND);
            board.snapTo(0.5, Y, 0.5, 0, 0);
            board.setYBodyRot(0);
            board.setNoAi(true);
            level.addFreshEntity(board);
        });
        context.runOnClient(client -> client.options.hideGui = true);
        context.waitTicks(30);
        context.takeScreenshot(TestScreenshotOptions.of("line_board").withSize(1920, 1080));
    }

    private static void run(TestSingleplayerContext game, String... commands) {
        for (String command : commands) {
            game.getServer().runCommand(command);
        }
    }
}
