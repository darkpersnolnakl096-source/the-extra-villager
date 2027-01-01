package dev.dark.shots;

import dev.dark.extravillager.client.CutsceneClient;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;

/** Opens a new world, plays the intro and takes a picture every other tick. */
@SuppressWarnings("UnstableApiUsage")
public class Film implements FabricClientGameTest {
    @Override
    public void runTest(ClientGameTestContext context) {
        context.runOnClient(client -> client.options.renderDistance().set(8));
        try (TestSingleplayerContext game = context.worldBuilder().create()) {
            // joining a new world starts the story and the intro by itself; give the village time to draw
            context.waitTicks(200);
            game.getServer().runCommand("execute as @p run village cutscene");
            context.waitTicks(3);
            int frame = 0;
            while (frame < 700 && context.computeOnClient(c -> c.screen instanceof CutsceneClient.Bars)) {
                context.takeScreenshot(String.format("cut_%04d", frame++));
                context.waitTicks(1);
            }
            System.out.println("FILM frames " + frame);
            context.waitTicks(40);
            context.takeScreenshot("after");
            System.out.println("FILM done");
        }
    }
}
