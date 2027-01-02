package dev.dark.extravillager;

import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.Item;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** What the agent carries. Models and textures come from tools/make_gear.py. */
public final class Gear {
    public static final List<String> NAMES = List.of("phone", "camera", "magnifier", "fingerprint_kit",
            "uv_torch", "notebook");
    public static final Map<String, Item> ITEMS = new LinkedHashMap<>();

    private Gear() {
    }

    public static void register() {
        for (String name : NAMES) {
            ResourceKey<Item> key = ResourceKey.create(Registries.ITEM, ExtraVillagerMod.id(name));
            ITEMS.put(name, Registry.register(BuiltInRegistries.ITEM, key,
                    new Item(new Item.Properties().setId(key).stacksTo(1))));
        }
    }
}
