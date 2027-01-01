package dev.dark.extravillager.client;

import net.minecraft.client.renderer.entity.state.LivingEntityRenderState;

public class ActorState extends LivingEntityRenderState {
    public String anim = "", previousAnim = "";
    public float animTime, previousAnimTime, blend = 1.0F;
}
