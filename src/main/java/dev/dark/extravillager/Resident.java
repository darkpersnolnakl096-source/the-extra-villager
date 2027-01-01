package dev.dark.extravillager;

/** The six who live here. One of them is not who they say. */
public enum Resident {
    TOM("Tom", "Farmer"),
    MARTHA("Martha", "Librarian"),
    GEORGE("George", "Cleric"),
    ROSE("Rose", "Mason"),
    HENRY("Henry", "Butcher"),
    AGNES("Agnes", "Fletcher");

    public final String displayName, job;

    Resident(String displayName, String job) {
        this.displayName = displayName;
        this.job = job;
    }

    public static Resident byName(String name) {
        for (Resident r : values()) {
            if (r.displayName.equalsIgnoreCase(name)) {
                return r;
            }
        }
        return null;
    }
}
