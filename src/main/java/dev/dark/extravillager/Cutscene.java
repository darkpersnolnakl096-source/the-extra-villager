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
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LightningBolt;
import net.minecraft.world.level.block.BellBlock;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LightBlock;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * The intro, directed on the server: it places the actors, names their animations and
 * tells the client where the camera is. Places are relative to the middle of the square,
 * times are in ticks, yaw 0 faces south (+z) and 180 faces north.
 */
public final class Cutscene {
    public static final int LENGTH = 1220;
    private static final String TAG = "ev_actor";
    private static final int NIGHT = 0, MEMORY = 1, RAID = 2;

    /** one unbroken camera move: from a to b, looking from p to q, through a lens of f to g degrees */
    private record Shot(int from, int to, Vec3 a, Vec3 b, Vec3 p, Vec3 q, float f, float g, int grade, float shake) {
    }

    private record Line(int from, int to, String text) {
    }

    private static Vec3 v(double x, double y, double z) {
        return new Vec3(x, y, z);
    }

    private static final List<Shot> SHOTS = List.of(
            // boots on a wet road
            new Shot(0, 95, v(1.25, 0.3, 29.2), v(1.15, 0.33, 28.9), v(0, 0.5, 31.2), v(0, 0.45, 30.6), 46, 40, NIGHT, 0.3F),
            // the whole man, from low down
            new Shot(95, 160, v(-1.3, 0.9, 24.6), v(-1.1, 1.0, 24.9), v(0, 1.35, 29.6), v(0, 1.4, 28.4), 48, 44, NIGHT, 0.35F),
            // over his shoulder, into the village
            new Shot(160, 270, v(0.9, 2.15, 27.6), v(0.8, 2.25, 22.4), v(0, 1.5, 16), v(0, 1.7, 8), 55, 50, NIGHT, 0.5F),
            // his face, as he lifts the light
            new Shot(270, 370, v(-1.0, 1.7, 11.2), v(-0.55, 1.75, 11.9), v(0, 1.7, 14), v(0, 1.75, 14), 34, 28, NIGHT, 0.25F),
            // the village, every door shut
            new Shot(370, 480, v(6, 17, 30), v(1.5, 13, 15), v(0, 1, 2), v(0, 1.5, -4), 66, 58, NIGHT, 0.1F),
            // memory: the house on the hill
            new Shot(480, 570, v(3.5, 9.1, -40.4), v(2.8, 8.8, -40.6), v(-0.6, 7.9, -42.8), v(-0.4, 8.0, -43.0), 70, 62, MEMORY, 0.2F),
            // he stops to watch them
            new Shot(570, 640, v(1.0, 8.9, -40.9), v(0.6, 8.85, -41.5), v(0, 8.7, -43.5), v(0, 8.7, -43.5), 36, 30, MEMORY, 0.15F),
            // torches on the north road
            new Shot(640, 730, v(1.9, 0.6, -5), v(1.6, 0.9, -7), v(-0.3, 1.4, -17), v(0, 1.4, -12), 52, 40, RAID, 0.8F),
            // he runs
            new Shot(730, 790, v(1.0, 0.8, 4.0), v(-1.9, 1.2, 0.2), v(5.4, 1.2, 6.4), v(0.4, 1.3, 1.2), 60, 52, RAID, 1.6F),
            // the bell: the man, the rope in his hands and the bell above, all at one distance
            new Shot(790, 842, v(2.7, 1.15, 1.9), v(2.4, 1.2, 1.5), v(0, 1.5, 0.2), v(0, 1.55, 0.2), 50, 46, RAID, 0.5F),
            // his face as he hauls
            new Shot(842, 880, v(1.25, 1.0, -1.35), v(1.05, 1.05, -1.15), v(0, 1.55, 0.3), v(0, 1.6, 0.3), 48, 42, RAID, 0.7F),
            // knocking
            new Shot(880, 960, v(-7.7, 1.8, 2.9), v(-8.4, 1.7, 3.15), v(-10.8, 1.2, 3.95), v(-10.8, 1.2, 4.0), 48, 42, RAID, 0.9F),
            // nobody
            new Shot(960, 1030, v(-5.5, 1.6, 7.5), v(-1.5, 3.2, 11), v(-10, 1.2, 3), v(-10, 1.2, 1), 50, 56, RAID, 0.3F),
            // today
            new Shot(1050, 1140, v(1.5, 2.3, 13.2), v(0.9, 2.05, 11.6), v(0, 1.35, 4.5), v(0, 1.45, 4.5), 52, 46, NIGHT, 0.3F),
            new Shot(1140, LENGTH, v(3.4, 1.7, 8.0), v(-3.4, 1.7, 8.0), v(2.4, 1.55, 4.8), v(-2.4, 1.55, 4.8), 40, 40, NIGHT, 0.2F));

    private static final List<Line> LINES = List.of(
            new Line(15, 80, "Case 47."),
            new Line(90, 160, "A village that stopped answering."),
            new Line(180, 265, "Six people live here."),
            new Line(285, 365, "Not one of them asked for help."),
            new Line(490, 565, "Years ago, a builder made a house on the hill."),
            new Line(575, 635, "For Clara. For Lily. For Noah."),
            new Line(655, 725, "Then the raiders came."),
            new Line(800, 875, "He ran to ring the bell."),
            new Line(890, 955, "His family knocked on every door."),
            new Line(985, 1030, "Nobody opened."),
            new Line(1065, 1135, "One of them knows what happened next."),
            new Line(1145, 1200, "Six villagers. One of them should not be here."));

    private static ServerPlayer viewer;
    private static BlockPos o;
    private static int t;
    private static final Map<String, UUID> cast = new HashMap<>();
    /** the unseen lamps lit for the camera, by what they light */
    private static final Map<String, BlockPos> lamps = new HashMap<>();
    private static List<UUID> residents;
    private static final StringBuilder cues = new StringBuilder();

    private Cutscene() {
    }

    public static void register() {
        PayloadTypeRegistry.playS2C().register(Frame.TYPE, Frame.CODEC);
        ServerTickEvents.END_SERVER_TICK.register(Cutscene::tick);
        ServerLifecycleEvents.SERVER_STOPPING.register(server -> {
            if (viewer != null) {
                finish((ServerLevel) viewer.level());
            }
        });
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
        sweep(level);
        command(level, "time set " + (day(level) + 13600));
        command(level, "weather thunder");
        // the residents wait indoors until today
        for (int i = 0; i < residents.size(); i++) {
            if (level.getEntity(residents.get(i)) instanceof ActorEntity r) {
                r.setNoAi(true);
                r.setCustomNameVisible(false);
                r.setInvisible(true);
                place(r, v(Village.HOUSES[i][0], 0.1, Village.HOUSES[i][1]), 0);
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

    private static void place(Entity e, Vec3 at, float yaw) {
        e.snapTo(o.getX() + 0.5 + at.x, o.getY() + at.y, o.getZ() + 0.5 + at.z, yaw, 0);
        e.setYHeadRot(yaw);
        e.setYBodyRot(yaw);
    }

    private static ActorEntity actor(ServerLevel level, String who) {
        UUID id = cast.get(who);
        return id != null && level.getEntity(id) instanceof ActorEntity a ? a : null;
    }

    private static void enter(ServerLevel level, String who, String model, Vec3 at, float yaw, String anim) {
        ActorEntity a = Actors.TYPES.get(model).create(level, EntitySpawnReason.COMMAND);
        place(a, at, yaw);
        a.addTag(TAG);
        a.setSilent(true);
        a.setNoAi(true);
        a.setInvulnerable(true);
        a.play(anim);
        level.addFreshEntity(a);
        cast.put(who, a.getUUID());
    }

    private static void leave(ServerLevel level, String... who) {
        for (String name : who) {
            ActorEntity a = actor(level, name);
            if (a != null) {
                a.discard();
            }
            cast.remove(name);
        }
    }

    private static float facing(Vec3 from, Vec3 to) {
        return (float) Math.toDegrees(Math.atan2(-(to.x - from.x), to.z - from.z));
    }

    /** walks (or runs) from a to b between two times, then holds the second animation */
    private static void move(ServerLevel level, String who, Vec3 a, Vec3 b, int from, int to, String going, String then) {
        ActorEntity e = actor(level, who);
        if (e == null || t < from || t > to) {
            return;
        }
        place(e, a.lerp(b, (t - from) / (double) (to - from)), facing(a, b));
        if (t == from) {
            e.play(going);
        }
        if (t == to) {
            e.play(then);
        }
    }

    private static void turn(ServerLevel level, String who, Vec3 at, float yaw, String anim) {
        ActorEntity e = actor(level, who);
        if (e != null) {
            place(e, at, yaw);
            e.play(anim);
        }
    }

    private static void lamp(ServerLevel level, String name, Vec3 at, int brightness) {
        BlockPos p = BlockPos.containing(o.getX() + 0.5 + at.x, o.getY() + at.y, o.getZ() + 0.5 + at.z);
        BlockPos old = lamps.get(name);
        if (p.equals(old)) {
            return;
        }
        if (level.getBlockState(p).isAir()) {
            level.setBlock(p, Blocks.LIGHT.defaultBlockState().setValue(LightBlock.LEVEL, brightness), 2);
            lamps.put(name, p);
            dark(level, old);
        }
    }

    private static void dark(ServerLevel level, BlockPos p) {
        if (p != null && level.getBlockState(p).is(Blocks.LIGHT)) {
            level.setBlock(p, Blocks.AIR.defaultBlockState(), 2);
        }
    }

    private static void lampsOut(ServerLevel level) {
        lamps.values().forEach(p -> dark(level, p));
        lamps.clear();
    }

    /** one of the sounds made by tools/make_sounds.py, started on this tick */
    private static void cue(String name, float volume, float pitch) {
        cues.append(name).append(' ').append(volume).append(' ').append(pitch).append(';');
        Director.LOG.info("CUE {} {} {} {}", t, name, volume, pitch);
    }

    private static void lightning(ServerLevel level, Vec3 at) {
        LightningBolt bolt = EntityType.LIGHTNING_BOLT.create(level, EntitySpawnReason.EVENT);
        bolt.snapTo(o.getX() + at.x, o.getY() + at.y, o.getZ() + at.z, 0, 0);
        bolt.setVisualOnly(true);
        level.addFreshEntity(bolt);
    }

    /** the agent's lantern travels with him */
    private static void lantern(ServerLevel level) {
        ActorEntity a = actor(level, "agent");
        if (a != null) {
            double yaw = Math.toRadians(a.getYRot());
            lamp(level, "lantern", v(a.getX() - o.getX() - 0.5 - Math.cos(yaw) * 0.5 - Math.sin(yaw) * 0.8,
                    1.2, a.getZ() - o.getZ() - 0.5 - Math.sin(yaw) * 0.5 + Math.cos(yaw) * 0.8), 12);
        }
    }

    private static void arrival(ServerLevel level) {
        if (t == 1) {
            enter(level, "agent", "agent", v(0, 0, 34), 180, "walk_lantern");
        }
        // a step and a half a second, the pace the walk was animated at
        if (t >= 2 && t < 160) {
            turn(level, "agent", v(0, 0, 34 - (t - 2) * 0.036), 180, "walk_lantern");
        }
        if (t >= 160 && t < 270) {
            turn(level, "agent", v(0, 0, 24.5 - (t - 160) * 0.048), 180, "walk_lantern");
        }
        if (t == 270) {
            turn(level, "agent", v(0, 0, 14), 180, "stand_lantern");
        }
        if (t == 295) {
            turn(level, "agent", v(0, 0, 14), 180, "raise_lantern");
        }
        if (t == 0) {
            cue("score", 1.0F, 1.0F);
            cue("rain", 1.0F, 1.0F);
        }
        // a footfall with every step
        if (t >= 20 && t < 270 && t % 14 == 1) {
            cue("step", t < 95 ? 1.0F : 0.7F, t % 28 == 1 ? 1.0F : 0.9F);
        }
        if (t == 140 || t == 355) {
            lightning(level, v(-24, 0, t == 140 ? 30 : -20));
            cue("thunder", 0.8F, t == 140 ? 1.0F : 0.85F);
        }
        if (t == 390) {
            cue("bell", 0.5F, 0.6F);
        }
        if (t == 370) {
            // the lanterns of the square, and a glow at each closed door
            for (int i = 0; i < Village.HOUSES.length; i++) {
                int d = Village.HOUSES[i][0] < 0 ? 1 : -1;
                lamp(level, "door" + i, v(Village.HOUSES[i][0] + d * 6, 1, Village.HOUSES[i][1]), 10);
            }
        }
    }

    private static void memory(ServerLevel level) {
        if (t == 480) {
            leave(level, "agent");
            lampsOut(level);
            command(level, "time set " + (day(level) + 11800));
            command(level, "weather clear");
            enter(level, "arthur", "arthur_builder", v(0, 7, -43.6), 180, "hammer");
            enter(level, "clara", "clara", v(1.9, 7, -43.1), facing(v(1.9, 7, -43.1), v(0, 7, -43.6)), "idle");
            enter(level, "lily", "lily", v(-1, 7, -40), 0, "run");
            enter(level, "noah", "noah", v(-1, 7, -40), 0, "run");
        }
        if (t >= 481 && t < 640) {
            for (int i = 0; i < 2; i++) {
                double a = (t - 480) * 0.085 + i * 2.4;
                Vec3 at = v(-1.5 + Math.cos(a) * 1.3, 7, -41.7 + Math.sin(a) * 0.8);
                Vec3 next = v(-1.5 + Math.cos(a + 0.1) * 1.3, 7, -41.7 + Math.sin(a + 0.1) * 0.8);
                turn(level, i == 0 ? "lily" : "noah", at, facing(at, next), "run");
            }
        }
        // the blow lands at the end of each swing
        if (t > 480 && t < 570 && (t - 480) % 22 == 0) {
            cue("hammer", 0.7F, 1.0F);
        }
        if (t == 570) {
            turn(level, "arthur", v(0, 7, -43.5), 12, "idle");
        }
    }

    private static void raid(ServerLevel level) {
        if (t == 640) {
            leave(level, "arthur", "clara", "lily", "noah");
            command(level, "time set " + (day(level) + 13400));
            command(level, "weather thunder");
            for (int i = 0; i < 6; i++) {
                enter(level, "raider" + i, i % 2 == 0 ? "raider_torch" : "raider_axe",
                        v(-2 + (i % 3) * 2, 0, -17 - i / 3 * 3), 0, "raider_walk");
            }
            cue("horn", 0.9F, 1.0F);
            cue("rain", 1.0F, 0.95F);
            lamp(level, "bell", v(1.5, 2.5, 2), 11);
            lamp(level, "face", v(-1.5, 1.5, -1.5), 10);
        }
        if (t > 640 && t < 960) {
            for (int i = 0; i < 6; i++) {
                Vec3 from = v(-2 + (i % 3) * 2, 0, -17 - i / 3 * 3);
                double z = Math.min(from.z + (t - 640) * 0.04, -6 - i / 3 * 2);
                ActorEntity a = actor(level, "raider" + i);
                if (a != null) {
                    place(a, v(from.x, 0, z), 0);
                    if (i % 2 == 0) {
                        lamp(level, "torch" + i, v(from.x + 0.6, 2.4, z), 12);
                    }
                }
            }
        }
        if (t == 670) {
            lightning(level, v(14, 0, -30));
            cue("thunder", 0.9F, 1.0F);
        }
        if (t > 735 && t < 789 && t % 7 == 0) {
            cue("step", 0.9F, 1.2F);
        }
        if (t == 730) {
            enter(level, "arthur", "arthur", v(6, 0, 7), 0, "run");
        }
        move(level, "arthur", v(6, 0, 7), v(0, 0, 0.9), 731, 789, "run", "idle");
        if (t == 790) {
            turn(level, "arthur", v(0, 0, 0.47), 180, "pull_bell");
            // light him from the camera's side of the rope
            lamp(level, "pull", v(1.6, 1.6, 1.4), 13);
            lamp(level, "pull_face", v(0.9, 1.4, -1.3), 12);
            enter(level, "rope", "bell_rope", v(0, 0, 0), 180, "rope");
        }
        // one peal for each haul on the rope
        if (t >= 803 && t < 880 && (t - 803) % 26 == 0) {
            ((BellBlock) Blocks.BELL).attemptToRing(level, o.offset(Village.BELL), Direction.NORTH);
            cue("bell", 0.9F, 1.0F);
        }
        if (t == 880) {
            leave(level, "arthur", "rope");
            lamp(level, "door", v(-10, 1.5, 3.2), 12);
            enter(level, "clara", "clara", v(-10.05, 0, 4.3), 90, "knock");
            enter(level, "lily", "lily", v(-9.5, 0, 5.3), 120, "cower");
            enter(level, "noah", "noah", v(-9.0, 0, 5.9), 140, "cower");
        }
        // three knocks in every round of the knocking, on the beats of the arm
        if (t >= 880 && t < 960) {
            int beat = (t - 880) % 36;
            if (beat == 2 || beat == 9 || beat == 16) {
                cue("knock", 1.0F, beat == 9 ? 0.95F : 1.0F);
            }
        }
        if (t >= 962 && t < 1030 && (t - 962) % 24 == 0) {
            cue("heartbeat", 0.9F, 1.0F);
        }
        if (t == 960) {
            turn(level, "clara", v(-10.05, 0, 4.3), -90, "cower");
        }
        if (t == 925 || t == 1000) {
            lightning(level, v(-30, 0, 14));
            cue("thunder", 0.6F, 0.9F);
        }
    }

    private static void today(ServerLevel level) {
        if (t == 1040) {
            leave(level, "clara", "lily", "noah", "raider0", "raider1", "raider2", "raider3", "raider4", "raider5");
            lampsOut(level);
            command(level, "time set " + (day(level) + 13200));
            command(level, "weather clear");
            enter(level, "agent", "agent", v(0, 0, 9.5), 180, "stand_lantern");
            for (int i = 0; i < residents.size(); i++) {
                if (level.getEntity(residents.get(i)) instanceof ActorEntity r) {
                    Vec3 at = v((i - 2.5) * 1.3, 0, 4.4 + Math.abs(i - 2.5) * 0.35);
                    r.setInvisible(false);
                    place(r, at, facing(at, v(0, 0, 9.5)));
                    r.play("stare");
                }
            }
            lamp(level, "left", v(-3, 2.5, 6.8), 11);
            lamp(level, "right", v(3, 2.5, 6.8), 11);
        }
        if (t == 1188) {
            cue("bell", 0.8F, 0.55F);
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
        cues.setLength(0);
        arrival(level);
        memory(level);
        raid(level);
        today(level);
        lantern(level);
        Shot shot = SHOTS.get(0);
        for (Shot s : SHOTS) {
            if (t >= s.from) {
                shot = s;
            }
        }
        double k = Math.min(1, (t - shot.from) / (double) (shot.to - shot.from));
        k = k * k * (3 - 2 * k) * 0.5 + k * 0.5;
        Vec3 eye = shot.a.lerp(shot.b, k), look = shot.p.lerp(shot.q, k), d = look.subtract(eye);
        // a hand-held camera: two slow waves that never quite line up
        float yaw = (float) Math.toDegrees(Math.atan2(-d.x, d.z))
                + shot.shake * (float) (Math.sin(t * 0.11) * 0.5 + Math.sin(t * 0.273) * 0.25);
        float pitch = (float) -Math.toDegrees(Math.atan2(d.y, Math.hypot(d.x, d.z)))
                + shot.shake * (float) (Math.sin(t * 0.147 + 1) * 0.4 + Math.sin(t * 0.31) * 0.2);
        float fov = shot.f + (shot.g - shot.f) * (float) k;
        String text = "";
        for (Line line : LINES) {
            if (t >= line.from && t < line.to) {
                text = line.text;
            }
        }
        // up from black, through black between then and now, and down at the end
        float fade = 1 - (t - 20) / 40.0F;
        if (t >= 460 && t < 520) {
            fade = t < 478 ? (t - 460) / 18.0F : t < 486 ? 1 : 1 - (t - 486) / 30.0F;
        }
        if (t >= 960 && t < 1080) {
            fade = t < 1030 ? (t - 1000) / 30.0F : t < 1048 ? 1 : 1 - (t - 1048) / 30.0F;
        }
        if (t > LENGTH - 25) {
            fade = (t - (LENGTH - 25)) / 20.0F;
        }
        String title = t >= LENGTH - 30 ? "DAY 1" : "";
        ServerPlayNetworking.send(viewer, new Frame(o.getX() + 0.5 + eye.x, o.getY() + eye.y, o.getZ() + 0.5 + eye.z,
                yaw, pitch, fov, text, title, Math.min(1, Math.max(0, fade)), shot.grade, t == shot.from, false, cues.toString()));
        if (++t >= LENGTH) {
            finish(level);
        }
    }

    /** actors left over from an earlier run */
    private static void sweep(ServerLevel level) {
        for (Entity e : com.google.common.collect.Lists.newArrayList(level.getAllEntities())) {
            if (e.getTags().contains(TAG)) {
                e.discard();
            }
        }
        cast.clear();
    }

    /** clear the stage and hand the game back */
    public static void finish(ServerLevel level) {
        ServerPlayer player = viewer;
        viewer = null;
        sweep(level);
        lampsOut(level);
        command(level, "time set " + (day(level) + 1000));
        command(level, "weather clear");
        for (int i = 0; i < residents.size(); i++) {
            if (level.getEntity(residents.get(i)) instanceof ActorEntity r) {
                BlockPos step = Village.doorstep(i);
                place(r, v(step.getX(), 0, step.getZ()), 0);
                r.play("");
                r.setInvisible(false);
                r.setNoAi(false);
                r.setCustomNameVisible(true);
            }
        }
        if (player != null && !player.hasDisconnected()) {
            player.setInvulnerable(false);
            player.teleportTo(o.getX() + 0.5, o.getY(), o.getZ() + 4.5);
            ServerPlayNetworking.send(player, new Frame(0, 0, 0, 0, 0, 0, "", "", 0, 0, false, true, ""));
        }
    }
}
