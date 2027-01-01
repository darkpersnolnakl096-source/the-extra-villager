package dev.dark.extravillager;

import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundSetTitleTextPacket;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.Filterable;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.entity.npc.villager.VillagerProfession;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.WrittenBookContent;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.Vec3;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/** Runs the story: counts the nights, leaves pages, takes lives, and judges the accusation. */
public final class Director {
    public static final Logger LOG = LoggerFactory.getLogger("extravillager");
    private static final AttachmentType<Story> STORY = AttachmentRegistry.create(ExtraVillagerMod.id("story"),
            builder -> builder.persistent(Story.CODEC));
    private static final AttachmentType<BlockPos> SQUARE = AttachmentRegistry.create(ExtraVillagerMod.id("square"),
            builder -> builder.persistent(BlockPos.CODEC));
    /** evening, from when a bed can be used */
    private static final long DUSK = 12542;

    @SuppressWarnings("unchecked")
    private static final ResourceKey<VillagerProfession>[] JOBS = new ResourceKey[]{
            VillagerProfession.FARMER, VillagerProfession.LIBRARIAN, VillagerProfession.CLERIC,
            VillagerProfession.MASON, VillagerProfession.BUTCHER, VillagerProfession.FLETCHER};

    private Director() {
    }

    /** must run at start-up: a world load drops saved data whose type is not yet registered */
    public static void register() {
        ServerTickEvents.END_SERVER_TICK.register(Director::tick);
    }

    public static Story story(MinecraftServer server) {
        return server.overworld().getAttached(STORY);
    }

    private static void save(ServerLevel level, Story story) {
        level.setAttached(STORY, story);
    }

    /** a new story around this spot; any villagers of an old one are taken away */
    public static void start(ServerLevel level, BlockPos square) {
        Story old = level.getAttached(STORY);
        if (old != null) {
            for (UUID id : old.bodies()) {
                Entity e = level.getEntity(id);
                if (e != null) {
                    e.discard();
                }
            }
        }
        Village.build(level, square);
        List<UUID> bodies = new ArrayList<>();
        for (Resident r : Resident.values()) {
            BlockPos step = square.offset(Village.doorstep(r.ordinal()));
            int x = step.getX(), y = step.getY(), z = step.getZ();
            Villager v = EntityType.VILLAGER.create(level, EntitySpawnReason.COMMAND);
            v.snapTo(x + 0.5, y, z + 0.5, 0, 0);
            v.setVillagerData(v.getVillagerData().withProfession(level.registryAccess(), JOBS[r.ordinal()]));
            v.setVillagerXp(1); // or they lose the job for want of a job block
            v.setCustomName(Component.literal(r.displayName));
            v.setCustomNameVisible(true);
            v.setPersistenceRequired();
            level.addFreshEntity(v);
            bodies.add(v.getUUID());
        }
        long seed = level.getRandom().nextLong();
        int killer = level.getRandom().nextInt(Resident.values().length);
        level.setAttached(SQUARE, square);
        level.setDayTime(level.getDayTime() - level.getDayTime() % 24000 + 24000 + 1000);
        save(level, Story.begin(seed, killer, bodies));
        tell(level, "Six people live here. Someone is killing them. Find out who.", ChatFormatting.GRAY);
        title(level, "Day 1");
        LOG.info("story started, six residents");
    }

    public static void tick(MinecraftServer server) {
        ServerLevel level = server.overworld();
        Story s = level.getAttached(STORY);
        if (s == null || s.solved() || Cutscene.playing() || level.getGameTime() % 10 != 0) {
            return;
        }
        boolean evening = level.getDayTime() % 24000 >= DUSK;
        if (evening && !s.dark()) {
            night(level, s.nightFalls());
        } else if (!evening && s.dark()) {
            s = s.morning();
            save(level, s);
            title(level, "Day " + s.day());
            LOG.info("morning of day {}", s.day());
        }
    }

    private static void night(ServerLevel level, Story s) {
        save(level, s);
        LOG.info("night {} falls", s.night());
        bell(level);
        if (s.night() <= 3) {
            leavePage(level, s, s.night() - 1);
        }
        if (s.night() >= 3) {
            List<Resident> left = s.livingInnocents();
            if (left.isEmpty()) {
                tell(level, "There is no one left to hide behind.", ChatFormatting.DARK_RED);
                LOG.info("no innocents left, restarting");
                start(level, level.getAttached(SQUARE));
            } else {
                kill(level, s, left.get(level.getRandom().nextInt(left.size())));
            }
        }
    }

    private static void kill(ServerLevel level, Story s, Resident victim) {
        Entity e = level.getEntity(s.bodies().get(victim.ordinal()));
        save(level, s.without(victim));
        if (e != null) {
            e.kill(level);
        }
        tell(level, victim.displayName + " was found dead.", ChatFormatting.DARK_RED);
        LOG.info("{} died", victim.displayName);
    }

    private static void leavePage(ServerLevel level, Story s, int index) {
        Clues.Page page = Clues.pages(s.killerResident(), s.seed()).get(index);
        ItemStack book = new ItemStack(Items.WRITTEN_BOOK);
        book.set(DataComponents.WRITTEN_BOOK_CONTENT, new WrittenBookContent(Filterable.passThrough(page.title()),
                "Unsigned", 0, List.of(Filterable.passThrough((Component) Component.literal(page.text()))), true));
        BlockPos square = level.getAttached(SQUARE);
        int x = square.getX() + level.getRandom().nextInt(9) - 4, z = square.getZ() + level.getRandom().nextInt(9) - 4;
        int y = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z);
        ItemEntity item = new ItemEntity(level, x + 0.5, y + 0.2, z + 0.5, book, 0, 0, 0);
        item.setUnlimitedLifetime();
        item.setGlowingTag(true);
        level.addFreshEntity(item);
        LOG.info("page {} left: {}", index + 1, page.text());
    }

    public static boolean intro(ServerPlayer player) {
        Story s = story(player.level().getServer());
        ServerLevel level = player.level().getServer().overworld();
        if (s == null || player.level() != level) {
            return false;
        }
        Cutscene.play(player, level.getAttached(SQUARE), s.bodies());
        return true;
    }

    /** returns what to tell the accuser */
    public static String accuse(MinecraftServer server, Resident who) {
        ServerLevel level = server.overworld();
        Story s = level.getAttached(STORY);
        if (s == null) {
            return "No story is running.";
        }
        if (s.solved()) {
            return "The case is already closed.";
        }
        if (!s.lives(who)) {
            return who.displayName + " is dead.";
        }
        if (who == s.killerResident()) {
            save(level, s.solve());
            bell(level);
            tell(level, who.displayName + " looks at you for a long time. \"My name is Arthur.\"", ChatFormatting.GOLD);
            LOG.info("solved: {}", who.displayName);
            return "You found him.";
        }
        List<Resident> others = s.livingInnocents();
        others.remove(who);
        if (others.isEmpty()) {
            others = List.of(who);
        }
        kill(level, s, others.get(level.getRandom().nextInt(others.size())));
        LOG.info("wrong accusation: {}", who.displayName);
        return "You are wrong. Someone else has paid for it.";
    }

    private static void bell(ServerLevel level) {
        BlockPos at = level.getAttached(SQUARE);
        level.playSound(null, at, SoundEvents.BELL_BLOCK, SoundSource.BLOCKS, 8.0F, 0.6F);
    }

    private static void tell(ServerLevel level, String text, ChatFormatting colour) {
        for (ServerPlayer p : level.getServer().getPlayerList().getPlayers()) {
            p.displayClientMessage(Component.literal(text).withStyle(colour), false);
        }
    }

    private static void title(ServerLevel level, String text) {
        for (ServerPlayer p : level.getServer().getPlayerList().getPlayers()) {
            p.connection.send(new ClientboundSetTitleTextPacket(Component.literal(text)));
        }
    }
}
