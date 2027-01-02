package dev.dark.extravillager.client;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.dark.extravillager.ActorEntity;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.client.renderer.entity.layers.EyesLayer;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;

import static dev.dark.extravillager.ExtraVillagerMod.id;

public class ActorRenderer extends MobRenderer<ActorEntity, ActorState, ActorModel> {
    private final Identifier texture;

    public ActorRenderer(EntityRendererProvider.Context context, String name, ActorModel model) {
        super(context, model, name.equals("bell_rope") || name.startsWith("ev_") ? 0.0F : 0.4F);
        this.texture = id("textures/entity/" + name + ".png");
        // lanterns and torch flames shine in the dark
        if (ActorRenderer.class.getResource("/assets/extravillager/textures/entity/" + name + "_glow.png") != null) {
            Identifier glow = id("textures/entity/" + name + "_glow.png");
            addLayer(new EyesLayer<ActorState, ActorModel>(this) {
                @Override
                public RenderType renderType() {
                    return RenderTypes.eyes(glow);
                }
            });
        }
    }

    @Override
    public ActorState createRenderState() {
        return new ActorState();
    }

    @Override
    public void extractRenderState(ActorEntity actor, ActorState state, float partialTick) {
        super.extractRenderState(actor, state, partialTick);
        float now = actor.tickCount + partialTick;
        state.anim = actor.anim;
        state.previousAnim = actor.previousAnim;
        state.animTime = (now - actor.animStart) / 20.0F;
        state.previousAnimTime = (now - actor.previousAnimStart) / 20.0F;
        state.blend = Math.min(1.0F, (now - actor.animStart) / 8.0F);
        if (!actor.anim.isEmpty()) {
            // directed: face exactly where placed
            state.bodyRot = Mth.rotLerp(partialTick, actor.yRotO, actor.getYRot());
            state.yRot = 0;
            state.xRot = 0;
        }
    }

    @Override
    public Identifier getTextureLocation(ActorState state) {
        return texture;
    }

    /** the models are built twice size, for finer detail */
    @Override
    protected void scale(ActorState state, PoseStack pose) {
        pose.scale(0.5F, 0.5F, 0.5F);
    }
}
