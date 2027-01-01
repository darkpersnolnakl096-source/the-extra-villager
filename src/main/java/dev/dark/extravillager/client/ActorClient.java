package dev.dark.extravillager.client;

import dev.dark.extravillager.Actors;
import net.fabricmc.fabric.api.client.rendering.v1.EntityModelLayerRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.minecraft.client.model.geom.ModelLayerLocation;

import static dev.dark.extravillager.ExtraVillagerMod.id;

/** Gives every kind of person its model. */
final class ActorClient {
    private ActorClient() {
    }

    static void register() {
        Actors.TYPES.forEach((name, type) -> {
            Geo geo = Geo.load(name);
            ModelLayerLocation layer = new ModelLayerLocation(id(name), "main");
            EntityModelLayerRegistry.registerModelLayer(layer, geo::layer);
            EntityRendererRegistry.register(type,
                    context -> new ActorRenderer(context, name, new ActorModel(context.bakeLayer(layer), geo)));
        });
    }
}
