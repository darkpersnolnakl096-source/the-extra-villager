package dev.dark.shots;

import dev.dark.extravillager.ActorEntity;
import dev.dark.extravillager.Actors;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.fabricmc.fabric.api.client.gametest.v1.screenshot.TestScreenshotOptions;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.player.Player;

import java.util.ArrayList;
import java.util.List;

/** Lays the evidence out on a bare floor and photographs it, to check it in game. */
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
        context.runOnClient(client -> client.options.hideGui = true);

        context.runOnClient(client -> client.options.fov().set(45));
        run(game, "tp @a 0.0 " + (Y + 1.5) + " 2.3 180 55");
        photo(context, game, "line_evidence", List.of(
                "footprint", "blood", "handprint", "fingerprint", "hammer", "knife", "pages", "letter"));
        photo(context, game, "line_evidence2", List.of(
                "diary", "drawing", "toy", "key", "boots", "cloth", "plan"));
    }

    private static void photo(ClientGameTestContext context, TestSingleplayerContext game, String file,
                              List<String> things) {
        game.getServer().runOnServer(server -> {
            ServerLevel level = server.overworld();
            // discard, not kill: a killed one leaves smoke in the next picture
            List<Entity> old = new ArrayList<>();
            level.getAllEntities().forEach(e -> {
                if (!(e instanceof Player)) {
                    old.add(e);
                }
            });
            old.forEach(Entity::discard);
            for (int i = 0; i < things.size(); i++) {
                ActorEntity thing = Actors.TYPES.get("ev_" + things.get(i)).create(level, EntitySpawnReason.COMMAND);
                thing.snapTo((i % 4 - 1.5) * 1.25, Y, (i / 4) * 1.35 - 0.7, 0, 0);
                thing.setYBodyRot(0);
                thing.setNoAi(true);
                level.addFreshEntity(thing);
            }
        });
        context.waitTicks(40);
        context.takeScreenshot(TestScreenshotOptions.of(file).withSize(1920, 1080));
    }

    private static void run(TestSingleplayerContext game, String... commands) {
        for (String command : commands) {
            game.getServer().runCommand(command);
        }
    }
}
