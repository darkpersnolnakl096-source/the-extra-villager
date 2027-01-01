package dev.dark.extravillager;

import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LightningBolt;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.BellBlock;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/**
 * The intro, played out on the server: it moves the actors and tells the client where the camera is.
 * Places are relative to the middle of the square, times are in ticks.
 */
public final class Cutscene {
    public static final int LENGTH = 1140;
    private static final String TAG = "ev_actor";

    /** one unbroken camera move: from a to b, looking from p to q */
    private record Shot(int from, int to, Vec3 a, Vec3 b, Vec3 p, Vec3 q, boolean memory) {
    }

    private record Line(int from, int to, String text) {
    }

    private static Vec3 v(double x, double y, double z) {
        return new Vec3(x, y, z);
    }

    private static final List<Shot> SHOTS = List.of(
            // the agent rides in through the rain
            new Shot(0, 90, v(2.4, 2.2, 35), v(2.2, 2.2, 22), v(0, 1.2, 40), v(0, 1.2, 25), false),
            new Shot(90, 170, v(-1.8, 2.3, 24), v(-1.4, 2.6, 16), v(0, 1.4, 18), v(0, 1.4, 5), false),
            // the village, every door shut
            new Shot(170, 300, v(27, 15, 22), v(6, 17, -26), v(0, 1, 2), v(0, 1, 2), false),
            new Shot(300, 370, v(-7, 1.6, 1), v(-7.5, 1.6, 4), v(-11, 1, 4), v(-11, 1, 4), false),
            // memory: the house on the hill
            new Shot(370, 470, v(9, 11, -33), v(6, 10, -35), v(0, 8, -43), v(0, 8, -43), true),
            new Shot(470, 560, v(-3.5, 9.6, -37), v(-2, 9.2, -38), v(0, 8, -43), v(1, 8, -43), true),
            // the raid
            new Shot(560, 640, v(3.5, 2.4, -1), v(2.4, 2.0, -4), v(0, 1.5, -20), v(0, 1.3, -10), true),
            new Shot(640, 740, v(4, 2.6, 5), v(2.4, 2.4, 3), v(0, 2, 0), v(0, 2, 0), true),
            new Shot(740, 830, v(-6, 2.2, 10), v(-6, 2.2, -2), v(-10, 1, 4), v(-10, 1, -8), true),
            new Shot(830, 910, v(-5, 1.6, 4), v(-8, 1.6, 4), v(-11, 1.2, 4), v(-11, 1.2, 4), true),
            // today
            new Shot(950, 1060, v(0, 3.4, 13), v(0, 2.6, 8), v(0, 1.4, -3), v(0, 1.4, -3), false),
            new Shot(1060, LENGTH, v(2.6, 2.0, -0.5), v(-2.6, 2.0, -0.5), v(0, 1.5, -4), v(0, 1.5, -4), false));

    private static final List<Line> LINES = List.of(
            new Line(20, 100, "Case 47."),
            new Line(100, 170, "A village that stopped answering."),
            new Line(190, 290, "Six people live here. Not one of them asked for help."),
            new Line(380, 470, "Years ago, a builder was making a house on the hill."),
            new Line(470, 550, "For his wife. For Lily. For Noah."),
            new Line(570, 640, "Then the raiders came."),
            new Line(650, 730, "He ran to ring the bell."),
            new Line(745, 830, "His family knocked on every door."),
            new Line(845, 905, "Nobody opened."),
            new Line(970, 1050, "One of them knows what happened next."),
            new Line(1060, 1130, "Six villagers. One of them should not be here."));

    private static ServerPlayer viewer;
    private static BlockPos o;
    private static int t;
    private static UUID cart, agent, arthur, clara, lily, noah;
    private static final List<UUID> raiders = new ArrayList<>();
    private static List<UUID> residents;

    private Cutscene() {
    }

    public static void register() {
        PayloadTypeRegistry.playS2C().register(Frame.TYPE, Frame.CODEC);
        ServerTickEvents.END_SERVER_TICK.register(Cutscene::tick);
        ServerLifecycleEvents.SERVER_STOPPING.register(server -> viewer = null);
    }

    public static boolean playing() {
        return viewer != null;
    }

    public static void play(ServerPlayer player, BlockPos origin, List<UUID> six) {
        ServerLevel level = (ServerLevel) player.level();
        if (playing()) {
            finish(level);
        }
        viewer = player;
        o = origin;
        t = 0;
        residents = six;
        player.setInvulnerable(true);
        for (Entity e : com.google.common.collect.Lists.newArrayList(level.getAllEntities())) {
            if (e.getTags().contains(TAG)) {
                e.discard();
            }
        }
        command(level, "time set " + (day(level) + 12600));
        command(level, "weather thunder");
        for (int z = 20; z <= 44; z++) {
            level.setBlock(o.offset(0, 0, z), Blocks.RAIL.defaultBlockState(), 2);
        }
        cart = spawn(level, EntityType.MINECART, v(0, 0.1, 44), false);
        command(level, String.format("summon minecraft:mannequin %d %d %d {Tags:[\"%s\",\"ev_agent\"],"
                + "hide_description:true,equipment:{chest:{id:\"minecraft:leather_chestplate\",components:"
                + "{\"minecraft:dyed_color\":1450302}},legs:{id:\"minecraft:leather_leggings\",components:"
                + "{\"minecraft:dyed_color\":1450302}},feet:{id:\"minecraft:leather_boots\",components:"
                + "{\"minecraft:dyed_color\":657930}},mainhand:{id:\"minecraft:lantern\"}}}",
                o.getX(), o.getY(), o.getZ() + 44, TAG));
        agent = null;
        for (Entity e : level.getAllEntities()) {
            if (e.getTags().contains("ev_agent") && e.isAlive()) {
                agent = e.getUUID();
            }
        }
        for (int i = 0; i < residents.size(); i++) {
            Entity r = level.getEntity(residents.get(i));
            if (r instanceof Mob m) {
                m.setNoAi(true);
                m.setCustomNameVisible(false);
                place(level, residents.get(i), v(Village.HOUSES[i][0], 0.1, Village.HOUSES[i][1]), 0);
            }
        }
    }

    private static long day(ServerLevel level) {
        return level.getDayTime() - level.getDayTime() % 24000;
    }

    private static void command(ServerLevel level, String command) {
        MinecraftServer server = level.getServer();
        server.getCommands().performPrefixedCommand(server.createCommandSourceStack().withSuppressedOutput(), command);
    }

    private static UUID spawn(ServerLevel level, EntityType<?> type, Vec3 at, boolean baby) {
        Entity e = type.create(level, EntitySpawnReason.COMMAND);
        e.snapTo(o.getX() + 0.5 + at.x, o.getY() + at.y, o.getZ() + 0.5 + at.z, 0, 0);
        e.addTag(TAG);
        e.setSilent(true);
        if (e instanceof Mob m) {
            m.setNoAi(true);
            m.setPersistenceRequired();
            m.setBaby(baby);
        }
        level.addFreshEntity(e);
        return e.getUUID();
    }

    private static void place(ServerLevel level, UUID who, Vec3 at, float yaw) {
        Entity e = who == null ? null : level.getEntity(who);
        if (e == null) {
            return;
        }
        e.snapTo(o.getX() + 0.5 + at.x, o.getY() + at.y, o.getZ() + 0.5 + at.z, yaw, 0);
        e.setYHeadRot(yaw);
        e.setYBodyRot(yaw);
    }

    private static float facing(Vec3 from, Vec3 to) {
        return (float) Math.toDegrees(Math.atan2(-(to.x - from.x), to.z - from.z));
    }

    /** an actor walking from a to b between two times, then standing */
    private static void walk(ServerLevel level, UUID who, Vec3 a, Vec3 b, int from, int to) {
        if (t >= from) {
            double k = Math.min(1, (t - from) / (double) (to - from));
            place(level, who, a.lerp(b, k), facing(a, b));
        }
    }

    private static void sound(ServerLevel level, Vec3 at, SoundEvent s, float volume, float pitch) {
        level.playSound(null, o.getX() + at.x, o.getY() + at.y, o.getZ() + at.z, s, SoundSource.MASTER, volume, pitch);
    }

    private static void lightning(ServerLevel level, Vec3 at) {
        LightningBolt bolt = EntityType.LIGHTNING_BOLT.create(level, EntitySpawnReason.EVENT);
        bolt.snapTo(o.getX() + at.x, o.getY() + at.y, o.getZ() + at.z, 0, 0);
        bolt.setVisualOnly(true);
        level.addFreshEntity(bolt);
    }

    private static void act(ServerLevel level) {
        // the ride in, and the walk from the end of the line
        // the agent's entity can take a tick or two to exist
        if (agent == null) {
            for (Entity e : level.getAllEntities()) {
                if (e.getTags().contains("ev_agent") && e.isAlive()) {
                    agent = e.getUUID();
                }
            }
        }
        if (t < 120) {
            Vec3 at = v(0, 0.1, 44 - 24 * Math.min(1, t / 110.0));
            place(level, cart, at, 180);
            place(level, agent, at.add(0, 0.2, 0), 180);
        }
        walk(level, agent, v(0, 0, 20), v(0, 0, 9), 120, 200);
        if (t == 60 || t == 150 || t == 590) {
            lightning(level, v(t == 590 ? 10 : -20, t == 590 ? 7 : 0, t == 590 ? -36 : 30));
        }
        if (t == 180 || t == 240 || t == 310) {
            sound(level, v(0, 2, 0), SoundEvents.BELL_BLOCK, 4, 0.5F);
        }
        if (t == 170) {
            command(level, "time set " + (day(level) + 12400));
            command(level, "weather clear");
            place(level, agent, v(0, -30, 0), 0);
        }
        // the memory
        if (t == 360) {
            command(level, "time set " + (day(level) + 6000));
            arthur = spawn(level, EntityType.VILLAGER, v(0, 7, -43), false);
            clara = spawn(level, EntityType.VILLAGER, v(2.5, 7, -41), false);
            lily = spawn(level, EntityType.VILLAGER, v(-2, 7, -40), true);
            noah = spawn(level, EntityType.VILLAGER, v(2, 7, -39.4), true);
            place(level, arthur, v(0, 7, -43.5), 180);
            place(level, clara, v(2.5, 7, -41), 150);
        }
        if (t > 380 && t < 560 && t % 24 == 0) {
            // he builds the back wall, one plank at a time
            int n = (t - 380) / 24;
            BlockPos p = o.offset(-3 + n % 7, 9 + n / 7, -46);
            level.setBlock(p, Blocks.OAK_PLANKS.defaultBlockState(), 2);
            sound(level, v(0, 7, -44), SoundEvents.WOOD_PLACE, 2, 0.9F);
        }
        if (t >= 380 && t < 560) {
            Vec3 a = v(Math.sin(t * 0.06) * 2.5, 7, -40.5 + Math.cos(t * 0.06) * 1.2);
            place(level, lily, a, (float) Math.toDegrees(-t * 0.06) + 90);
            Vec3 b = v(-Math.sin(t * 0.06) * 2.5, 7, -40.5 - Math.cos(t * 0.06) * 1.2);
            place(level, noah, b, (float) Math.toDegrees(-t * 0.06) - 90);
        }
        // the raid
        if (t == 560) {
            command(level, "time set " + (day(level) + 12300));
            command(level, "weather thunder");
            for (int i = 0; i < 7; i++) {
                raiders.add(spawn(level, i % 3 == 0 ? EntityType.VINDICATOR : EntityType.PILLAGER,
                        v(-3 + i, 0, -22 - (i % 3) * 2), false));
            }
            sound(level, v(0, 7, -30), SoundEvents.RAID_HORN.value(), 16, 1);
        }
        if (t >= 560 && t < 930) {
            for (int i = 0; i < raiders.size(); i++) {
                walk(level, raiders.get(i), v(-3 + i, 0, -21 - (i % 3) * 2),
                        v(-5 + i * 1.7, 0, -6 - (i % 2) * 2), 560 + i * 4, 780);
                // a ringing bell lights raiders up through walls, which spoils the picture
                if (level.getEntity(raiders.get(i)) instanceof Mob m) {
                    m.removeAllEffects();
                }
            }
        }
        walk(level, arthur, v(1.6, 0, -14), v(1.6, 0, 0.6), 570, 660);
        if (t >= 660 && t < 930) {
            place(level, arthur, v(1.6, 0, 0.6), facing(v(1.6, 0, 0.6), v(0, 0, 0)));
            if (t >= 665 && t < 760 && (t - 665) % 18 == 0) {
                ((BellBlock) Blocks.BELL).attemptToRing(level, o.offset(Village.BELL), Direction.NORTH);
            }
        }
        walk(level, clara, v(-2, 0, -2), v(-10, 0, -8), 700, 760);
        walk(level, lily, v(-1, 0, -3), v(-9, 0, -7), 705, 765);
        walk(level, noah, v(-1.5, 0, -1), v(-9.5, 0, -9), 710, 770);
        walk(level, clara, v(-10, 0, -8), v(-10, 0, 4), 770, 830);
        walk(level, lily, v(-9, 0, -7), v(-10, 0, 5), 775, 835);
        walk(level, noah, v(-9.5, 0, -9), v(-10, 0, 3), 780, 840);
        if (t >= 840 && t < 930) {
            place(level, clara, v(-10.2, 0, 4), 90);
            place(level, lily, v(-10.0, 0, 5), 100);
            place(level, noah, v(-10.0, 0, 3), 80);
        }
        if (t == 762 || t == 772 || t == 845 || t == 856 || t == 867) {
            sound(level, v(-11, 1, t < 800 ? -8 : 4), SoundEvents.ZOMBIE_ATTACK_WOODEN_DOOR, 2, 0.8F);
        }
        // today
        if (t == 930) {
            command(level, "time set " + (day(level) + 1000));
            command(level, "weather clear");
            for (UUID id : new UUID[]{arthur, clara, lily, noah, cart}) {
                Entity e = level.getEntity(id);
                if (e != null) {
                    e.discard();
                }
            }
            raiders.forEach(id -> {
                Entity e = level.getEntity(id);
                if (e != null) {
                    e.discard();
                }
            });
            raiders.clear();
            place(level, agent, v(0, 0, 4), 180);
            for (int i = 0; i < residents.size(); i++) {
                Vec3 at = v((i - 2.5) * 1.5, 0, -4 - (2.5 - Math.abs(i - 2.5)) * -0.5);
                place(level, residents.get(i), at, facing(at, v(0, 0, 4)));
            }
        }
        if (t == 1060) {
            sound(level, v(0, 2, 0), SoundEvents.BELL_BLOCK, 6, 0.5F);
        }
    }

    private static void tick(MinecraftServer server) {
        if (viewer == null) {
            return;
        }
        ServerLevel level = (ServerLevel) viewer.level();
        if (viewer.hasDisconnected() || viewer.isRemoved()) {
            finish(level);
            return;
        }
        act(level);
        Shot shot = SHOTS.get(0);
        for (Shot s : SHOTS) {
            if (t >= s.from) {
                shot = s;
            }
        }
        double k = Math.min(1, (t - shot.from) / (double) (shot.to - shot.from));
        k = k * k * (3 - 2 * k) * 0.6 + k * 0.4;
        Vec3 eye = shot.a.lerp(shot.b, k), look = shot.p.lerp(shot.q, k), d = look.subtract(eye);
        float yaw = (float) Math.toDegrees(Math.atan2(-d.x, d.z));
        float pitch = (float) -Math.toDegrees(Math.atan2(d.y, Math.hypot(d.x, d.z)));
        String text = "";
        for (Line line : LINES) {
            if (t >= line.from && t < line.to) {
                text = line.text;
            }
        }
        // fades: in at the start, to black and back between then and now, out at the end
        float fade = Math.max(0, 1 - t / 30.0F);
        if (t >= 890 && t < 980) {
            fade = t < 915 ? (t - 890) / 25.0F : t < 950 ? 1 : 1 - (t - 950) / 30.0F;
        }
        if (t > LENGTH - 20) {
            fade = (t - (LENGTH - 20)) / 20.0F;
        }
        String title = t >= 1100 ? "Day 1" : "";
        ServerPlayNetworking.send(viewer, new Frame(o.getX() + 0.5 + eye.x, o.getY() + eye.y, o.getZ() + 0.5 + eye.z,
                yaw, pitch, text, title, Math.min(1, Math.max(0, fade)), shot.memory, t == shot.from, false));
        if (++t >= LENGTH) {
            finish(level);
        }
    }

    /** clear the stage and hand the game back */
    public static void finish(ServerLevel level) {
        ServerPlayer player = viewer;
        viewer = null;
        for (Entity e : List.copyOf(com.google.common.collect.Lists.newArrayList(level.getAllEntities()))) {
            if (e.getTags().contains(TAG)) {
                e.discard();
            }
        }
        for (UUID id : new UUID[]{arthur, clara, lily, noah}) {
            Entity e = id == null ? null : level.getEntity(id);
            if (e != null) {
                e.discard();
            }
        }
        raiders.clear();
        command(level, "time set " + (day(level) + 1000));
        command(level, "weather clear");
        for (int i = 0; i < residents.size(); i++) {
            Entity r = level.getEntity(residents.get(i));
            if (r instanceof Mob m) {
                BlockPos step = Village.doorstep(i);
                place(level, residents.get(i), v(step.getX(), 0, step.getZ()), 0);
                m.setNoAi(false);
                m.setCustomNameVisible(true);
            }
        }
        if (player != null && !player.hasDisconnected()) {
            player.setInvulnerable(false);
            player.teleportTo(o.getX() + 0.5, o.getY(), o.getZ() + 4.5);
            ServerPlayNetworking.send(player, new Frame(0, 0, 0, 0, 0, "", "", 0, false, false, true));
        }
    }
}
