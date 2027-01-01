package dev.dark.extravillager;

import org.junit.jupiter.api.Test;

import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

class CluesTest {
    @Test
    void threePagesAlwaysLeaveOnlyTheKiller() {
        for (Resident killer : Resident.values()) {
            for (long seed = 0; seed < 500; seed++) {
                assertEquals(Set.of(killer), Clues.suspects(killer, seed, 3));
                assertTrue(Clues.suspects(killer, seed, 2).size() == 2);
                for (Clues.Page page : Clues.pages(killer, seed)) {
                    assertTrue(!page.text().contains(killer.displayName), "a page names the killer");
                }
            }
        }
    }
}
