package dev.dark.shots;

import dev.dark.extravillager.ActorEntity;
import dev.dark.extravillager.Actors;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.fabricmc.fabric.api.client.gametest.v1.screenshot.TestScreenshotOptions;
import net.minecraft.world.entity.EntitySpawnReason;


/** Furnishes a hotel room and a reception desk from the new blocks and photographs them. */
@SuppressWarnings("UnstableApiUsage")
final class Lineup {
    private static final int Y = 200;

    private Lineup() {
    }

    static void shoot(ClientGameTestContext context, TestSingleplayerContext game) {
        run(game, "weather clear", "time set noon", "gamemode spectator @a",
                "tp @a 0.5 " + Y + " 12.5 180 0", "kill @e[type=!player]");
        context.waitTicks(40);
        run(game, "kill @e[type=!player]", "fill -14 " + (Y - 1) + " -10 30 " + (Y - 1) + " 8 spruce_planks");

        // the room: three walls, the front left open for the camera
        fill(game, -4, 0, -5, 4, 3, -5, "white_terracotta");
        fill(game, -4, 0, -5, -4, 3, 0, "white_terracotta");
        fill(game, 4, 0, -5, 4, 3, 0, "white_terracotta");
        fill(game, -4, 0, -5, -4, 3, -5, "dark_oak_log");
        fill(game, 4, 0, -5, 4, 3, -5, "dark_oak_log");
        fill(game, -2, 0, -3, 2, 0, -1, "air");
        two(game, "hotel_bed", "facing=east", -2, 0, -2, -3, 0, -2);
        put(game, -3, 0, -4, "extravillager:room_table[facing=south]");
        put(game, -3, 1, -4, "extravillager:table_lamp[facing=south,lit=true]");
        two(game, "wardrobe", "facing=south", -1, 0, -4, -1, 1, -4);
        put(game, 1, 1, -5, "extravillager:hotel_window[facing=south]");
        put(game, 2, 1, -5, "extravillager:hotel_window[facing=south]");
        put(game, 0, 2, -4, "extravillager:wall_clock[facing=south]");
        put(game, 2, 0, -3, "extravillager:room_table[facing=south]");
        put(game, 2, 0, -2, "extravillager:room_chair[facing=north]");
        put(game, 4, 0, -2, "extravillager:hotel_door[facing=east,half=lower,hinge=left]");
        put(game, 4, 1, -2, "extravillager:hotel_door[facing=east,half=upper,hinge=left]");

        // the reception
        fill(game, 16, 0, -5, 24, 3, -5, "white_terracotta");
        fill(game, 16, 0, -5, 16, 3, -5, "dark_oak_log");
        fill(game, 24, 0, -5, 24, 3, -5, "dark_oak_log");
        for (int x = 18; x <= 22; x++) {
            put(game, x, 0, -2, "extravillager:" + (x == 21 ? "reception_desk_bell" : "reception_desk") + "[facing=south]");
        }
        put(game, 19, 1, -4, "extravillager:key_rack[facing=south]");
        put(game, 21, 2, -4, "extravillager:wall_clock[facing=south]");
        put(game, 18, 1, -2, "extravillager:table_lamp[facing=south,lit=true]");
        put(game, 23, 1, -5, "extravillager:hotel_window[facing=south]");
        game.getServer().runOnServer(server -> {
            ActorEntity keeper = Actors.TYPES.get("edith").create(server.overworld(), EntitySpawnReason.COMMAND);
            keeper.snapTo(20.5, Y, -2.5, 0, 0);
            keeper.setYBodyRot(0);
            keeper.setYHeadRot(0);
            keeper.setNoAi(true);
            server.overworld().addFreshEntity(keeper);
        });

        context.runOnClient(client -> {
            client.options.hideGui = true;
            client.options.fov().set(65);
        });
        photo(context, game, "line_room", "0.5 " + (Y + 0.9) + " 1.9 180 20");
        photo(context, game, "line_reception", "20.5 " + (Y + 0.7) + " 2.0 180 12");
        // night, with a ceiling on, so the lamp is the only warm thing
        fill(game, -4, 4, -5, 4, 4, 1, "spruce_planks");
        run(game, "time set midnight");
        photo(context, game, "line_room_night", "0.5 " + (Y + 0.9) + " 1.9 180 20");
    }

    private static void photo(ClientGameTestContext context, TestSingleplayerContext game, String file, String at) {
        run(game, "tp @a " + at);
        context.waitTicks(60);
        context.takeScreenshot(TestScreenshotOptions.of(file).withSize(1920, 1080));
    }

    private static void fill(TestSingleplayerContext game, int x0, int y0, int z0, int x1, int y1, int z1, String block) {
        run(game, "fill " + x0 + " " + (Y + y0) + " " + z0 + " " + x1 + " " + (Y + y1) + " " + z1 + " " + block);
    }

    private static void put(TestSingleplayerContext game, int x, int y, int z, String block) {
        run(game, "setblock " + x + " " + (Y + y) + " " + z + " " + block + " strict");
    }

    private static void two(TestSingleplayerContext game, String name, String facing,
                            int x, int y, int z, int x2, int y2, int z2) {
        put(game, x, y, z, "extravillager:" + name + "[" + facing + ",half=lower]");
        put(game, x2, y2, z2, "extravillager:" + name + "[" + facing + ",half=upper]");
    }

    private static void run(TestSingleplayerContext game, String... commands) {
        for (String command : commands) {
            game.getServer().runCommand(command);
        }
    }
}
