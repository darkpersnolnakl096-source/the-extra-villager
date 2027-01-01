package dev.dark.extravillager.client.mixin;

import dev.dark.extravillager.client.CutsceneClient;
import net.minecraft.client.Camera;
import net.minecraft.client.renderer.GameRenderer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Lets a cutscene choose its own lens. */
@Mixin(GameRenderer.class)
public class GameRendererMixin {
    @Inject(method = "getFov", at = @At("RETURN"), cancellable = true)
    private void extravillager$lens(Camera camera, float partialTick, boolean useSetting,
                                    CallbackInfoReturnable<Float> cir) {
        float fov = CutsceneClient.fov(partialTick);
        if (useSetting && fov > 0) {
            cir.setReturnValue(fov);
        }
    }
}
