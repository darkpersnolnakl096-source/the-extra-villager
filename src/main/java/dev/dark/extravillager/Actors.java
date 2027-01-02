package dev.dark.extravillager;

import net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** One entity type for each model made by tools/make_actors.py. */
public final class Actors {
    public static final List<String> NAMES = List.of("agent", "arthur", "arthur_builder", "clara", "lily", "noah",
            "raider_torch", "raider_axe", "resident_tom", "resident_martha", "resident_george", "resident_rose",
            "resident_henry", "resident_agnes", "bell_rope",
            "killer", "killer_shadow", "edith", "ella", "peter", "ivy",
            "body_tom", "body_martha", "body_george", "body_rose", "body_henry", "body_agnes");
    public static final Map<String, EntityType<ActorEntity>> TYPES = new LinkedHashMap<>();

    private Actors() {
    }

    public static void register() {
        for (String name : NAMES) {
            boolean child = name.equals("lily") || name.equals("noah") || name.equals("ivy");
            ResourceKey<EntityType<?>> key = ResourceKey.create(Registries.ENTITY_TYPE, ExtraVillagerMod.id(name));
            EntityType<ActorEntity> type = Registry.register(BuiltInRegistries.ENTITY_TYPE, key, EntityType.Builder
                    .<ActorEntity>of(ActorEntity::new, MobCategory.MISC)
                    .sized(0.6F, child ? 1.3F : 1.95F).eyeHeight(child ? 1.1F : 1.7F)
                    .clientTrackingRange(10).updateInterval(1).build(key));
            FabricDefaultAttributeRegistry.register(type, ActorEntity.attributes());
            TYPES.put(name, type);
        }
    }
}
