package dev.dark.extravillager;

import java.util.ArrayList;
import java.util.Collections;
import java.util.EnumSet;
import java.util.List;
import java.util.Random;
import java.util.Set;

/** The three night pages. Each is true, and together they leave only the killer. No game code in here. */
public final class Clues {
    public record Page(String title, String text, Set<Resident> cleared) {
    }

    private Clues() {
    }

    /** the five innocents in the order the pages speak of them */
    public static List<Resident> innocents(Resident killer, long seed) {
        List<Resident> out = new ArrayList<>(List.of(Resident.values()));
        out.remove(killer);
        Collections.shuffle(out, new Random(seed));
        return out;
    }

    public static List<Page> pages(Resident killer, long seed) {
        List<Resident> v = innocents(killer, seed);
        String a = v.get(0).displayName, b = v.get(1).displayName, c = v.get(2).displayName,
                d = v.get(3).displayName, e = v.get(4).displayName;
        return List.of(
                new Page("Torn page I", a + " and " + b + " were with me when the bell rang.",
                        EnumSet.of(v.get(0), v.get(1))),
                new Page("Torn page II", "It was not " + c + " or " + d + ". I watched them sleep.",
                        EnumSet.of(v.get(2), v.get(3))),
                // a father would never forget the day: forgetting it is what clears someone
                new Page("Torn page III", e + " did not know Lily's birthday. Her father would never forget it.",
                        EnumSet.of(v.get(4))));
    }

    /** who can still be the killer after the first n pages */
    public static Set<Resident> suspects(Resident killer, long seed, int n) {
        Set<Resident> out = EnumSet.allOf(Resident.class);
        pages(killer, seed).stream().limit(n).forEach(p -> out.removeAll(p.cleared()));
        return out;
    }
}
