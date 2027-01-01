package dev.dark.extravillager.client;

import dev.dark.extravillager.Frame;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;

/** Flies the camera where the server says, with black bars and subtitles. */
public class CutsceneClient implements ClientModInitializer {
    private static Frame latest, shown;
    private static Entity camera;
    private static boolean hudWasHidden;

    @Override
    public void onInitializeClient() {
        ClientPlayNetworking.registerGlobalReceiver(Frame.TYPE, (frame, context) -> {
            if (frame.end()) {
                stop(context.client());
            } else {
                latest = frame;
            }
        });
        ClientTickEvents.END_CLIENT_TICK.register(CutsceneClient::tick);
        ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> client.execute(() -> stop(client)));
    }

    private static void tick(Minecraft client) {
        Frame f = latest;
        if (f == null || client.level == null || client.player == null) {
            return;
        }
        boolean fresh = camera == null;
        if (fresh) {
            camera = EntityType.MARKER.create(client.level, EntitySpawnReason.COMMAND);
            hudWasHidden = client.options.hideGui;
        }
        double x = camera.getX(), y = camera.getY(), z = camera.getZ();
        float yaw = camera.getYRot(), pitch = camera.getXRot();
        camera.setPos(f.x(), f.y(), f.z());
        camera.setYRot(f.yaw());
        camera.setXRot(f.pitch());
        if (fresh || f.cut()) {
            x = f.x();
            y = f.y();
            z = f.z();
            yaw = f.yaw();
            pitch = f.pitch();
        }
        camera.xo = camera.xOld = x;
        camera.yo = camera.yOld = y;
        camera.zo = camera.zOld = z;
        camera.yRotO = f.yaw() - Mth.wrapDegrees(f.yaw() - yaw);
        camera.xRotO = pitch;
        shown = f;
        client.options.hideGui = true;
        client.setCameraEntity(camera);
        if (!(client.screen instanceof Bars)) {
            client.setScreen(new Bars());
        }
    }

    private static void stop(Minecraft client) {
        latest = null;
        shown = null;
        if (camera == null) {
            return;
        }
        camera = null;
        client.options.hideGui = hudWasHidden;
        if (client.player != null) {
            client.setCameraEntity(client.player);
        }
        if (client.screen instanceof Bars) {
            client.setScreen(null);
        }
    }

    public static class Bars extends Screen {
        Bars() {
            super(Component.empty());
        }

        @Override
        public boolean isPauseScreen() {
            return false;
        }

        @Override
        public boolean shouldCloseOnEsc() {
            return false;
        }

        @Override
        public void renderBackground(GuiGraphics g, int mouseX, int mouseY, float partial) {
        }

        @Override
        public void render(GuiGraphics g, int mouseX, int mouseY, float partial) {
            Frame f = shown;
            if (f == null) {
                return;
            }
            if (f.memory()) {
                // an old photograph: warm and dim at the edges
                g.fill(0, 0, width, height, 0x30804818);
                for (int i = 0; i < 10; i++) {
                    int c = (10 - i) * 10 << 24;
                    g.fill(i * 4, 0, i * 4 + 4, height, c);
                    g.fill(width - i * 4 - 4, 0, width - i * 4, height, c);
                }
            }
            if (f.fade() > 0.01F) {
                g.fill(0, 0, width, height, (int) (f.fade() * 255) << 24);
            }
            int bar = height / 9;
            g.fill(0, 0, width, bar, 0xFF000000);
            g.fill(0, height - bar, width, height, 0xFF000000);
            if (!f.subtitle().isEmpty()) {
                g.drawCenteredString(font, f.subtitle(), width / 2, height - bar / 2 - 4, 0xFFE8E2D0);
            }
            if (!f.title().isEmpty()) {
                g.pose().pushMatrix();
                g.pose().translate(width / 2.0F, height / 2.0F - 16);
                g.pose().scale(4, 4);
                g.drawCenteredString(font, f.title(), 0, 0, 0xFFFFFFFF);
                g.pose().popMatrix();
            }
        }
    }
}
