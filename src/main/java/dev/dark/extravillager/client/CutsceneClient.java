package dev.dark.extravillager.client;

import dev.dark.extravillager.ExtraVillagerMod;
import dev.dark.extravillager.Frame;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ParticleStatus;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;

import java.util.ArrayList;
import java.util.List;

/** Flies the camera where the server says, with black bars and subtitles. */
public class CutsceneClient implements ClientModInitializer {
    private static Frame latest, shown;
    private static Entity camera;
    private static boolean hudWasHidden;
    private static ParticleStatus particles;
    private static final List<SoundInstance> playing = new ArrayList<>();
    private static float lens, lensBefore;

    /** the lens of the running shot, or 0 when no cutscene plays */
    public static float fov(float partialTick) {
        return camera == null ? 0 : Mth.lerp(partialTick, lensBefore, lens);
    }

    @Override
    public void onInitializeClient() {
        ActorClient.register();
        ClientPlayNetworking.registerGlobalReceiver(Frame.TYPE, (frame, context) -> {
            if (frame.end()) {
                stop(context.client());
            } else {
                latest = frame;
                sounds(context.client(), frame.cues());
            }
        });
        ClientTickEvents.END_CLIENT_TICK.register(CutsceneClient::tick);
        ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> client.execute(() -> stop(client)));
    }

    private static void sounds(Minecraft client, String cues) {
        for (String cue : cues.split(";")) {
            String[] part = cue.split(" ");
            if (part.length == 3) {
                if (part[0].equals("score")) {
                    client.getMusicManager().stopPlaying();
                }
                SoundInstance sound = SimpleSoundInstance.forUI(SoundEvent.createVariableRangeEvent(
                        ExtraVillagerMod.id(part[0])), Float.parseFloat(part[2]), Float.parseFloat(part[1]));
                playing.add(sound);
                client.getSoundManager().play(sound);
            }
        }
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
            // no rain splashes bursting against the lens
            particles = client.options.particles().get();
            client.options.particles().set(ParticleStatus.MINIMAL);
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
        lensBefore = fresh || f.cut() ? f.fov() : lens;
        lens = f.fov();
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
        playing.forEach(client.getSoundManager()::stop);
        playing.clear();
        client.options.particles().set(particles);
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

        /** a colour wash, dark corners and a little film grain */
        private void grade(GuiGraphics g, int grade) {
            g.fill(0, 0, width, height, grade == 1 ? 0x24A06820 : grade == 2 ? 0x26701408 : 0x20081840);
            int step = Math.max(2, width / 110);
            for (int i = 0; i < 14; i++) {
                int a = (14 - i) * (14 - i) * 150 / 196 << 24;
                g.fill(i * step, 0, (i + 1) * step, height, a);
                g.fill(width - (i + 1) * step, 0, width - i * step, height, a);
            }
            int bar = Math.max(height / 10, (height - (int) (width / 2.35F)) / 2);
            g.fillGradient(0, bar, width, bar + height / 6, 0x90000000, 0);
            g.fillGradient(0, height - bar - height / 6, width, height - bar, 0, 0x90000000);
            java.util.Random grain = new java.util.Random(System.nanoTime() / 50_000_000L);
            for (int i = 0; i < width * height / 900; i++) {
                int x = grain.nextInt(width), y = grain.nextInt(height);
                g.fill(x, y, x + 1, y + 1, grain.nextBoolean() ? 0x18FFFFFF : 0x28000000);
            }
        }

        @Override
        public void render(GuiGraphics g, int mouseX, int mouseY, float partial) {
            Frame f = shown;
            if (f == null) {
                return;
            }
            grade(g, f.grade());
            if (f.fade() > 0.01F) {
                g.fill(0, 0, width, height, (int) (f.fade() * 255) << 24);
            }
            // cinema width
            int bar = Math.max(height / 10, (height - (int) (width / 2.35F)) / 2);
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
