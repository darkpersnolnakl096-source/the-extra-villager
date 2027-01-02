package dev.dark.extravillager;

import com.mojang.brigadier.arguments.StringArgumentType;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.GameType;

import java.util.Arrays;

public class ExtraVillagerMod implements ModInitializer {
    public static final String MODID = "extravillager";

    public static Identifier id(String path) {
        return Identifier.fromNamespaceAndPath(MODID, path);
    }

    @Override
    public void onInitialize() {
        Actors.register();
        Gear.register();
        Furniture.register();
        Director.register();
        Cutscene.register();
        ServerPlayConnectionEvents.JOIN.register((handler, sender, server) -> server.execute(() -> {
            // only a brand new world: building the village flattens what is there
            if (Director.story(server) == null && server.overworld().getGameTime() < 1200) {
                handler.player.setGameMode(GameType.SURVIVAL);
                Director.start(server.overworld(), handler.player.blockPosition());
                Director.intro(handler.player);
            }
        }));
        CommandRegistrationCallback.EVENT.register((dispatcher, access, environment) -> dispatcher.register(
                Commands.literal("village")
                        .then(Commands.literal("accuse")
                                .then(Commands.argument("name", StringArgumentType.word())
                                        .suggests((c, b) -> {
                                            Arrays.stream(Resident.values()).forEach(r -> b.suggest(r.displayName));
                                            return b.buildFuture();
                                        })
                                        .executes(c -> {
                                            Resident who = Resident.byName(StringArgumentType.getString(c, "name"));
                                            say(c.getSource(), who == null ? "Nobody by that name lives here."
                                                    : Director.accuse(c.getSource().getServer(), who));
                                            return 1;
                                        })))
                        .then(Commands.literal("start")
                                .requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
                                .executes(c -> {
                                    Director.start(c.getSource().getLevel().getServer().overworld(),
                                            BlockPos.containing(c.getSource().getPosition()));
                                    return 1;
                                }))
                        .then(Commands.literal("cutscene")
                                .executes(c -> {
                                    ServerPlayer p = c.getSource().getPlayer();
                                    say(c.getSource(), p != null && Director.intro(p) ? "Intro"
                                            : "Start a story first: /village start");
                                    return 1;
                                }))
                        .then(Commands.literal("status")
                                .requires(Commands.hasPermission(Commands.LEVEL_GAMEMASTERS))
                                .executes(c -> {
                                    Story s = Director.story(c.getSource().getServer());
                                    say(c.getSource(), s == null ? "No story" : "status day=" + s.day() + " night="
                                            + s.night() + " killer=" + s.killerResident().displayName
                                            + " innocents=" + s.livingInnocents().size() + " solved=" + s.solved());
                                    return 1;
                                }))));
    }

    private static void say(CommandSourceStack source, String text) {
        Director.LOG.info("reply: {}", text);
        source.sendSuccess(() -> Component.literal(text), false);
    }
}
