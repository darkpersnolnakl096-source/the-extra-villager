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

/** Stands the new models in rows on a bare floor and photographs them, to check their size in game. */
@SuppressWarnings("UnstableApiUsage")
final class Lineup {
    private record Pose(String model, String anim) {
    }

    private static final int Y = 200;

    private Lineup() {
    }

    static void shoot(ClientGameTestContext context, TestSingleplayerContext game) {
        run(game, "weather clear", "time set noon", "gamemode spectator @a",
                "tp @a 0.5 " + Y + " 12.5 180 0", "kill @e[type=!player]");
        context.waitTicks(40);
        run(game, "fill -12 " + (Y - 1) + " -8 12 " + (Y - 1) + " 8 smooth_stone",
                // a column two blocks tall, to measure people against
                "fill -8 " + Y + " 0 -8 " + (Y + 1) + " 0 red_wool");
        context.runOnClient(client -> client.options.hideGui = true);

        photo(context, game, "line_people", 4.6, 12, List.of(
                new Pose("agent", ""), new Pose("resident_tom", ""), new Pose("arthur", ""),
                new Pose("edith", ""), new Pose("ella", ""), new Pose("peter", ""), new Pose("ivy", "")));
        photo(context, game, "line_killer", 3.8, 12, List.of(
                new Pose("arthur", ""), new Pose("killer", "lurk"), new Pose("killer", "hunt"),
                new Pose("killer_shadow", "lurk")));
        photo(context, game, "line_bodies", 3.6, 26, List.of(
                new Pose("body_tom", "dead_back"), new Pose("body_martha", "dead_front"),
                new Pose("body_george", "dead_slump")));
        photo(context, game, "line_bodies2", 3.6, 26, List.of(
                new Pose("body_rose", "dead_back"), new Pose("body_henry", "dead_slump"),
                new Pose("body_agnes", "dead_front")));
    }

    private static void photo(ClientGameTestContext context, TestSingleplayerContext game, String file,
                              double back, int pitch, List<Pose> poses) {
        run(game, "tp @a 0.5 " + (Y + 0.4) + " " + (back + 0.5) + " 180 " + pitch);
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
            List<ActorEntity> row = new ArrayList<>();
            for (int i = 0; i < poses.size(); i++) {
                Pose pose = poses.get(i);
                ActorEntity actor = Actors.TYPES.get(pose.model()).create(level, EntitySpawnReason.COMMAND);
                double spacing = pose.anim().startsWith("dead") ? 2.6 : 1.3;
                actor.snapTo(0.5 + (i - (poses.size() - 1) / 2.0) * spacing, Y, 0.5, 0, 0);
                actor.setYHeadRot(0);
                actor.setYBodyRot(0);
                actor.setNoAi(true);
                actor.play(pose.anim());
                level.addFreshEntity(actor);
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
