package dev.dark.extravillager;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.core.UUIDUtil;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/** Everything that has to survive a save: the day, the killer, who still lives and what has been found. */
public record Story(long seed, int killer, int day, int night, boolean dark, List<UUID> bodies,
                    List<Boolean> alive, boolean solved) {
    public static final Codec<Story> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.LONG.fieldOf("seed").forGetter(Story::seed),
            Codec.INT.fieldOf("killer").forGetter(Story::killer),
            Codec.INT.fieldOf("day").forGetter(Story::day),
            Codec.INT.fieldOf("night").forGetter(Story::night),
            Codec.BOOL.fieldOf("dark").forGetter(Story::dark),
            UUIDUtil.CODEC.listOf().fieldOf("bodies").forGetter(Story::bodies),
            Codec.BOOL.listOf().fieldOf("alive").forGetter(Story::alive),
            Codec.BOOL.fieldOf("solved").forGetter(Story::solved)
    ).apply(i, Story::new));

    public static Story begin(long seed, int killer, List<UUID> bodies) {
        return new Story(seed, killer, 1, 0, false, List.copyOf(bodies),
                java.util.Collections.nCopies(bodies.size(), true), false);
    }

    public Resident killerResident() {
        return Resident.values()[killer];
    }

    public boolean lives(Resident r) {
        return alive.get(r.ordinal());
    }

    public Story nightFalls() {
        return new Story(seed, killer, day, night + 1, true, bodies, alive, solved);
    }

    public Story morning() {
        return new Story(seed, killer, day + 1, night, false, bodies, alive, solved);
    }

    public Story without(Resident r) {
        List<Boolean> next = new ArrayList<>(alive);
        next.set(r.ordinal(), false);
        return new Story(seed, killer, day, night, dark, bodies, List.copyOf(next), solved);
    }

    public Story solve() {
        return new Story(seed, killer, day, night, dark, bodies, alive, true);
    }

    public List<Resident> livingInnocents() {
        List<Resident> out = new ArrayList<>();
        for (Resident r : Resident.values()) {
            if (r.ordinal() != killer && lives(r)) {
                out.add(r);
            }
        }
        return out;
    }
}
