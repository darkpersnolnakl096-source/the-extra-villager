package dev.dark.extravillager.client;

import net.minecraft.client.model.EntityModel;
import net.minecraft.client.model.geom.ModelPart;

/** Plays the named animations, blending from the last into the next. Unnamed means strolling or standing. */
public class ActorModel extends EntityModel<ActorState> {
    private final Geo geo;
    private final ModelPart[] parts;
    private final ModelPart head;

    public ActorModel(ModelPart root, Geo geo) {
        super(root);
        this.geo = geo;
        this.parts = geo.bind(root);
        // evidence has no head
        this.head = geo.parts.stream().anyMatch(p -> p.get("name").getAsString().equals("head"))
                ? parts[geo.part("head")] : null;
    }

    @Override
    public void setupAnim(ActorState state) {
        super.setupAnim(state);
        // props (p_) stay out of sight, everything else in it, unless the animation says otherwise
        for (int i = 0; i < parts.length; i++) {
            parts[i].visible = !prop(i);
        }
        if (state.anim.isEmpty()) {
            boolean walking = state.walkAnimationSpeed > 0.05F;
            Geo.Anim stroll = geo.anims.get(walking ? "walk" : "idle");
            if (stroll == null || head == null) {
                return;
            }
            // one stride for every nine and a half units the legs have travelled
            play(stroll, walking ? state.walkAnimationPos / 9.4F * stroll.length() : state.ageInTicks / 20.0F, 1.0F);
            head.yRot += state.yRot * ((float) Math.PI / 180.0F);
            head.xRot += state.xRot * ((float) Math.PI / 180.0F);
            return;
        }
        Geo.Anim now = geo.anims.get(state.anim);
        Geo.Anim before = geo.anims.get(state.previousAnim);
        if (now == null) {
            return;
        }
        float blend = before == null ? 1.0F : state.blend;
        if (blend < 1.0F) {
            play(before, state.previousAnimTime, 1.0F - blend);
        }
        play(now, state.animTime, blend);
    }

    private boolean prop(int part) {
        return geo.parts.get(part).get("name").getAsString().startsWith("p_");
    }

    private void play(Geo.Anim anim, float seconds, float weight) {
        float progress = anim.loop() ? (seconds % anim.length()) / anim.length() : Math.min(1.0F, seconds / anim.length());
        for (Geo.Show show : anim.shows()) {
            if (weight >= 0.5F && show.keys()[Math.round(progress * (show.keys().length - 1))] > 0.5F) {
                parts[show.part()].visible = prop(show.part());
            }
        }
        for (Geo.Track track : anim.tracks()) {
            float[] v = sample(track.keys(), progress);
            ModelPart part = parts[track.part()];
            part.xRot += v[0] * weight;
            part.yRot += v[1] * weight;
            part.zRot += v[2] * weight;
        }
        for (Geo.Track track : anim.moves()) {
            float[] v = sample(track.keys(), progress);
            ModelPart part = parts[track.part()];
            part.x += v[0] * weight;
            part.y += v[1] * weight;
            part.z += v[2] * weight;
        }
    }

    private static float[] sample(float[][] keys, float progress) {
        int steps = keys.length - 1;
        float at = progress * steps;
        int i = Math.max(0, Math.min(steps - 1, (int) at));
        float t = at - i;
        float[] a = keys[i], b = keys[i + 1];
        return new float[]{a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t};
    }
}
