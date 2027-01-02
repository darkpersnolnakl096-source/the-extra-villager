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

/** Stands the models on a bare floor and photographs them moving, to check them in game. */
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

        film(context, game);
    }

    private record Place(String model, String anim, double x, double z, double up, float yaw) {
    }

    /** Every behaviour at once, on stand-in furniture made of slabs, photographed every other tick. */
    private static void film(ClientGameTestContext context, TestSingleplayerContext game) {
        int y = Y;
        run(game,
                // a bed for the sleeper
                "fill -6 " + y + " -2 -5 " + y + " -2 smooth_stone_slab",
                // a seat, and a seat with a table
                "setblock -3 " + y + " -2 oak_slab", "setblock 0 " + y + " -2 oak_slab",
                "setblock -1 " + y + " -2 oak_slab[type=top]",
                // a work table and a chopping log
                "setblock 2 " + y + " -2 oak_slab[type=top]", "setblock 4 " + y + " -2 oak_log",
                "tp @a 0.0 " + (y + 1.9) + " 7.5 180 22");
        context.runOnClient(client -> client.options.fov().set(45));
        List<Place> places = List.of(
                new Place("resident_tom", "sleep", -5.9, -1.5, 0.5, 90),
                new Place("ella", "sit", -2.7, -1.5, 0, 90),
                new Place("peter", "eat", 0.3, -1.5, 0, 90),
                new Place("edith", "work", 3.5, -1.5, 0, 90),
                new Place("resident_george", "chop", 5.6, -1.5, 0, 90),
                new Place("resident_henry", "sneak", -3.6, 1.2, 0, 45),
                new Place("resident_rose", "wash", -1.2, 1.2, 0, 50),
                new Place("resident_martha", "hide", 1.4, 1.2, 0, 40),
                new Place("resident_agnes", "nervous", 3.8, 1.2, 0, 10));
        context.waitTicks(20);
        game.getServer().runOnServer(server -> {
            ServerLevel level = server.overworld();
            for (Place place : places) {
                ActorEntity actor = Actors.TYPES.get(place.model()).create(level, EntitySpawnReason.COMMAND);
                actor.snapTo(place.x(), Y + place.up(), place.z(), place.yaw(), 0);
                actor.setYHeadRot(place.yaw());
                actor.setYBodyRot(place.yaw());
                actor.setNoAi(true);
                actor.setNoGravity(true);
                actor.play(place.anim());
                level.addFreshEntity(actor);
            }
        });
        context.waitTicks(4);
        for (int frame = 0; frame < 70; frame++) {
            context.takeScreenshot(TestScreenshotOptions
                    .of(String.format("anim_%04d", frame)).withSize(1920, 1080));
            context.waitTicks(1);
        }
    }

    private static void run(TestSingleplayerContext game, String... commands) {
        for (String command : commands) {
            game.getServer().runCommand(command);
        }
    }
}
