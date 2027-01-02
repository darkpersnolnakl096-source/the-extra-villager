package dev.dark.shots;

import dev.dark.extravillager.client.CutsceneClient;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.fabricmc.fabric.api.client.gametest.v1.screenshot.TestScreenshotOptions;

/**
 * Opens a new world and films the intro in full HD. A picture costs a tick, so one run
 * catches every other tick; a second run, one tick later, catches the ones between.
 */
@SuppressWarnings("UnstableApiUsage")
public class Film implements FabricClientGameTest {
    @Override
    public void runTest(ClientGameTestContext context) {
        // the window itself must be full size, or the black bars and subtitles are drawn for a small one
        context.getInput().resizeWindow(1920, 1080);
        context.runOnClient(client -> client.options.renderDistance().set(8));
        try (TestSingleplayerContext game = context.worldBuilder().create()) {
            // joining a new world starts the story and the intro by itself; let that one finish
            context.waitTicks(1400);
            // filming takes a quarter of an hour, so it is done only when asked for
            if (System.getenv("FILM_INTRO") == null) {
                Lineup.shoot(context, game);
                System.out.println("FILM done");
                return;
            }
            for (int pass = 0; pass < 2; pass++) {
                // both runs must start under the same sky
                game.getServer().runCommand("weather thunder");
                context.waitTicks(200);
                game.getServer().runCommand("execute as @p run village cutscene");
                context.waitTicks(3 + pass);
                int frame = 0;
                while (frame < 700 && context.computeOnClient(c -> c.screen instanceof CutsceneClient.Bars)) {
                    context.takeScreenshot(TestScreenshotOptions
                            .of(String.format("cut_%04d%c", frame++, 'a' + pass)).withSize(1920, 1080));
                    context.waitTicks(1);
                }
                System.out.println("FILM frames " + frame);
                context.waitTicks(40);
            }
            System.out.println("FILM done");
        }
    }
}
